"""A thin Home Assistant smoke check for every shipped model."""

import pytest
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNKNOWN

from custom_components.ha_govee_led_ble.models.registry import MODELS
from custom_components.ha_govee_led_ble.models.vocab import Capability, resolve
from custom_components.ha_govee_led_ble.protocol.transport import BulkAssembly
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.intents import Brightness
from custom_components.ha_govee_led_ble.runtime.status import Reply, decode
from tests.conftest import call
from tests.fake_lamp import ADDRESS, Speaks, bulk_frames


@pytest.mark.parametrize("slots", [3, 4])
def test_combined_last_segment_page_requires_four_wire_slots(slots) -> None:
    model = resolve(MODELS["H6076"], "1.02.00", "1.00.00", (2, 1))
    payload = bytes([0xA5, 1 + slots * 4, 2, *([50, 1, 2, 3] * slots)])
    pending = BulkAssembly()
    result = [decode(model, packet, pending) for packet in bulk_frames(payload)][-1]
    if slots == 3:
        assert result is None
    else:
        assert isinstance(result, Reply)
        assert result.fields[("colour", 7)] == (1, 2, 3)


H6076_LAMP = pytest.mark.parametrize(
    "lamp",
    [
        Speaks(
            MODELS["H6076"],
            "ihoment_H6076_EEFF",
            b"1.02.00",
            b"1.00.00",
            "segments",
            4,
            advertised={0x8803: bytes([0xEC, 0, 2, 1])},
        )
    ],
    indirect=True,
)


@H6076_LAMP
@pytest.mark.parametrize("omitted", [None, 0x05, 0xA3, 0xA5])
async def test_combined_refresh_accepts_absent_records_and_full_wire_pages(hass, lamp, omitted) -> None:
    device = Device(hass, ADDRESS, MODELS["H6076"])
    device.advertisement(lamp.speaks.advertised, lamp.speaks.name)
    if omitted is not None:
        lamp.bulk_omissions[omitted] = 20
    try:
        await device.refresh()
        assert device.state.value("mode") == (None if omitted == 0x05 else ("static", 0))
        assert device.state.value(("colour", 7)) == (None if omitted == 0xA5 else (255, 255, 255))
        assert device.state.value("gradual") == (None if omitted == 0xA3 else 0)
        assert [packet[:5] for packet in lamp.written if packet[0] == 0xAC] == [bytes([0xAC, 3, 2, 0xA5, 0xA3])]
    finally:
        await device.release()


@H6076_LAMP
@pytest.mark.parametrize("base_records", ["present", "missing_brightness", "missing_all", "stale_match"])
async def test_combined_setup_and_brightness_confirmation_need_fresh_values(
    hass, setup_entry, lamp, base_records
) -> None:
    lamp.power, lamp.brightness = True, 40 if base_records == "stale_match" else 100
    initial_brightness = lamp.brightness
    missing = (1, 4, 5) if base_records == "missing_all" else (4,) if base_records == "missing_brightness" else ()
    lamp.bulk_omissions.update(dict.fromkeys(missing, 20))
    entry = await setup_entry("H6076")
    assert entry.state.value == "loaded", entry.reason
    device = entry.runtime_data.device
    assert device.state.field("power").observed is (None if 1 in missing else True)
    assert device.state.field("brightness").observed == (None if 4 in missing else initial_brightness)
    assert device.state.field("mode").observed == (None if 5 in missing else ("static", 0))
    assert device.state.value("gradual") == 0
    assert device.state.value(("colour", 7)) == (255, 255, 255)
    state = hass.states.get("light.govee_h6076")
    assert state is not None and state.state == (STATE_UNKNOWN if 1 in missing else STATE_ON)
    assert len([packet for packet in lamp.written if packet[:5] == bytes([0xAC, 3, 2, 0xA5, 0xA3])]) == 1

    if base_records == "stale_match":
        lamp.bulk_omissions[4] = 20
    lamp.written.clear()
    confirmed = await device.submit(Brightness(40))
    assert confirmed is (base_records == "present")
    brightness = device.state.field("brightness")
    assert brightness.confirmed is confirmed
    assert brightness.observed == (None if 4 in missing else 40)
    assert brightness.requested == 40
    assert device.link.connected
    await hass.async_block_till_done()
    state = hass.states.get("light.govee_h6076")
    assert state is not None
    assert ("brightness_pct" in state.attributes.get("unconfirmed_state_fields", [])) is not confirmed
    assert len([packet for packet in lamp.written if packet[:5] == bytes([0xAC, 3, 2, 0xA5, 0xA3])]) == (
        1 if confirmed else 2
    )
    assert not [packet for packet in lamp.written if packet[:2] == bytes([0xAA, 4])]

    if not confirmed:
        lamp.bulk_omissions.clear()
        await device.link.release()
        await device.refresh()
        assert device.state.field("brightness").confirmed


