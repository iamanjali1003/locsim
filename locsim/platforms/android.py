"""Android support over adb (Android Debug Bridge). No root and no app to install on the phone.

Android 12 (API 31) added shell commands for *test location providers*, which replace the real
GPS / network / fused providers until they are removed:

    adb shell appops set com.android.shell android:mock_location allow
    adb shell cmd location providers add-test-provider gps
    adb shell cmd location providers set-test-provider-enabled gps true
    adb shell cmd location providers set-test-provider-location gps --location LAT,LON

"Restore" removes the test providers and resets the permission, so the phone uses its real GPS again.
Apps can still tell the fix is simulated (Location.isMock() returns true), as with any mock location.
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Set, Tuple

from locsim.models import DONE, ERROR, INFO, SUPPORTED, TODO, UNSUPPORTED, Device, SetupStep, UserError
from locsim.platforms.base import Platform, Session

MIN_SDK = 31  # Android 12: first version with `cmd location providers`
PROVIDERS = ("gps", "network", "fused")  # gps is required; the others are best effort
SHELL_PACKAGE = "com.android.shell"  # adb shell commands run as this package
TIMEOUT = 15.0

INSTALL_HINT = (
    "Android support needs adb (Android platform-tools). Install it and restart LocSim: "
    "macOS `brew install android-platform-tools`, Linux `sudo apt install adb`, Windows: download "
    "platform-tools from developer.android.com/tools/releases/platform-tools and add it to PATH. "
    "Or point LocSim at it with `--adb /path/to/adb`."
)


class AdbError(Exception):
    """An adb command failed. The message is adb's own error output."""


# --------------------------------------------------------------------------- helpers


def find_adb(explicit: Optional[str] = None) -> Optional[str]:
    """Locate the adb binary: --adb, $LOCSIM_ADB, PATH, then the usual Android SDK folders."""
    candidates = [explicit, os.environ.get("LOCSIM_ADB"), shutil.which("adb")]
    executable = "adb.exe" if os.name == "nt" else "adb"
    for sdk in (
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        "~/Library/Android/sdk",  # macOS (Android Studio)
        "~/Android/Sdk",  # Linux (Android Studio)
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"),  # Windows
    ):
        if sdk:
            candidates.append(os.path.join(os.path.expanduser(sdk), "platform-tools", executable))
    return next((c for c in candidates if c and os.path.isfile(c) and os.access(c, os.X_OK)), None)


@dataclass
class AdbDevice:
    """One line of `adb devices -l`."""

    serial: str
    state: str  # "device" (ready), "unauthorized", "offline", "no permissions", ...
    props: Dict[str, str] = field(default_factory=dict)  # model, product, transport_id, ...


def parse_devices(output: str) -> List[AdbDevice]:
    """Parse `adb devices -l`."""
    devices = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 2 or line.startswith(("List of devices", "*")):
            continue
        state = "no permissions" if parts[1] == "no" else parts[1]
        props = dict(m.groups() for m in (re.match(r"^(\w+):(\S+)$", p) for p in parts[2:]) if m)
        devices.append(AdbDevice(parts[0], state, props))
    return devices


def connection_label(serial: str) -> str:
    if serial.startswith("emulator-"):
        return "Emulator"
    if ":" in serial or "._adb-tls-connect." in serial:  # ip:port, or wireless-debugging mDNS name
        return "Wi-Fi"
    return "USB"


def _debugging_step(state: str) -> SetupStep:
    title = "Allow USB debugging"
    if state == "device":
        return SetupStep("usb-debugging", title, DONE, "USB debugging is authorized for this computer.")
    how_to = [
        "On the phone: Settings → About phone → tap “Build number” 7 times to unlock Developer options.",
        "Settings → System → Developer options → turn on “USB debugging”.",
        "Connect the cable and tap “Allow” (tick “Always allow from this computer”).",
    ]
    if state == "unauthorized":
        return SetupStep("usb-debugging", title, TODO, "Tap “Allow” on the phone's USB debugging prompt.", how_to)
    if state == "no permissions":
        return SetupStep(
            "usb-debugging", title, ERROR, "This computer has no permission to use the device (on Linux: udev rules)."
        )
    return SetupStep("usb-debugging", title, TODO, f"The device is {state}. Reconnect the cable.", how_to)


