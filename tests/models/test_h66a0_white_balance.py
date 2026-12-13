"""White balance calibration and its independent diagnostic."""

import asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest

from custom_components.ha_govee_led_ble.models.h66a0 import MODEL
from custom_components.ha_govee_led_ble.models.vocab import Read, resolve
from custom_components.ha_govee_led_ble.runtime.commands import RejectedError, UnansweredError
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.intents import CalibrateWhiteBalance, Query, frames
from custom_components.ha_govee_led_ble.runtime.status import Reply, decode
from tests.fake_lamp import ADDRESS, frame

DIAGNOSTIC = Read.WHITE_BALANCE_CALIBRATED


@pytest.mark.parametrize("ble", ["1.00.01", "9.99.99"])
@pytest.mark.parametrize(
    ("firmware", "hardware", "action", "diagnostic"),
    [
        ("1.00.21", "6.01.00", True, False),
        ("1.00.22", "6.01.00", False, False),
        ("1.00.21", "6.01.01", False, False),
        ("1.01.15", None, False, False),
        ("1.01.16", None, False, True),
        (None, "6.01.00", False, False),
        ("bad", "6.01.00", False, False),
        ("1.00.21", "bad", False, False),
    ],
)
def test_independent_calibration_gates(ble, firmware, hardware, action, diagnostic) -> None:
    model = resolve(MODEL, ble, ble, wifi_firmware=firmware, wifi_hardware=hardware)
    if action:
        assert frames(model, CalibrateWhiteBalance()) == [frame(0x33, 0xA9, 0x12)]
    else:
        with pytest.raises(ValueError, match="calibration"):
            frames(model, CalibrateWhiteBalance())
    if diagnostic:
        assert DIAGNOSTIC in model.setting_reads
        assert frames(model, Query(DIAGNOSTIC)) == [frame(0xAA, 0xA9, 0x13)]
        for value in (0, 1):
            event = decode(model, frame(0xAA, 0xA9, 0x13, 0, value))
            assert isinstance(event, Reply) and event.fields[DIAGNOSTIC.value] is bool(value)
        assert decode(model, frame(0xAA, 0xA9, 0x13, 1, 2)) is None
    else:
        with pytest.raises(ValueError, match="cannot read"):
            frames(model, Query(DIAGNOSTIC))


@pytest.mark.parametrize("result", ["complete", "disconnect", "timeout", "refused", "early"])
async def test_calibration_only_finishes_on_its_report(hass, monkeypatch, result) -> None:
    device = Device(hass, ADDRESS, MODEL)
    device.identity.observe_advertisement(frozenset({(1, 1)}))
    device.identity.update(
        {
            "firmware": "1.00.00",
            "hardware": "1.00.00",
            "physical_ic_count": "14",
            "wifi_firmware": "1.00.21",
            "wifi_hardware": "6.01.00",
        }
    )
    assert device.state.value(DIAGNOSTIC.value) is None
    written = asyncio.Event()

    @asynccontextmanager
    async def connected():
        yield False

    async def write(packet):
        assert packet == frame(0x33, 0xA9, 0x12)
        device._frame(frame(0x33, 0xA9, int(result == "refused")))
        if result == "early":
            device._frame(frame(0xEE, 0x30, 0x12))
        written.set()

    send = AsyncMock(side_effect=write)
    monkeypatch.setattr(device.link, "session", connected)
    monkeypatch.setattr(device.link, "write", send)
    monkeypatch.setattr("custom_components.ha_govee_led_ble.runtime.commands._CALIBRATION_COMPLETION_TIMEOUT", 0.1)
    pending = asyncio.create_task(device.submit(CalibrateWhiteBalance()))
    async with asyncio.timeout(1):
        await written.wait()
    if result == "refused":
        with pytest.raises(RejectedError):
            await pending
    elif result == "early":
        assert await pending
    else:
        device._frame(frame(0xEE, 0x30, 0x01))
        assert not pending.done()
        if result in ("disconnect", "timeout"):
            if result == "disconnect":
                device._lost()
            with pytest.raises(UnansweredError):
                await pending
        else:
            device._frame(frame(0xEE, 0x30, 0x12))
            assert await pending
        device._frame(frame(0xEE, 0x30, 0x12))
    send.assert_awaited_once()
    assert device.state.value(DIAGNOSTIC.value) is None
