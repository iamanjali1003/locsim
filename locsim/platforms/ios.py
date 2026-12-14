"""iPhone and iPad support, built on pymobiledevice3 (no jailbreak, no Xcode, no root).

How location simulation works on iOS:

* iOS 16 and older: the `com.apple.dt.simulatelocation` service, reached over lockdown (usbmux).
  The location stays until it is cleared or the device restarts.
* iOS 17 and newer: the DVT "LocationSimulation" instrument, reached through a CoreDevice tunnel.
  The location only lasts while the connection stays open, so the session keeps it open.

Both need Apple's Developer Disk Image (DDI) mounted, and iOS 16+ needs Developer Mode turned on.
"""

from __future__ import annotations

import asyncio
import platform as host
from contextlib import AsyncExitStack, suppress
from typing import Any, Dict, List, Optional, Tuple

from packaging.version import InvalidVersion, Version
from pymobiledevice3.exceptions import (
    AlreadyMountedError,
    DeveloperDiskImageNotFoundError,
    DeviceHasPasscodeSetError,
    PairingDialogResponsePendingError,
    PasswordRequiredError,
    UserDeniedPairingError,
)
from pymobiledevice3.lockdown import create_using_usbmux
from pymobiledevice3.services.amfi import AmfiService
from pymobiledevice3.services.dvt.instruments.dvt_provider import DvtProvider
from pymobiledevice3.services.dvt.instruments.location_simulation import LocationSimulation
from pymobiledevice3.services.mobile_image_mounter import (
    auto_mount,
    fetch_personalized_ddi,
    uses_cryptex_image,
    uses_personalized_image,
)
from pymobiledevice3.services.simulate_location import DtSimulateLocation
from pymobiledevice3.usbmux import list_devices

from locsim.models import (
    DONE,
    ERROR,
    INFO,
    LIMITED,
    SUPPORTED,
    TODO,
    UNSUPPORTED,
    Action,
    Device,
    SetupStep,
    UserError,
    describe_error,
)
from locsim.platforms.base import Platform, Session

DEVELOPER_MODE_MIN = Version("16.0")  # Developer Mode exists from iOS 16
TUNNEL_MIN = Version("17.0")  # location simulation moved to DVT over a CoreDevice tunnel
USERSPACE_TUNNEL_MIN = Version("17.4")  # no-root userspace tunnel available
CRYPTEX_MIN = Version("27.0")  # the DDI is installed as a Cryptex

TIMEOUT = 20.0  # most device calls
TUNNEL_TIMEOUT = 45.0
MOUNT_TIMEOUT = 600.0  # the first mount downloads the image


def _version(text: str) -> Version:
    try:
        return Version(text)
    except (InvalidVersion, TypeError):
        return Version("0")


def _support(version: Version) -> Tuple[str, str]:
    """Can location simulation work on this iOS version, and how?"""
    v = str(version)
    if version < Version("12.0"):
        return LIMITED, f"iOS {v} is very old; a matching Developer Disk Image may not exist."
    if version < TUNNEL_MIN:
        return SUPPORTED, f"iOS {v}: legacy location service + Developer Disk Image."
    if version < USERSPACE_TUNNEL_MIN:
        return LIMITED, (
            f"iOS {v}: uses macOS's built-in device tunnel. If connecting fails, run "
            "`sudo pymobiledevice3 remote tunneld` in another terminal, or update to iOS 17.4+."
        )
    image = "Cryptex" if version >= CRYPTEX_MIN else "Personalized"
    return SUPPORTED, f"iOS {v}: no-root tunnel + {image} Developer Disk Image."


# --------------------------------------------------------------------------- setup checklist


def _trust_step(problem: Optional[str], status: str = TODO) -> SetupStep:
    if problem is None:
        return SetupStep("trust", "Trust this computer", DONE, "Paired with this computer.")
    return SetupStep(
        "trust",
        "Trust this computer",
        status,
        problem,
        instructions=[
            "Connect the iPhone with a data cable (charge-only cables don't work).",
            "Unlock it.",
            "Tap “Trust” when asked, then enter the passcode.",
        ],
    )


