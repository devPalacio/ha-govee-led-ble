"""Four screen edges share a register with two retained bytes."""

from dataclasses import replace

import pytest

from custom_components.ha_govee_led_ble.models.h66a0 import MODEL
from custom_components.ha_govee_led_ble.models.vocab import Pacing
from custom_components.ha_govee_led_ble.runtime.commands import UnansweredError
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.intents import EdgeBrightness
from tests.fake_lamp import ADDRESS, frame
from tests.models.test_h66a0_video import SPEAKS


@pytest.mark.parametrize("lamp", [SPEAKS], indirect=True)
async def test_edges_read_merge_and_confirm(hass, lamp, monkeypatch) -> None:
    device = Device(hass, ADDRESS, replace(MODEL, pacing=Pacing(reply=0.02, read=0.02)))
    query = frame(0xAA, 0xAE, 1)
    levels = (12, 34, 56, 78)
    lamp.edges = bytes([1, 4, 90, 80, 70, 60, 42, 17])
    try:
        assert await device.submit(EdgeBrightness(levels))
        assert [f for f in lamp.written if f[1] == 0xAE] == [query, frame(0x33, 0xAE, 1, 4, *levels, 42, 17), query]
        lamp.drop[0xAE] = 1
        lamp.written.clear()
        with pytest.raises(UnansweredError, match="fresh complete edge"):
            await device.submit(EdgeBrightness(levels))
        assert [f for f in lamp.written if f[1] == 0xAE] == [query]
        apply = lamp._apply

        def lose_pair(command, data):
            apply(command, data)
            if data[1] == 0xAE:
                lamp.edges = lamp.edges[:-1] + b"\x00"

        monkeypatch.setattr(lamp, "_apply", lose_pair)
        assert not await device.submit(EdgeBrightness(levels))
        assert not device.state.field("relative_brightness").confirmed
    finally:
        await device.release()
