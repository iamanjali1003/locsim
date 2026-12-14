import pytest

from locsim.models import DONE, INFO, TODO, UNSUPPORTED, Device, SetupStep, UserError, validate_coordinates


def make_device(*statuses: str, support: str = "ok") -> Device:
    steps = [SetupStep(f"step-{i}", f"Step {i}", status) for i, status in enumerate(statuses)]
    return Device(platform="demo", serial="x", os="iOS", support=support, setup=steps)


def test_device_is_ready_when_no_step_blocks():
    assert make_device(DONE, INFO).ready
    assert not make_device(DONE, TODO).ready
    assert not make_device(DONE, support=UNSUPPORTED).ready


def test_blocking_step_is_the_first_unfinished_one():
    device = make_device(DONE, TODO, TODO)
    assert device.blocking_step().id == "step-1"


def test_to_dict_includes_computed_fields():
    data = make_device(DONE).to_dict()
    assert data["id"] == "demo:x"
    assert data["ready"] is True
    assert data["setup"][0]["status"] == DONE


@pytest.mark.parametrize("lat,lng", [(0, 0), (90, 180), (-90, -180), (37.33, -122.0)])
def test_valid_coordinates(lat, lng):
    validate_coordinates(lat, lng)


@pytest.mark.parametrize("lat,lng", [(91, 0), (0, 181), (-90.1, 0), (0, -180.5)])
def test_invalid_coordinates(lat, lng):
    with pytest.raises(UserError):
        validate_coordinates(lat, lng)
