"""Device platforms. Each module implements the `Platform` / `Session` contract from `base.py`."""

from __future__ import annotations

from typing import List, Optional, Sequence

from locsim.platforms.base import Platform, Session

__all__ = ["Platform", "Session", "load_platforms"]

ALL = ("ios", "android")


def load_platforms(demo: bool = False, only: Sequence[str] = ALL, adb_path: Optional[str] = None) -> List[Platform]:
    """Create the platforms to use. Imports are lazy, so e.g. demo mode never loads pymobiledevice3."""
    if demo:
        from locsim.platforms.demo import DemoPlatform

        return [DemoPlatform()]

    platforms: List[Platform] = []
    if "ios" in only:
        from locsim.platforms.ios import IOSPlatform

        platforms.append(IOSPlatform())
    if "android" in only:
        from locsim.platforms.android import AndroidPlatform

        platforms.append(AndroidPlatform(adb_path))
    return platforms