# --------------------------------------------------------------------------- session


class _AndroidSession(Session):
    """Test location providers installed through adb shell."""

    method = "adb test location providers"
    keepalive = 1.0  # send a fresh fix every second so apps waiting for updates keep getting them
    persists_after_close = True  # test providers stay until removed

    def __init__(self, platform: "AndroidPlatform", serial: str) -> None:
        self._platform = platform
        self._serial = serial
        self._providers: List[str] = []  # test providers we installed

    async def _shell(self, command: str) -> str:
        return await self._platform.shell(self._serial, command)

    async def _install_providers(self) -> None:
        await self._shell(f"appops set {SHELL_PACKAGE} android:mock_location allow")
        if (await self._shell("cmd location is-location-enabled")).strip() == "false":
            await self._shell("cmd location set-location-enabled true")
            self._platform.location_turned_on.add(self._serial)  # turned back off on restore
        for provider in PROVIDERS:
            try:
                try:
                    await self._shell(f"cmd location providers add-test-provider {provider}")
                except AdbError as error:
                    if "already exists" not in str(error):  # left over from an earlier run: reuse it
                        raise
                await self._shell(f"cmd location providers set-test-provider-enabled {provider} true")
                self._providers.append(provider)
            except AdbError as error:
                if provider == "gps":
                    raise UserError(f"Android refused to add a test GPS provider: {error}") from error

    async def set_location(self, latitude: float, longitude: float) -> None:
        if not self._providers:
            await self._install_providers()
        # One round trip for every provider.
        await self._shell(
            "; ".join(
                f"cmd location providers set-test-provider-location {p} "
                f"--location {latitude:.7f},{longitude:.7f} --accuracy 3"
                for p in self._providers
            )
        )

    async def clear_location(self) -> None:
        commands = []
        for provider in self._providers or PROVIDERS:
            commands.append(f"cmd location providers set-test-provider-enabled {provider} false")
            commands.append(f"cmd location providers remove-test-provider {provider}")
        if self._serial in self._platform.location_turned_on:
            commands.append("cmd location set-location-enabled false")
        commands.append(f"appops set {SHELL_PACKAGE} android:mock_location default")
        # Removing a provider that's already gone fails harmlessly, so only the exit code (adb could
        # reach the device, and the final command worked) decides whether restoring succeeded.
        await self._platform.shell(self._serial, "; ".join(commands), check="exit")
        self._providers = []
        self._platform.location_turned_on.discard(self._serial)

    async def close(self) -> None:
        pass  # adb is connectionless; nothing to release

    @property
    def alive(self) -> bool:
        return self._platform.is_online(self._serial)


# --------------------------------------------------------------------------- platform


