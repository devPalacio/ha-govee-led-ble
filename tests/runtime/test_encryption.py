"""Choosing v1, v2 or plaintext as the reference does, and fail-closed errors at the runtime and HA boundaries."""

import asyncio
from dataclasses import replace
from datetime import timedelta

import pytest
from bleak.exc import BleakError
from homeassistant.components.bluetooth import BluetoothServiceInfo
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util.dt import utcnow
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.components.bluetooth import inject_bluetooth_service_info

from custom_components.ha_govee_led_ble.const import CONF_CONNECTION_MODE, CONNECTION_MODE_HOLD
from custom_components.ha_govee_led_ble.models.vocab import Capability
from custom_components.ha_govee_led_ble.protocol.encryption_v1 import HANDSHAKE_KEY as V1_HANDSHAKE_KEY
from custom_components.ha_govee_led_ble.protocol.encryption_v1 import V1_SCHEME, v1_transform
from custom_components.ha_govee_led_ble.protocol.encryption_v2 import HANDSHAKE_MAGIC, V2_SCHEME, seal
from custom_components.ha_govee_led_ble.protocol.transport import REPORT_PREFIX
from custom_components.ha_govee_led_ble.runtime.encryption import EncryptionLatch, EncryptionSession
from tests.conftest import call, setup_loaded
from tests.fake_lamp import ADDRESS, Speaks, frame, lamp_for
from tests.lamps import SYNTHETIC_MODELS

MODEL = next(
    candidate
    for candidate in SYNTHETIC_MODELS.values()
    if {Capability.POWER, Capability.BRIGHTNESS} <= candidate.capabilities
    and not candidate.parts
    and candidate.video is None
)
ENTITY = f"light.govee_{MODEL.sku.lower()}"
ENCRYPTED_ADV = {0x8843: bytes.fromhex("ec00030100")}
PLAINTEXT_ADV = {0x8803: bytes.fromhex("ec00030100")}
V2_MARKER = b"\x01\x02\x00\x00"
V1_MARKER = b"\x01\x01\x00\x00"
PLAIN_MARKER = b"\x01\x00\x00\x00"


POWER_ON = bytes.fromhex("3301010000000000000000000000000000000033")
FORMAT_2_V0 = b"\x02\x00\x01\x00\x03\x01"
FORMAT_2_V2 = b"\x02\x02\x01\x00\x03\x01"


@pytest.mark.parametrize(
    ("flag", "marker", "chosen", "flag_after", "closes_on_flip"),
    [
        pytest.param(False, None, None, False, True, id="no-marker-unflagged-plaintext"),
        pytest.param(True, None, V1_SCHEME, True, True, id="no-marker-flagged-v1"),
        pytest.param(True, PLAIN_MARKER, V1_SCHEME, True, True, id="format-1-v0-follows-flag"),
        pytest.param(True, b"\x01\x03\x00\x00", V1_SCHEME, True, True, id="unknown-version-follows-flag"),
        pytest.param(True, b"\x00\x02\x00\x00", V1_SCHEME, True, True, id="unknown-format-follows-flag"),
        pytest.param(False, V1_MARKER, V1_SCHEME, False, False, id="v1-marker"),
        pytest.param(False, V2_MARKER, V2_SCHEME, False, False, id="v2-marker"),
        pytest.param(True, V2_MARKER, V2_SCHEME, True, False, id="v2-marker-over-flag"),
        pytest.param(True, FORMAT_2_V0, None, False, False, id="format-2-v0-clears-flag"),
        pytest.param(False, FORMAT_2_V2, V2_SCHEME, True, False, id="format-2-v2-sets-flag"),
    ],
)
def test_selection_follows_the_reference(flag, marker, chosen, flag_after, closes_on_flip) -> None:
    latch = EncryptionLatch(encrypted=flag)
    session = EncryptionSession(ADDRESS, latch)
    session.select(marker)
    assert session.ready is (chosen is None)
    assert session.min_mtu == (0 if chosen is None else chosen.min_mtu)
    assert latch.encrypted is flag_after
    assert session.observe_advertisement(encrypted=None) is False
    assert session.observe_advertisement(encrypted=flag_after) is False
    assert session.observe_advertisement(encrypted=not flag_after) is closes_on_flip


async def test_frames_after_the_final_reply_wait_for_the_cipher_and_drop_one_repeat() -> None:
    session = EncryptionSession(ADDRESS, EncryptionLatch())
    session.select(V1_MARKER)
    session.begin_handshake(23)
    key = bytes(range(0x10, 0x20))
    replies = (bytes.fromhex("e701") + key + bytes(2), bytes.fromhex("e702") + bytes(18))
    for plain in replies:
        step = session.next_handshake_step()
        assert step is not None
        reply = v1_transform(plain, V1_HANDSHAKE_KEY, encrypt=True)
        assert session.decode(reply) is None
        if plain is replies[-1]:
            session.decode(reply)
            session.decode(v1_transform(POWER_ON, key, encrypt=True))
        session.receive_handshake_reply(step[1], await step[1])
    assert session.next_handshake_step() is None
    assert session.take_held() == [POWER_ON]


