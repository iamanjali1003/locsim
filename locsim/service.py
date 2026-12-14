"""Platform-independent core: connected devices, the selected one, and the active simulation.

All device I/O goes through `Platform` and `Session` objects (see platforms/base.py). This module
only coordinates them:

* a background loop rescans for devices every few seconds;
* one lock serialises everything that talks to a device;
* a maintenance loop keeps an active simulation alive: it re-sends the location for platforms that
  ask for it (Android), and reconnects and re-applies it if the connection drops (iOS 17+ reverts
  the moment its connection closes);
* if a device disconnects with a simulation that outlives the connection (Android, iOS <= 16),
  the simulation is cleared as soon as the device comes back.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from contextlib import contextmanager, suppress
from dataclasses import asdict
from typing import Any, Deque, Dict, Iterator, List, Optional, Sequence, Tuple

from locsim import APP_NAME, __version__
from locsim.models import Device, LogEntry, UserError, describe_error, validate_coordinates
from locsim.platforms.base import Platform, Session

logger = logging.getLogger("locsim")

SCAN_INTERVAL = 4.0  # seconds between device scans
TICK = 1.0  # period of the maintenance loop
RECONNECT_INTERVAL = 5.0  # minimum seconds between reconnect attempts
KEEPALIVE_FAILURE_LIMIT = 3  # consecutive failed re-sends before the connection is rebuilt
OP_TIMEOUT = 25.0  # one set/clear call


class LocationService:
    def __init__(self, platforms: Sequence[Platform]) -> None:
        self.platforms: Dict[str, Platform] = {p.name: p for p in platforms}
        for platform in platforms:  # let platforms report into our log and status line
            platform.log = self.log
            platform.progress = self._set_busy

        self.devices: Dict[str, Device] = {}
        self.selected: Optional[str] = None  # device id
        self.current: Optional[Tuple[float, float]] = None  # the simulated (latitude, longitude)
        self.current_since: Optional[float] = None
        self.busy: Optional[str] = None  # what we're doing right now, shown in the UI

        self._session: Optional[Session] = None
        self._session_device: Optional[str] = None
        # Whether the last session's simulation outlives its connection. Kept after the session
        # closes, because that decides whether a drop already ended the simulation.
        self._persists = False
        self._pending_cleanup: Optional[str] = None  # device to clear once it reconnects
        self._last_sent = 0.0
        self._last_reconnect = 0.0
        self._keepalive_failures = 0
        self._reconnect_failing = False
        self._scan_errors: Dict[str, str] = {}
        self._log: Deque[LogEntry] = deque(maxlen=100)
        self._tasks: List["asyncio.Task[None]"] = []
        # Created in start(): on Python 3.9, asyncio primitives must be made inside the running loop.
        self._lock: Optional[asyncio.Lock] = None
        self._scan_lock: Optional[asyncio.Lock] = None

    @property
    def lock(self) -> asyncio.Lock:
        assert self._lock is not None, "call start() first"
        return self._lock

    # ------------------------------------------------------------------ lifecycle

    async def start(self) -> None:
        self._lock, self._scan_lock = asyncio.Lock(), asyncio.Lock()
        for platform in self.platforms.values():
            reason = platform.unavailable_reason()
            if reason:
                self.log(f"{platform.label} is unavailable. {reason}", "warn")
        self.log("Looking for connected devices…")
        await self.refresh()
        self._tasks = [asyncio.create_task(self._scan_loop()), asyncio.create_task(self._maintain_loop())]

    async def shutdown(self) -> None:
        """Stop background work and put the device back on its real location."""
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        try:
            await asyncio.wait_for(self.lock.acquire(), OP_TIMEOUT)
        except asyncio.TimeoutError:
            return  # an operation is stuck; don't hang on exit
        try:
            target = self.selected if self.current is not None else self._pending_cleanup
            device = self.devices.get(target or "")
            if device is not None:
                try:
                    await asyncio.wait_for(self._clear(device), OP_TIMEOUT)
                    self.log("Restored the real location.", "ok")
                except Exception as error:
                    self.log(f"Couldn't restore the real location: {describe_error(error)}", "error")
            elif target is not None and self._persists:
                self.log("The device is disconnected, so its simulated location couldn't be cleared. "
                         "Reconnect it, start LocSim and press Restore.", "warn")
            await self._close_session()
            self.current = None
        finally:
            self.lock.release()

    # ------------------------------------------------------------------ log and status

    def log(self, message: str, level: str = "info") -> None:
        self._log.append(LogEntry(time.time(), level, message))
        logger.log(logging.WARNING if level in ("warn", "error") else logging.INFO, message)

    def _set_busy(self, message: Optional[str]) -> None:
        self.busy = message

    @contextmanager
    def _busy(self, message: str) -> Iterator[None]:
        self.busy = message
        try:
            yield
        finally:
            self.busy = None

    def status(self) -> Dict[str, Any]:
        """Everything the UI shows, in one JSON-ready snapshot."""
        session = self._session
        current = None
        if self.current is not None:
            current = {"latitude": self.current[0], "longitude": self.current[1], "since": self.current_since}
        return {
            "app": {"name": APP_NAME, "version": __version__},
            "platforms": [
                {"name": p.name, "label": p.label, "unavailable": p.unavailable_reason()}
                for p in self.platforms.values()
            ],
            "devices": [device.to_dict() for device in self.devices.values()],
            "selected": self.selected,
            "session": {
                "connected": bool(session and session.alive),
                "method": session.method if session else None,
            },
            "current": current,
            "busy": self.busy,
            "log": [asdict(entry) for entry in reversed(self._log)][:50],
        }

    # ------------------------------------------------------------------ devices

    async def refresh(self, force: bool = False) -> None:
        """Rescan every platform and update the device list."""
        assert self._scan_lock is not None
        async with self._scan_lock:
            found: Dict[str, Device] = {}
            for platform in self.platforms.values():
                if platform.unavailable_reason():
                    continue
                try:
                    devices = await platform.scan(force)
                    self._scan_errors.pop(platform.name, None)
                except Exception as error:
                    # Keep this platform's last known devices, and report each distinct error once.
                    message = describe_error(error)
                    if self._scan_errors.get(platform.name) != message:
                        self._scan_errors[platform.name] = message
                        self.log(f"{platform.label}: device scan failed ({message}).", "error")
                    devices = [d for d in self.devices.values() if d.platform == platform.name]
                found.update((device.id, device) for device in devices)

            self._report_changes(self.devices, found)
            self.devices = found
            if self.current is None and self.selected not in found:  # pick a device, ready ones first
                self.selected = next((d.id for d in found.values() if d.ready), next(iter(found), None))

    def _report_changes(self, before: Dict[str, Device], after: Dict[str, Device]) -> None:
        for device_id, device in after.items():
            old = before.get(device_id)
            if old is None and device.os_version:
                self.log(f"Found {device.name}: {device.model}, {device.os} {device.os_version}, {device.connection}.", "ok")
            elif old is None:
                self.log(f"Found a new {device.os} device ({device.connection}). Finish its setup to use it.", "warn")
            elif device.ready and not old.ready:
                self.log(f"{device.name} is ready.", "ok")
        for device_id, device in before.items():
            if device_id not in after:
                self.log(f"{device.name or 'A device'} disconnected.", "warn")

    async def select(self, device_id: str) -> None:
        async with self.lock:  # checked under the lock, so a simulation can't start in between
            device = self.devices.get(device_id)
            if device is None:
                raise UserError("That device is no longer connected.")
            if device_id == self.selected:
                return
            if self.current is not None:
                raise UserError("Restore the real location before switching devices.")
            await self._close_session()
            self.selected = device_id
        self.log(f"Selected {device.name}.")

    async def run_action(self, action: str) -> str:
        """Run a setup action (e.g. "reveal-developer-mode") on the selected device."""
        device = self._selected_device()
        async with self.lock:
            with self._busy("Working…"):
                message = await self.platforms[device.platform].run_action(device, action)
        self.log(message, "ok")
        await self.refresh(force=True)
        return message

    # ------------------------------------------------------------------ location

    async def set_location(self, latitude: float, longitude: float) -> None:
        validate_coordinates(latitude, longitude)
        device = self._ready_device()
        async with self.lock:
            with self._busy("Setting location…"):
                try:
                    await self._ensure_session(device)
                    self._set_busy("Setting location…")
                    try:
                        await self._send(latitude, longitude)
                    except Exception as error:
                        # Stale connection (the phone slept, the cable wiggled): reconnect once and retry.
                        self.log(f"Location call failed ({describe_error(error)}); reconnecting…", "warn")
                        await self._close_session()
                        await self._ensure_session(device)
                        await self._send(latitude, longitude)
                except Exception:
                    if self.current is None:  # don't leave a half-started simulation behind
                        await self._discard_partial_simulation()
                    raise
            self.current, self.current_since = (latitude, longitude), time.time()
            self._reconnect_failing = False
        self.log(f"Simulating {latitude:.6f}, {longitude:.6f} on {device.name}.", "ok")

    async def restore(self) -> None:
        """Stop simulating, so the selected device goes back to its real location."""
        async with self.lock:
            device = self.devices.get(self.selected or "")
            if device is None:
                if self.current is None:
                    raise UserError("No device selected. Connect a phone and follow its setup checklist.")
                self._forget_disconnected_simulation()
                return
            with self._busy("Restoring the real location…"):
                await self._clear(device)
        self.log("Simulation cleared. The device is back on its real location.", "ok")

    async def _send(self, latitude: float, longitude: float) -> None:
        assert self._session is not None
        await asyncio.wait_for(self._session.set_location(latitude, longitude), OP_TIMEOUT)
        self._last_sent = time.time()

    async def _clear(self, device: Device) -> None:
        """Clear the simulation on `device` (lock held)."""
        session = self._session
        if session is not None and session.alive and self._session_device == device.id:
            try:
                await asyncio.wait_for(session.clear_location(), OP_TIMEOUT)
                self.current = None
                return
            except Exception as error:
                self.log(f"Clearing over the open connection failed ({describe_error(error)}); reconnecting…", "warn")
                await self._close_session()

        if self.current is not None and not self._persists:
            self.current = None  # e.g. iOS 17+: the simulation already ended with its connection
            return
        # Open a fresh session just to clear. This also removes a location left behind by another
        # tool or an earlier run (Android and iOS <= 16 simulations outlive their connection).
        await self._ensure_session(device)
        assert self._session is not None
        await asyncio.wait_for(self._session.clear_location(), OP_TIMEOUT)
        self.current = None

    async def _discard_partial_simulation(self) -> None:
        if self._session is not None:
            with suppress(Exception):
                await asyncio.wait_for(self._session.clear_location(), OP_TIMEOUT)

    def _forget_disconnected_simulation(self) -> None:
        """The simulated device is gone. Stop tracking it, and clear it when it comes back if needed."""
        device_id, self.current = self.selected, None
        if self._persists:
            self._pending_cleanup = device_id
            self.log("The device is disconnected. Its simulated location will be cleared as soon as it reconnects.", "warn")
        else:
            self.log("The device disconnected, which already ended the simulation.", "ok")

    # ------------------------------------------------------------------ sessions (call with the lock held)

    async def _ensure_session(self, device: Device) -> None:
        if self._session is not None and self._session.alive and self._session_device == device.id:
            return
        await self._close_session()
        self._set_busy(f"Connecting to {device.name}…")
        self._session = await self.platforms[device.platform].open_session(device)
        self._session_device = device.id
        self._persists = self._session.persists_after_close
        self._keepalive_failures = 0
        self.log(f"Connected to {device.name} ({self._session.method}).", "ok")

    async def _close_session(self) -> None:
        session, self._session, self._session_device = self._session, None, None
        if session is not None:
            await session.close()

    def _selected_device(self) -> Device:
        device = self.devices.get(self.selected or "")
        if device is None:
            raise UserError("No device selected. Connect a phone and follow its setup checklist.")
        return device

    def _ready_device(self) -> Device:
        device = self._selected_device()
        if not device.ready:
            step = device.blocking_step()
            if step is not None:
                raise UserError(f"Finish the setup first. {step.title}: {step.detail}")
            raise UserError(device.support_note or "This device isn't supported.")
        return device

    # ------------------------------------------------------------------ background loops

    async def _scan_loop(self) -> None:
        while True:
            await asyncio.sleep(SCAN_INTERVAL)
            with suppress(Exception):
                await self.refresh()

    async def _maintain_loop(self) -> None:
        while True:
            await asyncio.sleep(TICK)
            if self.lock.locked():
                continue
            if self.current is not None:
                await self._keep_simulation_alive()
            elif self._pending_cleanup is not None:
                await self._clear_after_reconnect()

    async def _keep_simulation_alive(self) -> None:
        """Re-send the location when the session asks for it; reconnect if the connection dropped."""
        session = self._session
        if session is not None and session.alive:
            if not session.keepalive or time.time() - self._last_sent < session.keepalive:
                return
            async with self.lock:
                if self.current is None or self._session is not session:
                    return
                try:
                    await self._send(*self.current)
                    self._keepalive_failures = 0
                except Exception as error:
                    logger.debug("keepalive failed: %s", describe_error(error))
                    self._keepalive_failures += 1
                    if self._keepalive_failures >= KEEPALIVE_FAILURE_LIMIT:
                        await self._close_session()  # the reconnect path below takes over
            return

        device = self.devices.get(self.selected or "")
        if device is None or time.time() - self._last_reconnect < RECONNECT_INTERVAL:
            return  # wait for the device to come back
        self._last_reconnect = time.time()
        async with self.lock:
            if self.current is None:
                return
            if not self._reconnect_failing:
                self.log(f"Lost the connection to {device.name}; reconnecting to re-apply the location…", "warn")
            try:
                with self._busy("Reconnecting…"):
                    await self._close_session()
                    await self._ensure_session(device)
                    await self._send(*self.current)
                self._reconnect_failing = False
                self.log(f"Re-applied {self.current[0]:.6f}, {self.current[1]:.6f}.", "ok")
            except Exception as error:
                if not self._reconnect_failing:
                    self.log(f"Reconnect failed ({describe_error(error)}); retrying every few seconds.", "error")
                    self._reconnect_failing = True

    async def _clear_after_reconnect(self) -> None:
        """A device that disconnected mid-simulation is back: clear its leftover simulated location."""
        device = self.devices.get(self._pending_cleanup or "")
        if device is None or not device.ready or time.time() - self._last_reconnect < RECONNECT_INTERVAL:
            return
        self._last_reconnect = time.time()
        async with self.lock:
            if self.current is not None or self._pending_cleanup != device.id:
                return
            try:
                await self._clear(device)
                self._pending_cleanup = None
                self.log(f"{device.name} is back; its real location is restored.", "ok")
            except Exception as error:
                logger.debug("cleanup after reconnect failed: %s", describe_error(error))
