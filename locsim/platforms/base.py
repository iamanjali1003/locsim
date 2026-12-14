"""The contract every device platform implements.

A *platform* finds the devices of one family (iOS, Android, ...) and opens *sessions* to them.
A *session* is an open channel to one device's location service.

The service layer only talks to these two interfaces, so supporting a new kind of device means
adding one module to this package; nothing else has to change.
"""

from __future__ import annotations

import abc
from typing import Callable, List, Optional

from locsim.models import Device, UserError

LogFn = Callable[..., None]  # log(message, level="info")
ProgressFn = Callable[[Optional[str]], None]  # progress("Mounting…"), progress(None) to clear


class Session(abc.ABC):
    """An open channel to one device's location service."""

    #: How the session is connected, shown in the UI (e.g. "userspace tunnel").
    method: str = ""
    #: Re-send the location every N seconds while simulating. None if a single send is enough.
    keepalive: Optional[float] = None
    #: Whether a simulated location outlives the session. If so, it must be cleared explicitly.
    persists_after_close: bool = False

    @abc.abstractmethod
    async def set_location(self, latitude: float, longitude: float) -> None:
        """Make the device report this location."""

    @abc.abstractmethod
    async def clear_location(self) -> None:
        """Stop simulating, so the device goes back to its real GPS location."""

    @abc.abstractmethod
    async def close(self) -> None:
        """Release the connection. Must not raise."""

    @property
    def alive(self) -> bool:
        """False once the connection is known to be gone (cable pulled, device rebooted, ...)."""
        return True


class Platform(abc.ABC):
    """Finds devices of one family and opens location sessions to them."""

    name: str = ""  # short id used in device ids, e.g. "ios"
    label: str = ""  # display name, e.g. "iPhone & iPad"

    def __init__(self) -> None:
        # The service replaces these so platforms can report what they are doing.
        self.log: LogFn = lambda message, level="info": None
        self.progress: ProgressFn = lambda message: None

    def unavailable_reason(self) -> Optional[str]:
        """Why this platform can't be used on this computer (e.g. a missing tool), or None."""
        return None

    @abc.abstractmethod
    async def scan(self, force: bool = False) -> List[Device]:
        """Return the devices of this family connected right now.

        Called every few seconds, so implementations may cache slow probes; `force` asks for
        fresh data (the user pressed Refresh).
        """

    async def run_action(self, device: Device, action: str) -> str:
        """Run an action offered by one of the device's setup steps. Returns a success message."""
        raise UserError(f"Unknown action: {action}")

    @abc.abstractmethod
    async def open_session(self, device: Device) -> Session:
        """Prepare the device (if needed) and open a channel to its location service."""