def _speaks(*, advertised: dict[int, bytes] | None = None, marker: bytes | None = None) -> Speaks:
    base = lamp_for(MODEL.sku)
    return replace(base, advertised=ENCRYPTED_ADV if advertised is None else advertised, marker=marker)


@pytest.mark.parametrize("lamp", [_speaks(advertised=PLAINTEXT_ADV, marker=None)], indirect=True)
async def test_each_connect_follows_the_marker_it_reads(hass, lamp, setup_entry) -> None:
    entry = await setup_entry(MODEL.sku)
    assert entry.state is ConfigEntryState.LOADED
    lamp.clients[-1].lost(lamp.clients[-1])
    await hass.async_block_till_done()

    lamp.marker = V2_MARKER
    state = await call(hass, ENTITY, brightness_pct=40)
    assert state.state == STATE_ON
    assert state.attributes["brightness"] == round(40 * 255 / 100)
    assert lamp.clients[-1].cipher is not None


@pytest.mark.parametrize("lamp", [_speaks(marker=V2_MARKER)], indirect=True)
async def test_valid_encrypted_reports_apply_while_unauthenticated_and_replayed_frames_drop(
    hass, lamp, setup_entry
) -> None:
    lamp.power, lamp.brightness = True, 80
    await setup_loaded(setup_entry, MODEL, **{CONF_CONNECTION_MODE: CONNECTION_MODE_HOLD})

    client = lamp.clients[-1]
    assert client.cipher is not None
    _client_iv, device_iv, key = client.cipher
    counter = client.next_out_counter()

    client.raw_notify(seal(frame(REPORT_PREFIX, 0x20, 25), device_iv, key, counter))
    await hass.async_block_till_done()
    state = hass.states.get(ENTITY)
    assert state is not None and state.attributes["brightness"] == round(25 * 255 / 100)

    client.raw_notify(HANDSHAKE_MAGIC + bytes(48))
    client.raw_notify(b"\x00\x00\x99\x99" + bytes(36))
    client.raw_notify(seal(frame(REPORT_PREFIX, 0x20, 80), device_iv, key, counter))
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY)
    assert client.connected
    assert state is not None and state.attributes["brightness"] == round(25 * 255 / 100)


@pytest.mark.parametrize(
    "lamp",
    [
        pytest.param(_speaks(advertised=PLAINTEXT_ADV, marker=b"\x02\x02\x01"), id="truncated-format-2"),
        pytest.param(_speaks(marker=b"\x01"), id="truncated-format-1"),
    ],
    indirect=True,
)
async def test_truncated_marker_blocks_setup_and_writes_nothing(hass, lamp, setup_entry) -> None:
    entry = await setup_entry(MODEL.sku)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert [packet for client in lamp.clients for packet in client.raw_written] == []


@pytest.mark.parametrize("lamp", [_speaks(advertised=PLAINTEXT_ADV, marker=V2_MARKER)], indirect=True)
async def test_marker_read_error_fails_the_connect_without_falling_back(hass, lamp, setup_entry) -> None:
    lamp.fail["read"] = BleakError("read failed")
    entry = await setup_entry(MODEL.sku)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert lamp.clients[-1].raw_written == []


@pytest.mark.parametrize(
    "lamp",
    [
        pytest.param(_speaks(advertised={}, marker=PLAIN_MARKER), id="explicit-v0-marker"),
        pytest.param(_speaks(advertised={}, marker=b"\x00\x00\x00\x00"), id="non-marker-bytes-without-88ec"),
        pytest.param(_speaks(marker=b"\x02\x00\x01\x00\x03\x01"), id="format-2-v0-overrides-encrypted-flag"),
    ],
    indirect=True,
)
async def test_plaintext_lamps_ignore_ota_2b12_and_accept_non_marker_payloads(hass, lamp, setup_entry) -> None:
    await setup_loaded(setup_entry, MODEL)

    state = await call(hass, ENTITY, brightness_pct=50)
    assert state.state == STATE_ON


@pytest.mark.parametrize("lamp", [_speaks(advertised=PLAINTEXT_ADV, marker=V2_MARKER)], indirect=True)
async def test_failed_reconnect_translates_service_and_poll_errors_cleanly(hass, lamp, setup_entry) -> None:
    await setup_loaded(setup_entry, MODEL)
    lamp.clients[-1].lost(lamp.clients[-1])
    await hass.async_block_till_done()

    lamp.marker = b"\x02\x02\x01"
    before = len(lamp.clients)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("light", "turn_on", {"entity_id": ENTITY}, blocking=True)
    assert not isinstance(err.value, ServiceValidationError)

    async_fire_time_changed(hass, utcnow() + timedelta(seconds=31))
    await hass.async_block_till_done()
    state = hass.states.get(ENTITY)
    assert state is not None and state.state == STATE_UNAVAILABLE
    assert [packet for client in lamp.clients[before:] for packet in client.raw_written] == []