def _developer_mode_step(version: Version, enabled: Optional[bool]) -> SetupStep:
    title = "Developer Mode"
    if version < DEVELOPER_MODE_MIN:
        return SetupStep("developer-mode", title, INFO, f"Not needed on iOS {version}.")
    if enabled:
        return SetupStep("developer-mode", title, DONE, "Developer Mode is on.")
    return SetupStep(
        "developer-mode",
        title,
        TODO,
        "Apple requires it for location simulation on iOS 16 and newer.",
        instructions=[
            "Click “Show in Settings”. The switch is hidden until a developer tool asks for it.",
            "On the iPhone: Settings → Privacy & Security → Developer Mode → turn it on → Restart.",
            "After the restart, unlock it, tap “Turn On” and enter your passcode.",
            "This checklist updates by itself once it's on.",
        ],
        actions=[
            Action("reveal-developer-mode", "Show in Settings"),
            Action("enable-developer-mode", "Turn on automatically (no-passcode iPhones)"),
        ],
    )


def _disk_image_step(version: Version) -> SetupStep:
    detail = "Mounted automatically the first time you simulate. It's downloaded once, so you need internet."
    if version >= TUNNEL_MIN:
        detail += " Apple's server signs it for this device."
    return SetupStep("disk-image", "Developer Disk Image", INFO, detail)


# --------------------------------------------------------------------------- sessions


class _LegacySession(Session):
    """iOS 16 and older: com.apple.dt.simulatelocation over lockdown."""

    method = "lockdown, simulatelocation service"
    persists_after_close = True

    def __init__(self, lockdown: Any) -> None:
        self._lockdown = lockdown
        self._service = DtSimulateLocation(lockdown)

    async def set_location(self, latitude: float, longitude: float) -> None:
        await self._service.set(latitude, longitude)

    async def clear_location(self) -> None:
        await self._service.clear()

    async def close(self) -> None:
        with suppress(Exception):
            await self._lockdown.close()


class _TunnelSession(Session):
    """iOS 17 and newer: the DVT LocationSimulation instrument over a CoreDevice tunnel."""

    def __init__(self, tunnel: Any, rsd: Any, method: str) -> None:
        self._tunnel = tunnel  # UserspaceRsdTunnel / NativeRemotedTunnel, or None for tunneld
        self._rsd = rsd
        self._stack = AsyncExitStack()
        self._location: Optional[LocationSimulation] = None
        self.method = method

    async def open(self) -> None:
        dvt = await self._stack.enter_async_context(DvtProvider(self._rsd))
        self._location = await self._stack.enter_async_context(LocationSimulation(dvt))

    async def set_location(self, latitude: float, longitude: float) -> None:
        assert self._location is not None
        await self._location.set(latitude, longitude)

    async def clear_location(self) -> None:
        assert self._location is not None
        await self._location.clear()

    async def close(self) -> None:
        with suppress(Exception):
            await asyncio.wait_for(self._stack.aclose(), TIMEOUT)
        with suppress(Exception):
            if self._tunnel is not None:
                await asyncio.wait_for(self._tunnel.aclose(), TIMEOUT)  # also closes the RSD
            else:
                await asyncio.wait_for(self._rsd.close(), TIMEOUT)  # tunneld: just our RSD connection

    @property
    def alive(self) -> bool:
        # Both tunnel classes drop `.rsd` when their transport dies.
        return self._tunnel is None or getattr(self._tunnel, "rsd", None) is not None


# --------------------------------------------------------------------------- platform