class AndroidPlatform(Platform):
    name = "android"
    label = "Android"

    def __init__(self, adb_path: Optional[str] = None) -> None:
        super().__init__()
        self.adb = find_adb(adb_path)
        self._online: Set[str] = set()  # serials in the "device" state at the last scan
        self.location_turned_on: Set[str] = set()  # devices whose Location switch LocSim turned on

    def unavailable_reason(self) -> Optional[str]:
        return None if self.adb else INSTALL_HINT

    def is_online(self, serial: str) -> bool:
        return serial in self._online

    # ------------------------------------------------------------------ adb plumbing

    async def _exec(self, *args: str) -> Tuple[int, str, str]:
        """Run adb and return (exit code, stdout, stderr)."""
        if not self.adb:
            raise UserError(INSTALL_HINT)
        process = await asyncio.create_subprocess_exec(
            self.adb, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), TIMEOUT)
        except asyncio.TimeoutError:
            process.kill()
            raise AdbError(f"`adb {' '.join(args[:3])}` timed out") from None
        return process.returncode or 0, stdout.decode(errors="replace"), stderr.decode(errors="replace")

    async def run_adb(self, *args: str) -> str:
        code, out, err = await self._exec(*args)
        if code != 0:
            raise AdbError((err or out).strip() or f"adb exited with code {code}")
        return out

    async def shell(self, serial: str, command: str, check: Literal["output", "exit", "none"] = "output") -> str:
        """Run a shell command on the device and return its output.

        check="output": fail on a non-zero exit code or a Java exception in the output. With several
            commands joined by `;` only the last exit code comes back, and `cmd` prints exceptions
            to stderr, so the text is checked too.
        check="exit":   fail only on a non-zero exit code.
        check="none":   never fail (best-effort probes).
        """
        code, out, err = await self._exec("-s", serial, "shell", command)
        failed = code != 0 or (check == "output" and "Exception" in out + err)
        if check != "none" and failed:
            lines = [line.strip() for line in (err + out).splitlines() if line.strip()]
            reason = next((line for line in lines if "Exception:" in line), lines[0] if lines else f"exit code {code}")
            raise AdbError(reason)
        return out

    # ------------------------------------------------------------------ discovery

    async def scan(self, force: bool = False) -> List[Device]:
        if not self.adb:
            return []
        entries = parse_devices(await self.run_adb("devices", "-l"))
        self._online = {e.serial for e in entries if e.state == "device"}
        return [await self._probe(entry) for entry in entries]

    async def _probe(self, entry: AdbDevice) -> Device:
        device = Device(
            platform=self.name,
            serial=entry.serial,
            os="Android",
            name=entry.props.get("model", "Android device").replace("_", " "),
            model=entry.props.get("model", "").replace("_", " "),
            connection=connection_label(entry.serial),
        )
        if entry.state != "device":
            device.setup = [_debugging_step(entry.state)]
            return device

        # One round trip; each command prints exactly one line, in this order.
        lines = (
            await self.shell(
                entry.serial,
                "getprop ro.product.manufacturer; getprop ro.product.model; getprop ro.build.version.release; "
                "getprop ro.build.version.sdk; settings get global device_name; cmd location is-location-enabled",
                check="none",
            )
        ).splitlines() + [""] * 6
        manufacturer, model, release, sdk, device_name, location_on = (line.strip() for line in lines[:6])

        device.model = " ".join(part for part in (manufacturer.capitalize(), model) if part) or device.model
        device.name = device_name if device_name and device_name != "null" else (model or device.name)
        device.os_version = release
        api_level = int(sdk) if sdk.isdigit() else 0
        if api_level >= MIN_SDK:
            device.support, device.support_note = SUPPORTED, f"Android {release} (API {api_level}): test location providers over adb."
        else:
            device.support = UNSUPPORTED
            device.support_note = (
                f"Android {release} (API {api_level or '?'}) lacks the shell commands LocSim uses. "
                "Android 12 or newer is needed."
            )

        device.setup = [
            _debugging_step(entry.state),
            SetupStep(
                "location",
                "Location services",
                DONE if location_on == "true" else INFO,
                "Location is on." if location_on == "true" else "Location is off. LocSim turns it on while simulating.",
            ),
            SetupStep(
                "mock-permission",
                "Mock location permission",
                INFO,
                "Granted to the ADB shell automatically when you simulate, and removed when you restore.",
            ),
        ]
        return device

    # ------------------------------------------------------------------ sessions

    async def open_session(self, device: Device) -> Session:
        if not self.is_online(device.serial):
            raise UserError("The Android device isn't connected or USB debugging isn't allowed yet.")
        return _AndroidSession(self, device.serial)
