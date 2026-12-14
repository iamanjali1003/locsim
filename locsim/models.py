"""Plain data types shared by the service, the platforms and the HTTP API."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

# Status of a setup step. The UI picks the icon and colour from it.
DONE = "done"  # finished, nothing to do
TODO = "todo"  # the user has to do something before simulating
INFO = "info"  # informational, never blocks
ERROR = "error"  # cannot be fixed from here (e.g. unsupported OS version)

# Whether location simulation can work on a device at all.
SUPPORTED = "ok"
LIMITED = "warn"
UNSUPPORTED = "error"


class UserError(Exception):
    """An error whose message is written for the person using the app and shown as-is in the UI."""


def describe_error(error: BaseException) -> str:
    """Compact `ErrorType: message` text for logs (many library errors have an empty message)."""
    text = str(error).strip()
    return f"{type(error).__name__}: {text}" if text else type(error).__name__


def validate_coordinates(latitude: float, longitude: float) -> None:
    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        raise UserError("Latitude must be between -90 and 90, and longitude between -180 and 180.")


@dataclass
class Action:
    """A button the UI shows on a setup step, e.g. "Show in Settings"."""

    id: str
    label: str


@dataclass
class SetupStep:
    """One item of a device's setup checklist."""

    id: str
    title: str
    status: str = TODO
    detail: str = ""  # one-line explanation
    instructions: List[str] = field(default_factory=list)  # numbered how-to, shown while not done
    actions: List[Action] = field(default_factory=list)


@dataclass
class Device:
    """A connected phone or tablet, as reported by one platform."""

    platform: str  # the backend that owns it: "ios", "android" or "demo"
    serial: str  # UDID on iOS, adb serial on Android
    os: str  # "iOS" or "Android", for display
    name: str = ""
    model: str = ""
    os_version: str = ""
    connection: str = "USB"  # "USB", "Wi-Fi" or "Emulator"
    support: str = SUPPORTED
    support_note: str = ""  # how simulation works on this OS version, or why it can't
    setup: List[SetupStep] = field(default_factory=list)

    @property
    def id(self) -> str:
        """Unique across platforms, e.g. "ios:00008140-..." or "android:emulator-5554"."""
        return f"{self.platform}:{self.serial}"

    @property
    def ready(self) -> bool:
        """True when nothing blocks simulating a location on this device."""
        return self.support != UNSUPPORTED and self.blocking_step() is None

    def blocking_step(self) -> Optional[SetupStep]:
        return next((step for step in self.setup if step.status in (TODO, ERROR)), None)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data.update(id=self.id, ready=self.ready)
        return data


@dataclass
class LogEntry:
    """One line of the activity log shown in the UI."""

    time: float
    level: str  # "info", "ok", "warn" or "error"
    message: str