class IOSPlatform(Platform):
    name = "ios"
    label = "iPhone & iPad"

    def __init__(self) -> None:
        super().__init__()
        self._cache: Dict[str, Device] = {}  # last probe per UDID

    # ------------------------------------------------------------------ discovery

    async def scan(self, force: bool = False) -> List[Device]:
        connected: Dict[str, str] = {}  # UDID -> usbmux connection type; a device can be listed twice
        for mux_device in await asyncio.wait_for(list_devices(), TIMEOUT):
            if mux_device.serial not in connected or mux_device.connection_type == "USB":
                connected[mux_device.serial] = mux_device.connection_type

        devices = []
        for udid, connection in connected.items():
            cached = self._cache.get(udid)
            label = "USB" if connection == "USB" else "Wi-Fi"
            # Probing opens a lockdown connection, so reuse ready devices; re-probe the rest so
            # "Trust" and Developer Mode changes show up by themselves.
            if cached is not None and cached.ready and cached.connection == label and not force:
                devices.append(cached)
            else:
                devices.append(await self._probe(udid, connection))
        self._cache = {device.serial: device for device in devices}
        return devices

    async def _probe(self, udid: str, connection: str) -> Device:
        device = Device(
            platform=self.name,
            serial=udid,
            os="iOS",
            name="iPhone",
            connection="USB" if connection == "USB" else "Wi-Fi",
        )
        try:
            lockdown = await asyncio.wait_for(
                create_using_usbmux(serial=udid, connection_type=connection, autopair=True), TIMEOUT
            )
        except PairingDialogResponsePendingError:
            device.setup = [_trust_step("Tap “Trust” on the iPhone and enter its passcode.")]
            return device
        except UserDeniedPairingError:
            device.setup = [_trust_step("“Don't Trust” was tapped. Reconnect the cable to see the prompt again.")]
            return device
        except PasswordRequiredError:
            device.setup = [_trust_step("Unlock the iPhone so it can pair with this computer.")]
            return device
        except Exception as error:
            device.setup = [_trust_step(f"Couldn't talk to the device ({describe_error(error)}).", ERROR)]
            return device

        try:
            values = lockdown.all_values
            device.name = values.get("DeviceName") or device.name
            device.model = lockdown.display_name or values.get("ProductType") or ""
            device.os_version = lockdown.product_version
            version = _version(device.os_version)
            device.support, device.support_note = _support(version)
            developer_mode = None
            if version >= DEVELOPER_MODE_MIN:
                developer_mode = await asyncio.wait_for(lockdown.get_developer_mode_status(), TIMEOUT)
        except Exception as error:
            device.support, device.support_note = UNSUPPORTED, f"Reading device info failed: {describe_error(error)}"
            return device
        finally:
            with suppress(Exception):
                await lockdown.close()

        device.setup = [_trust_step(None), _developer_mode_step(version, developer_mode), _disk_image_step(version)]
        return device

    # ------------------------------------------------------------------ setup actions

    async def run_action(self, device: Device, action: str) -> str:
        if action not in ("reveal-developer-mode", "enable-developer-mode"):
            return await super().run_action(device, action)

        lockdown = await create_using_usbmux(serial=device.serial)
        try:
            amfi = AmfiService(lockdown)
            if action == "reveal-developer-mode":
                await amfi.reveal_developer_mode_option_in_ui()
                return "Done. On the iPhone, open Settings → Privacy & Security → Developer Mode."

            self.progress("Turning on Developer Mode. The iPhone will restart; leave it connected…")
            try:
                await amfi.enable_developer_mode(enable_post_restart=True)
            except DeviceHasPasscodeSetError as error:
                raise UserError(
                    "This iPhone has a passcode, so Developer Mode can't be turned on remotely. "
                    "Use “Show in Settings” and switch it on by hand."
                ) from error
            return "Developer Mode is on."
        finally:
            with suppress(Exception):
                await lockdown.close()

    # ------------------------------------------------------------------ sessions

    async def open_session(self, device: Device) -> Session:
        lockdown = await asyncio.wait_for(create_using_usbmux(serial=device.serial), TIMEOUT)
        version = _version(lockdown.product_version)

        if version >= DEVELOPER_MODE_MIN and not await lockdown.get_developer_mode_status():
            with suppress(Exception):
                await lockdown.close()
            raise UserError("Developer Mode is off on this iPhone. Turn it on first (see the setup checklist).")

        if version < TUNNEL_MIN:  # legacy service over the lockdown connection itself
            try:
                await self._mount_disk_image(lockdown)
                return _LegacySession(lockdown)
            except BaseException:
                with suppress(Exception):
                    await lockdown.close()
                raise

        with suppress(Exception):
            await lockdown.close()
        tunnel, rsd, method = await self._open_tunnel(device.serial)
        session = _TunnelSession(tunnel, rsd, method)
        try:
            await self._mount_disk_image(rsd)
            self.progress("Opening the location service…")
            await asyncio.wait_for(session.open(), TIMEOUT)
            return session
        except BaseException:
            await session.close()  # also closes the tunnel
            raise

    async def _open_tunnel(self, udid: str) -> Tuple[Any, Any, str]:
        """Open an iOS 17+ CoreDevice tunnel, trying no-root options first (same order as the CLI)."""
        self.progress("Opening a developer tunnel to the iPhone…")
        errors: List[str] = []

        # 1. In-process userspace tunnel: iOS 17.4+, no root. Imported lazily; it loads a TCP/IP stack.
        from pymobiledevice3.remote.userspace_tunnel import UserspaceRsdTunnel

        tunnel = UserspaceRsdTunnel(serial=udid, remotepairing_fallback=False)
        try:
            return tunnel, await asyncio.wait_for(tunnel.aopen(), TUNNEL_TIMEOUT), "userspace tunnel"
        except Exception as error:
            errors.append(f"userspace tunnel: {describe_error(error)}")
            with suppress(Exception):
                await tunnel.aclose()

        # 2. macOS only: reuse Apple's own remoted tunnel (covers iOS 17.0-17.3, no root).
        if host.system() == "Darwin":
            from pymobiledevice3.remote.native_tunnel import NativeRemotedTunnel

            native = NativeRemotedTunnel(serial=udid)
            try:
                return native, await asyncio.wait_for(native.aopen(), TUNNEL_TIMEOUT), "macOS native tunnel"
            except Exception as error:
                errors.append(f"native tunnel: {describe_error(error)}")
                with suppress(Exception):
                    await native.aclose()

        # 3. A `sudo pymobiledevice3 remote tunneld` the user started themselves.
        from pymobiledevice3.tunneld.api import get_tunneld_device_by_udid

        try:
            rsd = await asyncio.wait_for(get_tunneld_device_by_udid(udid), TIMEOUT)
            if rsd is not None:
                return None, rsd, "tunneld"
            errors.append("tunneld: running, but it has no tunnel to this device")
        except Exception as error:
            errors.append(f"tunneld: not running ({describe_error(error)})")

        raise UserError(
            "Couldn't open a developer tunnel to the iPhone. Keep it unlocked and connected, then try again. "
            "If it still fails, run `sudo pymobiledevice3 remote tunneld` in another terminal. "
            "Details: " + " | ".join(errors)
        )

    async def _mount_disk_image(self, provider: Any) -> None:
        """Make sure the Developer Disk Image is mounted; the location service lives on it."""
        self.progress("Checking the Developer Disk Image (the first time, it's downloaded)…")
        # Download in a worker thread so the server stays responsive; auto_mount then uses the cache.
        with suppress(Exception):
            if uses_cryptex_image(provider):
                from pymobiledevice3.services.cryptexd import fetch_cryptex_ddi

                await asyncio.to_thread(fetch_cryptex_ddi)
            elif uses_personalized_image(provider):
                await asyncio.to_thread(fetch_personalized_ddi)
        try:
            await asyncio.wait_for(auto_mount(provider), MOUNT_TIMEOUT)
            self.log("Developer Disk Image mounted.", "ok")
        except AlreadyMountedError:
            pass
        except DeveloperDiskImageNotFoundError as error:
            raise UserError(
                "No Developer Disk Image exists for this iOS version. Installing Xcode and opening it "
                "once with the iPhone connected usually fixes this."
            ) from error
        except OSError as error:
            raise UserError(
                f"Couldn't download or mount the Developer Disk Image ({describe_error(error)}). "
                "Check your internet connection."
            ) from error
