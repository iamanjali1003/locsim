"""Fake devices, for trying the UI without a phone: `locsim --demo`.

Also used by the tests and to take the README screenshots. Nothing here touches real hardware.
"""

from __future__ import annotations

import asyncio
from typing import List

from locsim.models import DONE, INFO, LIMITED, SUPPORTED, TODO, Action, Device, SetupStep
from locsim.platforms.base import Platform, Session


class _DemoSession(Session):
    method = "demo, no real device"

    def __init__(self, delay: float) -> None:
        self._delay = delay

    async def set_location(self, latitude: float, longitude: float) -> None:
        await asyncio.sleep(self._delay)

    async def clear_location(self) -> None:
        await asyncio.sleep(self._delay)

    async def close(self) -> None:
        pass


class DemoPlatform(Platform):
    name = "demo"
    label = "Demo devices"

    def __init__(self, delay: float = 0.4) -> None:
        super().__init__()
        self.delay = delay  # simulated device latency, in seconds
        self.ipad_developer_mode = False  # the demo iPad starts with Developer Mode off

    async def scan(self, force: bool = False) -> List[Device]:
        trusted = SetupStep("trust", "Trust this computer", DONE, "Paired with this computer.")
        disk_image = SetupStep(
            "disk-image", "Developer Disk Image", INFO, "Mounted automatically the first time you simulate."
        )
        iphone = Device(
            platform=self.name,
            serial="demo-iphone",
            os="iOS",
            name="Demo iPhone",
            model="iPhone 16 Pro",
            os_version="26.1",
            support=SUPPORTED,
            support_note="iOS 26.1: no-root tunnel + Personalized Developer Disk Image.",
            setup=[trusted, SetupStep("developer-mode", "Developer Mode", DONE, "Developer Mode is on."), disk_image],
        )
        pixel = Device(
            platform=self.name,
            serial="demo-pixel",
            os="Android",
            name="Demo Pixel",
            model="Google Pixel 9",
            os_version="16",
            support=SUPPORTED,
            support_note="Android 16 (API 36): test location providers over adb.",
            setup=[
                SetupStep("usb-debugging", "Allow USB debugging", DONE, "USB debugging is authorized."),
                SetupStep("location", "Location services", DONE, "Location is on."),
                SetupStep("mock-permission", "Mock location permission", INFO, "Granted automatically when you simulate."),
            ],
        )
        developer_mode = (
            SetupStep("developer-mode", "Developer Mode", DONE, "Developer Mode is on.")
            if self.ipad_developer_mode
            else SetupStep(
                "developer-mode",
                "Developer Mode",
                TODO,
                "Apple requires it for location simulation on iOS 16 and newer.",
                instructions=[
                    "Click “Show in Settings”. The switch is hidden until a developer tool asks for it.",
                    "On the device: Settings → Privacy & Security → Developer Mode → turn it on → Restart.",
                    "After the restart, unlock it, tap “Turn On” and enter your passcode.",
                ],
                actions=[
                    Action("reveal-developer-mode", "Show in Settings"),
                    Action("enable-developer-mode", "Turn on automatically (no-passcode iPhones)"),
                ],
            )
        )
        ipad = Device(
            platform=self.name,
            serial="demo-ipad",
            os="iOS",
            name="Demo iPad",
            model="iPad Air (M2)",
            os_version="17.2",
            connection="Wi-Fi",
            support=LIMITED,
            support_note="iOS 17.2: uses macOS's built-in device tunnel.",
            setup=[trusted, developer_mode, disk_image],
        )
        return [iphone, pixel, ipad]

    async def run_action(self, device: Device, action: str) -> str:
        await asyncio.sleep(self.delay)
        if action == "reveal-developer-mode":
            return "Done. On the device, open Settings → Privacy & Security → Developer Mode."
        if action == "enable-developer-mode":
            self.ipad_developer_mode = True
            return "Developer Mode is on."
        return await super().run_action(device, action)

    async def open_session(self, device: Device) -> Session:
        self.progress(f"Connecting to {device.name}…")
        await asyncio.sleep(self.delay)
        return _DemoSession(self.delay)
