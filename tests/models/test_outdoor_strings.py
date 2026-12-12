"""H7020 settings and upload routes exercised with a synthetic lamp."""

import asyncio

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.ha_govee_led_ble.const import CONF_CONNECTION_MODE, CONNECTION_MODE_HOLD, DOMAIN, address_id
from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.effects.templates import layered_template
from custom_components.ha_govee_led_ble.models.vocab import Register
from custom_components.ha_govee_led_ble.runtime.commands import RejectedError
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.intents import Colour, Scene, SegmentColour, SetRegister
from tests.conftest import call, govee_entry
from tests.fake_lamp import A3_FINAL_INDEX, A3_PREFIX, ADDRESS, frame

LAMP_SKU = "H7020"


async def test_string_count_select_rereads_the_new_geometry(hass, setup_entry, lamp) -> None:
    lamp.power = True
    entry = govee_entry(LAMP_SKU, options={CONF_CONNECTION_MODE: CONNECTION_MODE_HOLD})
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    address = address_id(ADDRESS)
    registry.async_get_or_create(
        "switch", DOMAIN, f"{address}_power_off_memory", config_entry=entry, suggested_object_id="old_memory"
    )
    await setup_entry(entry)
    select = registry.async_get_entity_id("select", DOMAIN, f"{address}_configured_strings")
    memory = registry.async_get_entity_id("switch", DOMAIN, f"{address}_power_off_memory")
    assert select is not None and memory == "switch.old_memory"
    assert hass.states.get(select).state == "2"
    assert hass.states.get(memory).state == "off"
    assert (await call(hass, memory, domain="switch")).state == "on"
    assert (await call(hass, memory, "turn_off", domain="switch")).state == "off"
    assert [packet[2] for packet in lamp.written if packet[:2] == b"\x33\x41"] == [1, 0]
    client = lamp.clients[-1]
    for strings, mask in [(1, "ff7f0000"), (2, "ffffff3f")]:
        mark = len(lamp.written)
        state = await call(hass, select, "select_option", domain="select", option=str(strings))
        assert state.state == str(strings)
        assert entry.runtime_data.resolved.segments == 15 * strings
        assert [packet[2] for packet in lamp.written[mark:] if packet[:2] == b"\xaa\xa5"] == list(
            range(1, 5 * strings + 1)
        )
        mark = len(lamp.written)
        await call(hass, "light.govee_h7020", rgb_color=(strings, 0, 0))
        (static,) = [packet for packet in lamp.written[mark:] if packet[:4] == b"\x33\x05\x15\x01"]
        assert static[12:16].hex() == mask
        assert lamp.clients[-1] is client and client.connected

    lamp.ignore_writes = True
    with pytest.raises(HomeAssistantError):
        await call(hass, select, "select_option", domain="select", option="1")
    assert hass.states.get(select).state == "2"
    assert not client.connected


async def test_queued_mask_and_section_use_confirmed_configured_count(setup_entry, lamp) -> None:
    lamp.power = True
    entry = await setup_entry(govee_entry(LAMP_SKU, options={CONF_CONNECTION_MODE: CONNECTION_MODE_HOLD}))
    device: Device = entry.runtime_data.device
    assert await device.submit(SetRegister(Register.CONFIGURED_STRINGS, 1))
    client = lamp.clients[-1]
    for strings, mask in [(2, "ffffff3f"), (1, "ff7f0000")]:
        mark = len(lamp.written)
        lamp.write_started, lamp.write_gate = asyncio.Event(), asyncio.Event()
        count = asyncio.create_task(device.submit(SetRegister(Register.CONFIGURED_STRINGS, strings)))
        await asyncio.wait_for(lamp.write_started.wait(), 1)

        async def queued(intent: Colour | SegmentColour, started: asyncio.Event) -> bool:
            started.set()
            return await device.submit(intent)

        whole_started, section_started = asyncio.Event(), asyncio.Event()
        whole = asyncio.create_task(queued(Colour((strings, 0, 0)), whole_started))
        section = asyncio.create_task(queued(SegmentColour((((16,), (0, strings, 0)),)), section_started))
        await asyncio.wait_for(asyncio.gather(whole_started.wait(), section_started.wait()), 1)
        lamp.write_gate.set()
        confirmed, painted, individual = await asyncio.gather(count, whole, section, return_exceptions=True)
        assert confirmed is painted is True
        masks = [packet[12:16].hex() for packet in lamp.written[mark:] if packet[:4] == b"\x33\x05\x15\x01"]
        if strings == 2:
            assert individual is True
            assert masks == [mask, "00800000"]
        else:
            assert isinstance(individual, ValueError)
            assert masks == [mask]
        assert lamp.clients[-1] is client and client.connected


@pytest.mark.parametrize(("preset", "selector"), [(17, "fc01"), (18, "fc01"), (19, "fd01"), (None, "1108")])
async def test_scene_and_template_uploads_check_their_own_ack_byte(
    setup_entry, lamp, monkeypatch, preset, selector
) -> None:
    entry = await setup_entry(LAMP_SKU)
    device = entry.runtime_data.device
    model = entry.runtime_data.resolved
    intent = Scene("candy") if preset is None else compile_content(model, layered_template(model, preset)).intent
    original = lamp.handle
    status = 1

    def handle(client, data):
        if data[:2] == bytes((A3_PREFIX, A3_FINAL_INDEX)):
            lamp.written.append(data)
            statuses = (status, 1 - status) if preset is None else (1 - status, status)
            client.notify(frame(A3_PREFIX, 2, *statuses))
        else:
            original(client, data)

    monkeypatch.setattr(lamp, "handle", handle)
    mark = len(lamp.written)
    with pytest.raises(RejectedError):
        await device.submit(intent)
    assert not any(packet[:3] == b"\x33\x05\x04" for packet in lamp.written[mark:])

    status = 0
    assert await device.submit(intent)
    assert lamp.mode == bytes.fromhex(f"04{selector}")
