"""Android platform tests. adb is replaced by an in-memory fake, so no device or SDK is needed."""

import asyncio
from typing import List, Tuple

import pytest

from locsim.models import UNSUPPORTED, UserError
from locsim.platforms.android import AdbError, AndroidPlatform, connection_label, parse_devices

DEVICES_OUTPUT = """List of devices attached
R58M123ABC             device usb:1-1 product:beyond1 model:SM_G973F device:beyond1 transport_id:1
emulator-5554          device product:sdk_gphone64 model:sdk_gphone64 device:emu64x transport_id:2
192.168.1.20:5555      unauthorized transport_id:3
0123456789ABCDEF       no permissions (missing udev rules? user is in the plugdev group); see [http://developer.android.com/tools/device.html]
"""


def test_parse_devices():
    devices = parse_devices(DEVICES_OUTPUT)
    assert [d.serial for d in devices] == ["R58M123ABC", "emulator-5554", "192.168.1.20:5555", "0123456789ABCDEF"]
    assert [d.state for d in devices] == ["device", "device", "unauthorized", "no permissions"]
    assert devices[0].props["model"] == "SM_G973F"


@pytest.mark.parametrize(
    "serial,label",
    [("R58M123ABC", "USB"), ("emulator-5554", "Emulator"), ("192.168.1.20:5555", "Wi-Fi"),
     ("adb-R58M-abc._adb-tls-connect._tcp", "Wi-Fi")],
)
def test_connection_label(serial, label):
    assert connection_label(serial) == label


class FakeAdb(AndroidPlatform):
    """AndroidPlatform with `adb` answered from memory; records every shell command."""

    def __init__(self, sdk: str = "34") -> None:
        super().__init__()
        self.adb = "/fake/adb"
        self.sdk = sdk
        self.commands: List[str] = []
        self.fail_on: str = ""

    async def _exec(self, *args: str) -> Tuple[int, str, str]:
        if args[0] == "devices":
            return 0, "List of devices attached\nSERIAL1 device model:Pixel_8\n", ""
        command = args[3]
        self.commands.append(command)
        if self.fail_on and self.fail_on in command:
            return 255, "", "Exception occurred while executing 'providers':\njava.lang.SecurityException: not allowed"
        if command.startswith("getprop"):
            return 0, f"google\nPixel 8\n14\n{self.sdk}\nMy Pixel\nfalse\n", ""
        if command == "cmd location is-location-enabled":
            return 0, "false\n", ""
        return 0, "", ""


def run(coroutine):
    return asyncio.run(coroutine)


def test_scan_reads_device_info():
    platform = FakeAdb()
    [device] = run(platform.scan())
    assert (device.name, device.model, device.os_version) == ("My Pixel", "Google Pixel 8", "14")
    assert device.ready


def test_old_android_is_unsupported():
    [device] = run(FakeAdb(sdk="30").scan())
    assert device.support == UNSUPPORTED and not device.ready


def test_session_installs_providers_then_cleans_up():
    platform = FakeAdb()
    [device] = run(platform.scan())

    async def scenario():
        session = await platform.open_session(device)
        await session.set_location(1.5, 2.5)
        await session.clear_location()

    platform.commands.clear()
    run(scenario())
    joined = "\n".join(platform.commands)
    assert platform.commands[0] == "appops set com.android.shell android:mock_location allow"
    assert "cmd location set-location-enabled true" in joined  # location was off, so it's turned on
    for provider in ("gps", "network", "fused"):
        assert f"add-test-provider {provider}" in joined
        assert f"set-test-provider-location {provider} --location 1.5000000,2.5000000" in joined
        assert f"remove-test-provider {provider}" in joined
    assert "android:mock_location default" in platform.commands[-1]
    assert "set-location-enabled false" in platform.commands[-1]  # ...and turned back off


def test_refused_gps_provider_is_a_user_error():
    platform = FakeAdb()
    platform.fail_on = "add-test-provider gps"
    [device] = run(platform.scan())

    async def scenario():
        session = await platform.open_session(device)
        await session.set_location(1, 2)

    with pytest.raises(UserError, match="SecurityException"):
        run(scenario())


def test_restore_reports_unreachable_device():
    platform = FakeAdb()
    [device] = run(platform.scan())

    async def scenario():
        session = await platform.open_session(device)
        await session.set_location(1, 2)
        platform.fail_on = "remove-test-provider"  # e.g. "device not found" mid-restore
        await session.clear_location()

    with pytest.raises(AdbError):
        run(scenario())


def test_shell_detects_exceptions_in_output():
    platform = FakeAdb()
    platform.fail_on = "boom"
    with pytest.raises(AdbError, match="SecurityException"):
        run(platform.shell("SERIAL1", "boom"))