@pytest.mark.parametrize("lamp", [_speaks(advertised=PLAINTEXT_ADV, marker=None)], indirect=True)
@pytest.mark.parametrize("hold", [True, False], ids=["hold", "release"])
async def test_encrypted_advertisement_waits_for_plaintext_disconnect_before_reconnecting(
    hass, lamp, hold: bool, setup_entry
) -> None:
    options = {CONF_CONNECTION_MODE: CONNECTION_MODE_HOLD} if hold else {}
    await setup_loaded(setup_entry, MODEL, **options)
    plaintext_client = lamp.clients[-1]
    gate = lamp.disconnect_gate = asyncio.Event()

    lamp.marker = V2_MARKER
    inject_bluetooth_service_info(
        hass,
        BluetoothServiceInfo(lamp.speaks.name, ADDRESS, -55, ENCRYPTED_ADV, {}, [], "local"),
    )
    await plaintext_client.disconnect_started.wait()
    if not hold:
        async_fire_time_changed(hass, utcnow() + timedelta(seconds=MODEL.pacing.idle_release + 1))
        cancelled = hass.async_create_task(
            hass.services.async_call("light", "turn_on", {"entity_id": ENTITY, "brightness_pct": 10}, blocking=True)
        )
        await asyncio.sleep(0)
        cancelled.cancel()
        with pytest.raises(asyncio.CancelledError):
            await cancelled
        turn_on = hass.async_create_task(
            hass.services.async_call("light", "turn_on", {"entity_id": ENTITY, "brightness_pct": 20}, blocking=True)
        )
        await asyncio.sleep(0)
    assert len(lamp.clients) == 1
    gate.set()
    lamp.disconnect_gate = None
    if not hold:
        await turn_on
    await hass.async_block_till_done()

    assert not plaintext_client.connected
    assert lamp.clients[-1].cipher is not None


@pytest.mark.parametrize("lamp", [_speaks(marker=V2_MARKER)], indirect=True)
async def test_small_mtu_is_rejected_until_backend_acquires_required_mtu(hass, lamp, setup_entry) -> None:
    lamp.mtu_size = 23
    entry = await setup_entry(MODEL.sku)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert lamp.clients[-1].raw_written == []

    lamp.acquired_mtu = 185
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    reloaded = hass.config_entries.async_get_entry(entry.entry_id)
    assert reloaded is not None and reloaded.state is ConfigEntryState.LOADED


@pytest.mark.parametrize("lamp", [_speaks(marker=V2_MARKER)], indirect=True)
@pytest.mark.parametrize(
    ("marker_action", "handshake_action"),
    [
        pytest.param(["stall"], [], id="stalled-marker-read"),
        pytest.param(["drop"], [], id="disconnect-during-marker-read"),
        pytest.param([], ["unanswered"], id="unanswered-handshake"),
        pytest.param([], ["corrupt"], id="corrupt-handshake"),
        pytest.param([], ["drop"], id="disconnect-during-handshake-write"),
        pytest.param([], ["reply_then_drop"], id="disconnect-after-handshake-reply"),
    ],
)
async def test_stalls_and_mid_connect_disconnects_recover_on_reload(
    hass, lamp, quick_reads, setup_entry, marker_action, handshake_action
) -> None:
    lamp.marker_action = list(marker_action)
    lamp.handshake = list(handshake_action)
    entry = await setup_entry(MODEL.sku)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not lamp.clients[-1].connected
    assert lamp.written == []

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    reloaded = hass.config_entries.async_get_entry(entry.entry_id)
    assert reloaded is not None and reloaded.state is ConfigEntryState.LOADED


@pytest.mark.parametrize(
    ("lamp", "speaks", "handshake"),
    [
        pytest.param(_speaks(marker=V1_MARKER), None, ["stray_then_accepted"], id="v1-marker-with-stray"),
        pytest.param(_speaks(marker=PLAIN_MARKER), 1, ["repeat_confirm"], id="flag-with-v0-marker-repeats-confirm"),
        pytest.param(_speaks(marker=None), 1, [], id="flag-without-marker"),
    ],
    indirect=["lamp"],
)
async def test_v1_lamps_connect_and_round_trip_encrypted_frames(hass, lamp, speaks, handshake, setup_entry) -> None:
    lamp.encryption = speaks
    lamp.handshake = list(handshake)
    lamp.power, lamp.brightness = True, 80
    await setup_loaded(setup_entry, MODEL)
    assert lamp.clients[-1].v1_key is not None

    state = await call(hass, ENTITY, brightness_pct=40)
    assert state.state == STATE_ON
    assert state.attributes["brightness"] == round(40 * 255 / 100)
    assert lamp.brightness == 40