@pytest.mark.parametrize("omitted", [0x05, 0xA5])
@pytest.mark.parametrize(
    "lamp",
    [
        Speaks(
            MODELS["H60A6"],
            "ihoment_H60A6_EEFF",
            b"1.00.41",
            b"1.04.03",
            "segments",
            4,
            advertised={0x8803: bytes([0xEC, 0, 1, 3])},
            part_count=2,
        )
    ],
    indirect=True,
)
async def test_combined_mode_and_segment_requirements_survive_missing_records(hass, lamp, omitted) -> None:
    device = Device(hass, ADDRESS, MODELS["H60A6"])
    device.advertisement(lamp.speaks.advertised, lamp.speaks.name)
    lamp.bulk_omissions[omitted] = 1
    try:
        await device.refresh()
        requests = [packet for packet in lamp.written if packet[:6] == bytes([0xAC, 3, 3, 0x41, 0x30, 0xA5])]
        assert len(requests) == 2
        assert device.state.value("mode") == ("static", 0)
        assert device.state.value(("colour", 13)) == (255, 255, 255)
        assert device.state.value(("part", 0)) is None
    finally:
        await device.release()


@pytest.mark.parametrize(("model", "lamp"), [(model, model.sku) for model in MODELS.values()], indirect=["lamp"])
async def test_every_model_sets_up_controls_and_unloads(hass, setup_entry, model, lamp) -> None:
    entry = await setup_entry(model.sku)
    entity = f"light.govee_{model.sku.lower()}"
    resolved = entry.runtime_data.resolved

    state = await call(hass, entity)
    assert state.state == STATE_ON and not state.attributes.get("assumed_state")
    if resolved.restorable:
        assert state.attributes["segment_state_source"] == "observed"
    if Capability.RGB in resolved.capabilities:
        assert not (await call(hass, entity, rgb_color=[255, 0, 0])).attributes.get("assumed_state")
    if Capability.COLOUR_TEMP in resolved.capabilities:
        kelvin = resolved.commands.kelvin.low
        assert not (await call(hass, entity, color_temp_kelvin=kelvin)).attributes.get("assumed_state")
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        resolved = entry.runtime_data.resolved
        state = hass.states.get(entity)
        assert state is not None and not state.attributes.get("assumed_state")
        if resolved.restorable:
            assert state.attributes["segment_state_source"] == "observed"
            assert state.attributes["color_temp_kelvin"] == kelvin
    if entries := [e.display_label for e in entry.runtime_data.effect_entries() if e.source != "saved"]:
        state = await call(hass, entity, effect=entries[0])
        assert not state.attributes.get("assumed_state") and state.attributes.get("effect") == entries[0]
        if resolved.restorable:
            state = await call(hass, entity, effect="off")
            assert not state.attributes.get("assumed_state") and state.attributes.get("effect") == "off"
    assert (await call(hass, entity, "turn_off")).state == STATE_OFF
    assert await hass.config_entries.async_unload(entry.entry_id)
