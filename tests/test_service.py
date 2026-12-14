"""Service tests, run against the demo platform (no hardware needed)."""

import asyncio

import pytest

from locsim.models import UserError
from locsim.platforms.demo import DemoPlatform
from locsim.service import LocationService


def with_service(scenario):
    """Run `scenario(service)` against a started service, then shut it down."""

    async def main():
        service = LocationService([DemoPlatform(delay=0)])
        await service.start()
        try:
            await scenario(service)
        finally:
            await service.shutdown()

    asyncio.run(main())


def test_finds_demo_devices_and_selects_a_ready_one():
    async def scenario(service):
        assert len(service.devices) == 3
        assert service.devices[service.selected].ready

    with_service(scenario)


def test_simulate_and_restore():
    async def scenario(service):
        await service.set_location(37.33, -122.0)
        assert service.current == (37.33, -122.0)
        assert service.status()["session"]["connected"]
        await service.restore()
        assert service.current is None

    with_service(scenario)


def test_rejects_invalid_coordinates():
    async def scenario(service):
        with pytest.raises(UserError):
            await service.set_location(95, 0)

    with_service(scenario)


def test_cannot_switch_devices_while_simulating():
    async def scenario(service):
        await service.set_location(1, 2)
        with pytest.raises(UserError, match="Restore"):
            await service.select("demo:demo-pixel")

    with_service(scenario)


def test_setup_action_unblocks_a_device():
    async def scenario(service):
        await service.select("demo:demo-ipad")
        with pytest.raises(UserError, match="Developer Mode"):
            await service.set_location(1, 2)
        await service.run_action("enable-developer-mode")
        assert service.devices["demo:demo-ipad"].ready
        await service.set_location(1, 2)

    with_service(scenario)


class FlakyDemo(DemoPlatform):
    """Demo platform whose simulations outlive the connection (like Android) and whose device can vanish."""

    def __init__(self):
        super().__init__(delay=0)
        self.cleared = 0
        self.gone = False

    async def scan(self, force=False):
        devices = await super().scan(force)
        return [] if self.gone else devices

    async def open_session(self, device):
        session = await super().open_session(device)
        session.persists_after_close = True
        platform = self

        original_clear = session.clear_location

        async def clear_location():
            platform.cleared += 1
            await original_clear()

        session.clear_location = clear_location
        return session


def test_restore_after_device_vanished_clears_it_when_it_returns():
    async def main():
        platform = FlakyDemo()
        service = LocationService([platform])
        await service.start()
        try:
            await service.set_location(1, 2)
            platform.gone = True
            await service.refresh()
            await service.restore()  # must not get stuck on "No device selected"
            assert service.current is None and platform.cleared == 0
            platform.gone = False
            await service.refresh()
            service._last_reconnect = 0
            await service._clear_after_reconnect()
            assert platform.cleared == 1
        finally:
            await service.shutdown()

    asyncio.run(main())


def test_shutdown_restores_the_location():
    async def main():
        service = LocationService([DemoPlatform(delay=0)])
        await service.start()
        await service.set_location(1, 2)
        await service.shutdown()
        assert service.current is None
        assert any("Restored" in entry["message"] for entry in service.status()["log"])

    asyncio.run(main())
