"""Runtime behaviour against a synthetic segmented lamp at the BLE boundary."""

import asyncio
import logging
from dataclasses import replace
from itertools import pairwise
from time import monotonic
from unittest.mock import patch

import pytest
from bleak.exc import BleakCharacteristicNotFoundError, BleakError

from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.models.catalogue import Scene as CatalogueScene
from custom_components.ha_govee_led_ble.models.catalogue import SceneType
from custom_components.ha_govee_led_ble.models.vocab import (
    SEGMENT_READS,
    STATE_READS,
    VERSION_READS,
    Case,
    ConnectRead,
    Control,
    Geometry,
    Music,
    Pacing,
    Read,
    Recipe,
    Register,
    Rule,
    SectionLayout,
    VideoSetting,
    When,
    rgbic_music,
)
from custom_components.ha_govee_led_ble.protocol.transport import A1_PREFIX, A3_PREFIX, COMMAND_PREFIX, QUERY_PREFIX
from custom_components.ha_govee_led_ble.protocol.writers import parts
from custom_components.ha_govee_led_ble.runtime.commands import MISSES_BEFORE_DROP, RejectedError, UnansweredError
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.intents import (
    BlackBorder,
    Brightness,
    Colour,
    MusicIntent,
    PaletteDiy,
    PartPower,
    Power,
    PutBack,
    Query,
    Scene,
    SegmentColour,
    SegmentColourTemp,
    SetLightCount,
    SetLowBlueLight,
    SetRegister,
    Snapshot,
    SwapParts,
    VideoIntent,
    WhiteBalance,
    complete,
    frames,
    steps,
)
from custom_components.ha_govee_led_ble.runtime.status import Reply, decode
from custom_components.ha_govee_led_ble.studio import SessionError, _require_restorable_video_settings
from tests.fake_lamp import ADDRESS, Domain, Lamp, Speaks, frame
from tests.lamps import BORDER_VIDEO, DIRECT_VIDEO, HVIDEO, PAIRED_MUSIC, PARTS
from tests.lamps import HRGBIC as MODEL

LAMP_SKU = MODEL.sku
FAST = replace(MODEL, pacing=Pacing(reply=0.05, read=0.1, state_poll=0, segment_poll=0))  # every poll reads all
SLOW = replace(MODEL, pacing=Pacing(reply=0.05, read=0.1))
COMBINED_PARTS = replace(
    PARTS,
    geometry=replace(PARTS.geometry, sections=10),
    parts=(
        replace(PARTS.parts[0], segments=tuple(range(1, 6)), enable=0),
        replace(PARTS.parts[1], segments=tuple(range(6, 11)), enable=4),
    ),
    commands=replace(
        PARTS.commands, writers=replace(PARTS.commands.writers, part_mask=parts.combined, swap_parts=parts.swap)
    ),
    status=replace(PARTS.status, connect=(*PARTS.status.connect, ConnectRead(Read.PARTS))),
    pacing=Pacing(reply=0.02, read=0.02),
)
COMBINED_LAMP = pytest.mark.parametrize(
    "lamp", [Speaks(COMBINED_PARTS, "ihoment_HPART_EEFF", b"1.00.00", b"1.00.00", "segments", 3)], indirect=True
)
COUNTED = replace(
    PARTS,
    parts=(),
    pacing=FAST.pacing,
    geometry=Geometry(SectionLayout(per_section=2, max_sections=10), lights=20),
    controls=frozenset({Control.LIGHT_COUNT}),
    status=replace(
        PARTS.status, connect=(*VERSION_READS, ConnectRead(Read.PHYSICAL_IC_COUNT), *STATE_READS, *SEGMENT_READS)
    ),
)
COUNTED_LAMP = pytest.mark.parametrize(
    "lamp", [Speaks(COUNTED, "synthetic", b"1.00.00", b"1.00.00", "segments", 3, lights=20)], indirect=True
)
FIXED_COUNTED = replace(
    COUNTED,
    geometry=Geometry(14, lights=30, fit_layered=True),
    controls=frozenset(),
    music=Music(recipe=Recipe.RGBIC),
    layered_recipe=Recipe.RGBIC,
    rules=(
        Rule(
            "factory geometry",
            cases=(Case((When("1.00.00"),), {"geometry.lights": 50}),),
            otherwise={"geometry.lights": 30},
        ),
    ),
)
FIXED_COUNTED_LAMP = pytest.mark.parametrize(
    "lamp", [Speaks(FIXED_COUNTED, "synthetic", b"1.00.00", b"1.00.00", "segments", 3, lights=37)], indirect=True
)
A1_MODEL = replace(HVIDEO, pacing=FAST.pacing)
A1_LAMP = pytest.mark.parametrize(
    "lamp",
    [
        Speaks(
            A1_MODEL,
            "synthetic",
            b"1.06.01",
            b"1.00.05",
            "colour_segments",
            4,
            advertised={0x8803: b"\xec\x00\x01\x01"},
            early=True,
            wifi=(b"1.00.30", b"1.03.00"),
        )
    ],
    indirect=True,
)
A1_EFFECT = PaletteDiy(((1, 0),), 50, ((255, 0, 0),) * 7, combined=False, code=17)
LOW_BLUE = replace(MODEL, controls=frozenset({Control.LOW_BLUE_LIGHT}), pacing=FAST.pacing)
LOW_BLUE_LAMP = pytest.mark.parametrize(
    "lamp", [Speaks(LOW_BLUE, "synthetic", b"2.04.07", b"1.00.01", "segments", 3)], indirect=True
)


@LOW_BLUE_LAMP
async def test_low_blue_toggle_preserves_zero_from_reply(hass, lamp) -> None:
    lamp.low_blue_light = (False, 0)
    device = Device(hass, ADDRESS, LOW_BLUE)
    await device.refresh()
    assert device.state.value("low_blue_light_enabled") is False
    assert device.state.value("low_blue_light_level") == 0
    lamp.written.clear()

    assert await device.submit(SetLowBlueLight(True))
    assert lamp.low_blue_light == (True, 0)
    assert [packet[:7] for packet in lamp.written] == [bytes((0x33, 0xBA, 1, 1, 100, 100, 0))]
    assert device.state.field("low_blue_light_enabled").confirmed
    assert device.state.field("low_blue_light_enabled").observed is False
    await device.release()


@LOW_BLUE_LAMP
@pytest.mark.parametrize("level", [1, 100])
async def test_low_blue_slider_writes_enabled_and_level_without_readback(hass, lamp, level) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    await device.refresh()
    lamp.written.clear()

    assert await device.submit(SetLowBlueLight(True, level))
    assert lamp.low_blue_light == (True, level)
    assert [packet[:7] for packet in lamp.written] == [bytes((0x33, 0xBA, 1, 1, 100, 100, level))]
    assert device.state.value("low_blue_light_level") == level
    assert device.state.field("low_blue_light_level").observed == 100
    assert device.state.field("low_blue_light_level").confirmed
    await device.release()


@LOW_BLUE_LAMP
@pytest.mark.parametrize("level", [0, 101, True, 1.5, "1"])
async def test_low_blue_slider_rejects_invalid_values_without_writing(hass, lamp, level) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    with pytest.raises(ValueError, match="invalid low-blue-light setting"):
        await device.submit(SetLowBlueLight(True, level))
    assert not lamp.written
    await device.release()


@LOW_BLUE_LAMP
async def test_low_blue_refusal_withdraws_both_requested_values(hass, lamp) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    await device.refresh()
    lamp.refuse_low_blue_light = True

    with pytest.raises(RejectedError):
        await device.submit(SetLowBlueLight(True, 1))
    assert device.state.value("low_blue_light_enabled") is False
    assert device.state.value("low_blue_light_level") == 100
    assert lamp.low_blue_light == (False, 100)
    await device.release()


@LOW_BLUE_LAMP
async def test_low_blue_unknown_level_uses_fallback_without_observing_it(hass, lamp) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    lamp.drop[Domain.low_blue_light] = 100

    assert await device.submit(SetLowBlueLight(False))
    assert lamp.low_blue_light == (False, 100)
    assert device.state.field("low_blue_light_level").observed is None
    assert device.state.value("low_blue_light_level") is None
    await device.release()


@LOW_BLUE_LAMP
async def test_low_blue_queued_slider_does_not_change_in_flight_toggle(hass, lamp) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    lamp.write_started, lamp.write_gate = asyncio.Event(), asyncio.Event()
    toggle = asyncio.create_task(device.submit(SetLowBlueLight(True)))
    await asyncio.wait_for(lamp.write_started.wait(), 1)
    slider = asyncio.create_task(device.submit(SetLowBlueLight(True, 1)))
    await asyncio.sleep(0)
    lamp.write_gate.set()

    assert all(await asyncio.gather(toggle, slider))
    assert [packet[6] for packet in lamp.written if packet[:3] == b"\x33\xba\x01"] == [100, 1]
    await device.release()


@LOW_BLUE_LAMP
async def test_low_blue_matching_reply_cannot_replace_missing_ack(hass, lamp) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    await device.refresh()
    lamp.low_blue_light_ack = "unsolicited"

    assert not await device.submit(SetLowBlueLight(True, 1))
    assert device.state.field("low_blue_light_enabled").observed is True
    assert device.state.field("low_blue_light_level").observed == 1
    assert not device.state.field("low_blue_light_enabled").confirmed
    assert not device.state.field("low_blue_light_level").confirmed
    await device.release()


@LOW_BLUE_LAMP
async def test_low_blue_toggle_uses_last_acknowledged_level_after_unanswered_write(hass, lamp) -> None:
    device = Device(hass, ADDRESS, LOW_BLUE)
    await device.refresh()
    assert await device.submit(SetLowBlueLight(True, 20))
    lamp.low_blue_light_ack = "unanswered"
    assert not await device.submit(SetLowBlueLight(True, 30))
    lamp.low_blue_light_ack = "accepted"

    assert await device.submit(SetLowBlueLight(False))
    assert lamp.low_blue_light == (False, 20)
    await device.release()


@pytest.mark.parametrize(
    "lamp", [Speaks(PAIRED_MUSIC, "synthetic", b"1.00.00", b"1.00.00", "segments", 2)], indirect=True
)
async def test_independent_music_target_requests_survive_queueing(hass, lamp) -> None:
    device = Device(hass, ADDRESS, PAIRED_MUSIC)
    left = compile_content(
        PAIRED_MUSIC,
        {"kind": "music", "mode": "rhythm", "sensitivity": 30, "colour": [1, 2, 3], "colour_target": "left"},
    ).intent
    assert isinstance(left, MusicIntent)
    left = replace(left, power_on=False)
    right = MusicIntent("rhythm", colour=(4, 5, 6), colour_target="right", power_on=False)
    lamp.write_started, lamp.write_gate = asyncio.Event(), asyncio.Event()
    blocker = asyncio.create_task(device.submit(MusicIntent("rhythm", power_on=False)))
    await asyncio.wait_for(lamp.write_started.wait(), 1)

    async def submit(intent: MusicIntent, started: asyncio.Event) -> bool:
        started.set()
        return await device.submit(intent)

    first_started, second_started = asyncio.Event(), asyncio.Event()
    first = asyncio.create_task(submit(left, first_started))
    second = asyncio.create_task(submit(right, second_started))
    await asyncio.wait_for(asyncio.gather(first_started.wait(), second_started.wait()), 1)
    lamp.write_gate.set()
    assert all(await asyncio.gather(blocker, first, second))
    assert [packet[7] for packet in lamp.written if packet[:3] == b"\x33\x05\x13"][1:] == [1, 16]
    await device.release()


@COMBINED_LAMP
@pytest.mark.parametrize(
    ("before", "key", "on", "after"),
    [(0x00, "panel", True, 0x01), (0x01, "ring", True, 0x11), (0x10, "ring", False, 0x00), (0x11, "ring", False, 0x01)],
)
async def test_combined_parts_preserve_the_other_part(hass, lamp, before, key, on, after) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    lamp.parts = [bool(before & 1), bool(before & 0x10)]
    lamp.written.clear()
    assert await device.submit(PartPower(key, on))
    assert [packet[2] for packet in lamp.written if packet[:2] == b"\x33\x33"] == [after]
    await device.release()


@COMBINED_LAMP
async def test_combined_parts_read_fresh_and_serialise_competing_writes(hass, lamp) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    lamp.parts = [True, True]
    lamp.written.clear()
    lamp.delay[Domain.parts] = 0.005

    assert all(await asyncio.gather(device.submit(PartPower("panel", False)), device.submit(PartPower("ring", False))))
    assert lamp.parts == [False, False]
    messages = [packet[:3] for packet in lamp.written if packet[1] == Domain.parts]
    assert messages == [
        b"\xaa\x33\x00",
        b"\x33\x33\x10",
        b"\xaa\x33\x00",
        b"\xaa\x33\x00",
        b"\x33\x33\x00",
        b"\xaa\x33\x00",
    ]
    await device.release()


@COMBINED_LAMP
@pytest.mark.parametrize("unknown", [None, 0x80, 0x91])
async def test_combined_parts_refuse_unknown_or_missing_fresh_mask(hass, lamp, unknown) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    if unknown is None:
        lamp.drop[Domain.parts] = 1
    else:
        lamp.part_mask_override = unknown
    lamp.written.clear()

    with pytest.raises(TimeoutError):
        await device.submit(PartPower("panel", False))
    assert not any(packet[:2] == b"\x33\x33" for packet in lamp.written)
    assert device.state.field(("part", 0)).requested is None
    with pytest.raises(ValueError, match="fresh complete mask"):
        frames(COMBINED_PARTS, PartPower("panel", False))
    await device.release()


@COMBINED_LAMP
async def test_combined_parts_confirm_both_values(hass, lamp, monkeypatch) -> None:
    lamp.parts[0] = False
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    apply = lamp._apply

    def alter_sibling(command, data):
        apply(command, data)
        if command.opcode.name == "combined_enable":
            lamp.parts[1] = False

    monkeypatch.setattr(lamp, "_apply", alter_sibling)
    assert not await device.submit(PartPower("panel", False))
    assert not device.state.field(("part", 0)).confirmed
    lamp.parts[1] = True
    await device.commands.read([Query(Read.PARTS)])
    assert device.state.field(("part", 0)).confirmed
    await device.release()


@COMBINED_LAMP
async def test_timed_out_part_read_retires_the_link_before_another_write(hass, lamp) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    old_client = lamp.clients[-1]
    lamp.drop[Domain.parts] = 1
    with pytest.raises(TimeoutError):
        await device.submit(PartPower("panel", False))
    assert not device.link.connected
    lamp.parts = [True, False]
    assert await device.submit(PartPower("panel", False))
    old_client.notify(frame(QUERY_PREFIX, Domain.parts, 0x11))
    assert device.state.value(("part", 0)) is False
    assert device.state.value(("part", 4)) is False
    assert lamp.parts == [False, False]
    await device.release()


@COMBINED_LAMP
async def test_relative_swap_is_not_retried_and_refreshes_after_missing_ack(hass, lamp) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    lamp.segments[0] = (100, (255, 0, 0))
    await device.refresh()
    assert (baseline := device.state.baseline) is not None and baseline["colour", 1] == (255, 0, 0)
    lamp.written.clear()
    lamp.swap_ack = False

    with pytest.raises(TimeoutError, match="may have happened"):
        await device.submit(SwapParts())
    assert sum(packet[:2] == b"\x33\x34" for packet in lamp.written) == 1
    assert (baseline := device.state.baseline) is not None and baseline["colour", 10] == (255, 0, 0)
    await device.release()


@COMBINED_LAMP
async def test_two_relative_swap_requests_are_not_coalesced(hass, lamp) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    lamp.written.clear()
    assert all(await asyncio.gather(device.submit(SwapParts()), device.submit(SwapParts())))
    assert sum(packet[:2] == b"\x33\x34" for packet in lamp.written) == 2
    await device.release()


@COMBINED_LAMP
async def test_relative_swap_with_incomplete_readback_cannot_restore_stale_colours(hass, lamp) -> None:
    device = Device(hass, ADDRESS, COMBINED_PARTS)
    await device.refresh()
    await device.submit(SegmentColour((((1,), (255, 0, 0)),)))
    assert device.state.baseline is not None
    lamp.drop[Domain.segments] = 1
    assert await device.submit(SwapParts())
    assert device.snapshot(static=True) is None
    assert device.state.value(("colour", 1)) is None
    await device.release()


@pytest.fixture
async def device(hass, lamp):
    device = Device(hass, ADDRESS, FAST)
    yield device
    await device.release()


def queries(lamp: Lamp, domain: int) -> int:
    return sum(data[:2] == bytes([QUERY_PREFIX, domain]) for data in lamp.written)


async def test_identity_and_baseline_survive_a_lost_link(hass, device, lamp) -> None:
    await device.refresh()
    await device.submit(SegmentColourTemp((1,), 3000))
    baseline = device.state.baseline
    assert baseline is not None and baseline["colour", 1] == 3000  # the delivered write keeps its Kelvin intent

    lamp.clients[-1].lost(lamp.clients[-1])  # the lamp ends the link
    await hass.async_block_till_done()
    assert not lamp.clients[-1].connected
    assert device.identity.missing == []
    assert device.state.baseline == baseline


async def test_a_request_no_longer_current_is_never_confirmed(device) -> None:
    old = device.state.request({"power": True})
    newer = device.state.request({"power": False})
    device.state.confirm(old)
    device.state.confirm(newer)

    assert device.state.confirmed(old) is False


async def test_a_new_connection_reads_in_the_reference_order(device, lamp) -> None:
    await device.refresh()

    asked = list(dict.fromkeys(data[1] for data in lamp.written if data[0] == QUERY_PREFIX))
    order = [Domain.firmware, Domain.hardware, Domain.power, Domain.brightness, Domain.colour_mode, Domain.segments]
    assert asked == order


ONE_PAGE = 3  # segments: the standard lamp's page holds three


async def test_the_baseline_takes_its_geometry_from_the_lamps_identity(hass, lamp) -> None:
    """A rule may give some lamps of a model fewer segments: the baseline waits only for this lamp's."""
    model = replace(
        FAST,
        rules=(
            *FAST.rules,
            Rule(
                "test: one page of segments below firmware 9.00.00",
                cases=(Case((When("9.00.00"),), {"geometry.sections": FAST.segments}),),
                otherwise={"geometry.sections": ONE_PAGE},
            ),
        ),
    )
    device = Device(hass, ADDRESS, model)

    await device.refresh()

    baseline = device.state.baseline
    assert baseline is not None and ("colour", ONE_PAGE + 1) not in baseline
    await device.release()


@pytest.mark.parametrize(
    ("intent", "key", "requested", "also"),
    [
        (Power(True), "power", True, 0),
        (Brightness(40), "brightness", 40, 0),
        (SegmentColourTemp((1, 2), 3001), ("colour", 2), 3000, 1),  # normalised Kelvin; a lit section may switch on
    ],
    ids=["power", "brightness", "segment-kelvin"],
)
@pytest.mark.parametrize("applied", [True, False], ids=["confirm", "mismatch"])
async def test_confirmation_needs_matching_readback(device, lamp, intent, key, requested, also, applied) -> None:
    await device.refresh()
    lamp.ignore_writes = not applied
    before = len(lamp.written)

    await device.submit(intent)

    item = device.state.field(key)
    assert (item.requested, item.confirmed) == (requested, applied)
    # One evidence read, plus one re-read after a mismatch, then what the write may also have changed.
    assert sum(data[0] == QUERY_PREFIX for data in lamp.written[before:]) == (1 if applied else 2) + also
    if not applied:
        assert item.observed not in (None, requested)
        await device.refresh()
        item = device.state.field(key)
        assert (item.requested, item.confirmed) == (None, True)  # a routine read the device contradicts wins


@pytest.mark.parametrize(
    "lamp",
    [Speaks(PARTS, "ihoment_HPART_EEFF", b"1.00.00", b"1.00.00", "segments", 3)],
    indirect=True,
)
@pytest.mark.parametrize(
    ("initial", "applied", "dropped", "confirmed"),
    [(0, True, 0, True), (0, False, 0, False), (1, True, MISSES_BEFORE_DROP + 1, False)],
    ids=["fresh-match", "ack-with-mismatch", "ack-with-cached-match"],
)
async def test_current_limit_confirmation_needs_fresh_readback(
    hass, lamp, initial, applied, dropped, confirmed
) -> None:
    model = replace(PARTS, controls=frozenset({Control.CURRENT_LIMIT}), pacing=Pacing(reply=0.02, read=0.02))
    device = Device(hass, ADDRESS, model)
    lamp.current_limit = initial
    try:
        await device.refresh()
        assert device.state.field("current_limit").observed == initial
        lamp.ignore_writes = not applied
        lamp.drop[Domain.current_limit] = dropped
        before = len(lamp.written)

        assert await device.submit(SetRegister(Register.CURRENT_LIMIT, 1)) is confirmed

        item = device.state.field("current_limit")
        assert (item.requested, item.confirmed) == (1, confirmed)
        assert frame(0xAA, 0x0E) in lamp.written[before:]
    finally:
        await device.release()


@pytest.mark.parametrize(
    "lamp",
    [Speaks(BORDER_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("response", ["match", "mismatch", "cached", "wrong-selector", "invalid"])
async def test_black_border_needs_fresh_matching_selector_readback(hass, lamp, response) -> None:
    device = Device(hass, ADDRESS, BORDER_VIDEO)
    lamp.black_border = bytes([int(response == "cached")])
    try:
        await device.refresh()
        lamp.ignore_writes = response == "mismatch"
        if response == "cached":
            lamp.drop[Domain.display_setting] = MISSES_BEFORE_DROP + 1
        reply = lamp._reply

        def read(domain: int, group: int) -> bytes | None:
            if domain == Domain.display_setting and response == "wrong-selector":
                return reply(domain, 0x0A)
            if domain == Domain.display_setting and response == "invalid":
                return frame(QUERY_PREFIX, domain, group, 1, 2)
            return reply(domain, group)

        before = len(lamp.written)
        with patch.object(lamp, "_reply", read):
            assert await device.submit(BlackBorder(True)) is (response == "match")
        item = device.state.field("black_border")
        assert (item.requested, item.confirmed) == (True, response == "match")
        assert frame(COMMAND_PREFIX, Domain.display_setting, 0x0B, 1, 1) in lamp.written[before:]
        assert frame(QUERY_PREFIX, Domain.display_setting, 0x0B) in lamp.written[before:]
    finally:
        await device.release()


@pytest.mark.parametrize(
    "lamp",
    [Speaks(BORDER_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
async def test_black_border_unknown_state_and_firmware_admission_do_not_write(hass, lamp) -> None:
    assert BORDER_VIDEO.video is not None
    model = replace(
        BORDER_VIDEO,
        rules=(
            Rule(
                "border needs known Wi-Fi firmware",
                cases=(Case((When(wifi_firmware_at_least="1.00.11"),), {"video.registers.black_border": True}),),
                otherwise={"video.registers.black_border": False},
            ),
        ),
    )
    device = Device(hass, ADDRESS, model)
    try:
        assert device.state.reported("black_border") is None
        before = len(lamp.written)
        with pytest.raises(ValueError, match="black_border"):
            await device.submit(BlackBorder(True))
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written[before:])
        assert frame(QUERY_PREFIX, Domain.display_setting, 0x0B) not in lamp.written[before:]
        assert VideoSetting.BLACK_BORDER not in device.identity.current.video_settings
    finally:
        await device.release()


@pytest.mark.parametrize("length", [0, 1, 255])
@pytest.mark.parametrize("value", [0, 1, 2, 255])
def test_black_border_reply_uses_fixed_offset_and_rejects_unknown_boolean(length, value) -> None:
    event = decode(BORDER_VIDEO, frame(QUERY_PREFIX, Domain.display_setting, 0x0B, length, value))
    if value in (0, 1):
        assert isinstance(event, Reply)
        assert event.key == ("display_setting", 0x0B)
        assert event.fields == {"black_border": bool(value)}
    else:
        assert event is None


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("response", ["match", "mismatch", "cached", "wrong-selector", "invalid"])
async def test_direct_white_balance_needs_fresh_position_readback(hass, lamp, response) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.white_balance_position = bytes([50])
    try:
        await device.refresh()
        lamp.ignore_writes = response == "mismatch"
        if response == "cached":
            lamp.drop[Domain.display_setting] = MISSES_BEFORE_DROP + 1
        reply = lamp._reply

        def read(domain: int, group: int) -> bytes | None:
            if domain == Domain.display_setting and response == "wrong-selector":
                return reply(domain, 0)
            if domain == Domain.display_setting and response == "invalid":
                return frame(QUERY_PREFIX, domain, group, 1, 101)
            return reply(domain, group)

        position = 50 if response == "cached" else 100
        with patch.object(lamp, "_reply", read):
            assert await device.submit(WhiteBalance(position)) is (response == "match")
        item = device.state.field("white_balance")
        assert (item.requested, item.confirmed) == (position, response == "match")
        assert frame(QUERY_PREFIX, Domain.display_setting, 6) in lamp.written
    finally:
        await device.release()


def test_direct_white_balance_restore_never_inherits_a_saved_position() -> None:
    def reported(_key):
        return None

    def saved(_intent):
        return VideoIntent("movie", settings=(WhiteBalance(50),))

    intent = VideoIntent("movie")
    assert complete(intent, reported, saved, model=DIRECT_VIDEO).settings == ()
    restore = steps(DIRECT_VIDEO, PutBack(Snapshot(None, intent, {})), reported, saved)
    assert not any(isinstance(step, WhiteBalance) for step in restore)
    assert not any(
        packet[:3] == bytes([COMMAND_PREFIX, Domain.display_setting, 6])
        for step in restore
        for packet in frames(DIRECT_VIDEO, step)
    )
    assert complete(intent, reported, saved, model=HVIDEO).settings == (WhiteBalance(50),)


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("response", ["match", "mismatch", "timeout", "unsolicited"])
async def test_direct_white_balance_queued_reply_cannot_confirm_a_later_write(hass, lamp, response) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.white_balance_position = bytes([50])
    try:
        await device.refresh()
        lamp.ignore_writes = response != "match"
        if response == "timeout":
            lamp.drop[Domain.display_setting] = MISSES_BEFORE_DROP + 1
        send_step = device.commands._send_step

        async def sent(model, intent, packets, *, ack_each):
            events = await send_step(model, intent, packets, ack_each=ack_each)
            if response == "unsolicited":
                device._frame(frame(QUERY_PREFIX, Domain.display_setting, 6, 1, 100))
                assert not device.state.field("white_balance").confirmed
            return events

        async with device.commands._lock:
            pending = asyncio.create_task(device.submit(WhiteBalance(100)))
            await asyncio.sleep(0)
            device._frame(frame(QUERY_PREFIX, Domain.display_setting, 6, 1, 100))
            item = device.state.field("white_balance")
            assert item.requested == 100
            assert not item.confirmed
        with patch.object(device.commands, "_send_step", sent):
            assert await pending is (response == "match")
        assert item.confirmed is (response == "match")
        if response in ("mismatch", "unsolicited"):
            assert item.observed == 50
    finally:
        await device.release()


@pytest.mark.parametrize("observed", [None, 50])
@pytest.mark.parametrize("reply", [False, True])
def test_direct_white_balance_snapshot_refuses_an_unconfirmed_position(hass, observed, reply) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    device.state.observe({"mode": ("video", 0), "white_balance": observed})
    device.state.remembered["white_balance"] = 100
    generations = device.state.request({"white_balance": 100})
    if reply:
        device.state.observe({"white_balance": observed})
    device.state.settle()
    assert device.state.reported("white_balance") == 100
    snapshot = device.snapshot()
    assert snapshot is not None
    assert "white_balance" not in snapshot.settings
    with pytest.raises(SessionError, match="white-balance position"):
        _require_restorable_video_settings(DIRECT_VIDEO, VideoIntent("movie", settings=(WhiteBalance(75),)), snapshot)
    device.state.confirm(generations)
    device.state.finish(generations)
    device.state.observe({"white_balance": observed})
    snapshot = device.snapshot()
    assert snapshot is not None
    if observed is None:
        assert "white_balance" not in snapshot.settings
    else:
        assert snapshot.settings["white_balance"] == observed


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("prewrite_reply", [False, True])
async def test_direct_white_balance_live_refuses_snapshot_while_a_write_awaits_confirmation(
    hass, lamp, prewrite_reply
) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.mode = bytes([0, 0, 0, 30, 0, 40, 70])
    lamp.white_balance_position = bytes([50])
    waiting, resume = asyncio.Event(), asyncio.Event()
    confirm = device.commands._confirm

    async def delayed(model, evidence, generations, values):
        if evidence is Read.WHITE_BALANCE:
            waiting.set()
            await resume.wait()
        return await confirm(model, evidence, generations, values)

    try:
        await device.refresh()
        with patch.object(device.commands, "_confirm", delayed):
            pending = asyncio.create_task(device.submit(WhiteBalance(100)))
            await waiting.wait()
            try:
                assert lamp.white_balance_position == bytes([100])
                if prewrite_reply:
                    device._frame(frame(QUERY_PREFIX, Domain.display_setting, 6, 1, 50))
                snapshot = device.snapshot()
                assert snapshot is not None
                assert "white_balance" not in snapshot.settings
                with pytest.raises(SessionError, match="white-balance position"):
                    _require_restorable_video_settings(
                        DIRECT_VIDEO, VideoIntent("movie", settings=(WhiteBalance(75),)), snapshot
                    )
            finally:
                resume.set()
                assert await pending
        assert lamp.white_balance_position == bytes([100])
        snapshot = device.snapshot()
        assert snapshot is not None and snapshot.settings["white_balance"] == 100
    finally:
        await device.release()


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("matches", [False, True])
async def test_direct_white_balance_refresh_cannot_settle_a_queued_or_running_write(hass, lamp, matches) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.mode = bytes([0, 0, 0, 30, 0, 40, 70])
    lamp.white_balance_position = bytes([50])
    refreshing, resume_refresh = asyncio.Event(), asyncio.Event()
    confirming, resume_confirm = asyncio.Event(), asyncio.Event()
    confirm = device.commands._confirm

    async def recovery():
        refreshing.set()
        await resume_refresh.wait()
        device.state.observe({"white_balance": 50})

    async def delayed(model, evidence, generations, values):
        if evidence is Read.WHITE_BALANCE:
            confirming.set()
            await resume_confirm.wait()
        return await confirm(model, evidence, generations, values)

    try:
        await device.refresh()
        lamp.ignore_writes = not matches
        device.commands._reread = True
        with (
            patch.object(device.commands, "_recover_state", recovery),
            patch.object(device.commands, "_confirm", delayed),
        ):
            refresh = asyncio.create_task(device.refresh())
            await refreshing.wait()
            pending = asyncio.create_task(device.submit(WhiteBalance(100)))
            await asyncio.sleep(0)
            item = device.state.field("white_balance")
            assert item.pending and item.requested == 100
            resume_refresh.set()
            await refresh
            await confirming.wait()
            try:
                device.state.settle()
                assert item.pending and not item.confirmed and item.requested == 100
                snapshot = device.snapshot()
                with pytest.raises(SessionError, match="white-balance position"):
                    _require_restorable_video_settings(
                        DIRECT_VIDEO, VideoIntent("movie", settings=(WhiteBalance(75),)), snapshot
                    )
            finally:
                resume_confirm.set()
                assert await pending is matches
        item = device.state.field("white_balance")
        assert not item.pending
        assert item.confirmed is matches
        if not matches:
            await device.refresh()
            item = device.state.field("white_balance")
            assert item.confirmed and item.requested is None
        snapshot = device.snapshot()
        assert snapshot is not None and snapshot.settings["white_balance"] == (100 if matches else 50)
    finally:
        await device.release()


async def test_direct_white_balance_superseded_confirmation_cannot_release_a_newer_guard(hass) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    older = device.state.request({"white_balance": 100})
    newer = device.state.request({"white_balance": 75})

    async def read(_queries):
        device.state.observe({"white_balance": 100})
        return {"white_balance": 100}

    with patch.object(device.commands, "read", read):
        assert not await device.commands._confirm(DIRECT_VIDEO, Read.WHITE_BALANCE, older, {"white_balance": 100})
    device.state.finish(older)
    device.state.withdraw(older)
    device.state.settle()
    item = device.state.field("white_balance")
    assert item.pending and not item.confirmed and item.requested == 75
    device.state.observe({"white_balance": 75})
    assert not device.state.confirmed(newer)
    device.state.confirm(newer)
    device.state.finish(newer)
    assert device.state.confirmed(newer)


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
async def test_direct_white_balance_cancel_before_lock_withdraws_only_its_generation(hass, lamp) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.white_balance_position = bytes([50])
    try:
        await device.refresh()
        mark = len(lamp.written)
        async with device.commands._lock:
            older = asyncio.create_task(device.submit(WhiteBalance(100)))
            await asyncio.sleep(0)
            newer = asyncio.create_task(device.submit(WhiteBalance(75)))
            await asyncio.sleep(0)
            older.cancel()
            with pytest.raises(asyncio.CancelledError):
                await older
            item = device.state.field("white_balance")
            assert item.pending and item.requested == 75 and not item.confirmed
            newer.cancel()
            with pytest.raises(asyncio.CancelledError):
                await newer
            item = device.state.field("white_balance")
            assert not item.pending and item.requested is None
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written[mark:])
    finally:
        await device.release()


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("outcome", ["match", "mismatch", "failure"])
async def test_direct_white_balance_cancel_newer_request_preserves_an_older_inflight_barrier(
    hass, lamp, outcome
) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.mode = bytes([0, 0, 0, 30, 0, 40, 70])
    lamp.white_balance_position = bytes([50])
    confirming, resume = asyncio.Event(), asyncio.Event()
    confirm = device.commands._confirm

    async def delayed(model, evidence, generations, values):
        confirming.set()
        await resume.wait()
        if outcome == "failure":
            raise RuntimeError("confirmation failed")
        return await confirm(model, evidence, generations, values)

    try:
        await device.refresh()
        lamp.ignore_writes = outcome == "mismatch"
        with patch.object(device.commands, "_confirm", delayed):
            older = asyncio.create_task(device.submit(WhiteBalance(100)))
            await confirming.wait()
            older_generation = device.state.field("white_balance").generation
            try:
                newer = asyncio.create_task(device.submit(WhiteBalance(75)))
                await asyncio.sleep(0)
                device._frame(frame(QUERY_PREFIX, Domain.display_setting, 6, 1, 50))
                newer.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await newer
                item = device.state.field("white_balance")
                assert item.pending == {older_generation} and item.requested is None
                device.state.settle()
                with pytest.raises(SessionError, match="white-balance position"):
                    _require_restorable_video_settings(
                        DIRECT_VIDEO, VideoIntent("movie", settings=(WhiteBalance(25),)), device.snapshot()
                    )
            finally:
                resume.set()
                if outcome == "failure":
                    with pytest.raises(RuntimeError, match="confirmation failed"):
                        await older
                else:
                    assert not await older
        item = device.state.field("white_balance")
        assert not item.pending and item.stale
        device.state.settle()
        snapshot = device.snapshot()
        assert snapshot is not None and "white_balance" not in snapshot.settings
        device.commands._reread = True
        await device.refresh()
        snapshot = device.snapshot()
        assert snapshot is not None and snapshot.settings["white_balance"] == (50 if outcome == "mismatch" else 100)
    finally:
        await device.release()


@pytest.mark.parametrize(
    "lamp",
    [Speaks(DIRECT_VIDEO, "synthetic", b"1.10.04", b"3.02.01", "segments", 4)],
    indirect=True,
)
@pytest.mark.parametrize("error", [RuntimeError, asyncio.CancelledError, UnansweredError])
@pytest.mark.parametrize("phase", ["write", "confirm"])
async def test_direct_white_balance_error_after_write_keeps_uncertainty_until_later_refresh(
    hass, lamp, error, phase
) -> None:
    device = Device(hass, ADDRESS, DIRECT_VIDEO)
    lamp.mode = bytes([0, 0, 0, 30, 0, 40, 70])
    lamp.white_balance_position = bytes([50])

    send_step = device.commands._send_step

    async def failed(*args, **kwargs):
        if phase == "write":
            await send_step(*args, **kwargs)
        device.state.observe({"white_balance": 50})
        raise error()

    try:
        await device.refresh()
        target = "_send_step" if phase == "write" else "_confirm"
        with patch.object(device.commands, target, failed), pytest.raises(error):
            await device.submit(WhiteBalance(100))
        assert lamp.white_balance_position == bytes([100])
        item = device.state.field("white_balance")
        assert not item.pending and not item.confirmed and item.requested == 100
        device.state.settle()
        assert not device.state.confirmed({"white_balance": item.generation})
        snapshot = device.snapshot()
        assert snapshot is not None and "white_balance" not in snapshot.settings
        device.commands._reread = True
        await device.refresh()
        item = device.state.field("white_balance")
        assert item.confirmed and item.requested is None
        snapshot = device.snapshot()
        assert snapshot is not None and snapshot.settings["white_balance"] == 100
    finally:
        await device.release()


@pytest.mark.parametrize("length", [0, 1, 255])
@pytest.mark.parametrize("position", [0, 1, 50, 100, 101, 255])
def test_direct_white_balance_reply_is_fixed_offset_and_isolated_from_gains(length, position) -> None:
    packet = frame(QUERY_PREFIX, Domain.display_setting, 6, length, position)
    event = decode(DIRECT_VIDEO, packet)
    assert isinstance(event, Reply)
    assert event.key == ("display_setting", 6)
    if 1 <= position <= 100:
        assert event.fields == {"white_balance": position}
    else:
        assert event.fields == {"white_balance": None}
    gains_event = decode(HVIDEO, packet)
    assert not isinstance(gains_event, Reply) or "white_balance" not in gains_event.fields
    gain_packet = frame(QUERY_PREFIX, Domain.display_setting, 0, 6, bytes([0, 0, 0, 1, 255, 255]))
    direct_event = decode(DIRECT_VIDEO, gain_packet)
    assert not isinstance(direct_event, Reply) or "white_balance" not in direct_event.fields


async def test_ack_and_colour_mode_echo_do_not_confirm_segment_kelvin(device, lamp) -> None:
    await device.refresh()
    lamp.ignore_writes = True  # acknowledges, and the colour-mode reply echoes the Kelvin

    await device.submit(SegmentColourTemp((1,), 3000))
    assert not device.state.field(("colour", 1)).confirmed
    await device.refresh()

    assert device.state.field("mode").observed == ("static", 3000)
    item = device.state.field(("colour", 1))
    assert item.requested is None  # never confirmed by the echo; the pages contradicted it, so the device wins


async def test_two_bar_kelvin_uses_fresh_mode_before_segment_confirmation(hass) -> None:
    model = replace(
        FAST,
        sku="HPAIR",
        geometry=Geometry(sections=4, lights=4),
        status=replace(FAST.status, segment_group_size=2, kelvin_bars=((1, 2), (3, 4))),
        rules=(),
    )
    device = Device(hass, ADDRESS, model)
    requested = device.state.request({("colour", 1): 4000})
    device._frame(frame(QUERY_PREFIX, Domain.colour_mode, 0x15, bytes.fromhex("0000000000")))
    device._frame(frame(QUERY_PREFIX, Domain.segments, 1, bytes.fromhex("64ffd5a164ffd5a1")))
    assert not device.state.confirmed(requested)

    device._frame(frame(QUERY_PREFIX, Domain.colour_mode, 0x15, bytes.fromhex("000fa00000")))
    assert not device.state.confirmed(requested)
    device._frame(frame(QUERY_PREFIX, Domain.segments, 1, bytes.fromhex("64ff000064ff0000")))
    assert device.state.confirmed(requested)
    assert device.state.field(("colour", 1)).observed == 4000

    next_request = device.state.request({("colour", 1): 4000})
    device._frame(frame(QUERY_PREFIX, Domain.segments, 1, bytes.fromhex("64ffd5a164ffd5a1")))
    assert not device.state.confirmed(next_request)
    await device.release()


async def test_bar_mask_guard_and_paired_kelvin_freshness_coexist(hass) -> None:
    model = replace(
        COMBINED_PARTS,
        status=replace(COMBINED_PARTS.status, kelvin_bars=((1, 2, 3, 4, 5), (6, 7, 8, 9, 10))),
    )
    device = Device(hass, ADDRESS, model)
    state = device.state
    part = ("part", 0)
    power = state.request({part: False}, guarded={part})
    colour = state.request({("colour", 1): 4000})
    state.require(power, {part: False, ("part", 4): True})

    state.observe({"mode": ("static", None), ("colour", 1): 4000, part: False, ("part", 4): False})
    assert not state.confirmed(power)
    assert not state.confirmed(colour)
    state.observe({part: False})
    assert not state.confirmed(power)
    state.observe({part: False, ("part", 4): True})
    assert state.confirmed(power)
    state.observe({("colour", 1): 4000})
    assert state.confirmed(colour)
    await device.release()


async def test_a_held_poll_reads_power_until_power_changes_outside(hass, lamp) -> None:
    device = Device(hass, ADDRESS, SLOW)
    device.link.hold = True
    await device.refresh()
    lamp.written.clear()

    await device.refresh()
    assert [data[1] for data in lamp.written] == [Domain.power]

    lamp.power = not lamp.power  # a remote, the lamp's button or a schedule
    lamp.written.clear()
    await device.refresh()
    read = {data[1] for data in lamp.written}
    assert {Domain.power, Domain.brightness, Domain.colour_mode, Domain.segments} <= read
    await device.release()


@COMBINED_LAMP
async def test_held_poll_refreshes_external_changes_for_combined_parts(hass, lamp) -> None:
    model = replace(COMBINED_PARTS, pacing=replace(COMBINED_PARTS.pacing, state_poll=0, segment_poll=0))
    device = Device(hass, ADDRESS, model)
    device.link.hold = True
    await device.refresh()
    lamp.power, lamp.brightness = True, 37
    lamp.written.clear()

    await device.refresh()

    assert {Domain.power, Domain.brightness, Domain.colour_mode, Domain.segments} <= {data[1] for data in lamp.written}
    assert device.state.reported("power") is True
    assert device.state.reported("brightness") == 37
    await device.release()


async def test_a_held_poll_reads_the_segment_pages_when_their_clock_comes_round(hass, lamp) -> None:
    clock = 0.2
    device = Device(hass, ADDRESS, replace(SLOW, pacing=replace(SLOW.pacing, segment_poll=clock)))
    device.link.hold = True
    await device.refresh()
    lamp.written.clear()

    await device.refresh()
    assert Domain.segments not in {data[1] for data in lamp.written}
    await asyncio.sleep(clock)  # the clock itself is what the poll waits for
    await device.refresh()
    assert Domain.segments in {data[1] for data in lamp.written}
    await device.release()


async def test_a3_trace_distinguishes_timeout_stale_notification_and_matched_ack(device, lamp, caplog) -> None:
    logger = "custom_components.ha_govee_led_ble.runtime.a3_trace"
    caplog.set_level(logging.DEBUG, logger=logger)
    await device.refresh()
    retired = lamp.clients[-1]
    first = device.link.generation
    upload = PaletteDiy(((0, 0),), 50, ((255, 0, 0),), combined=False, code=1)
    lamp.uploads = "unanswered"
    with pytest.raises(UnansweredError):
        await device.submit(upload)
    retired.callback(None, bytearray(frame(A3_PREFIX, 1, 0)))
    lamp.uploads = "accepted"
    assert await device.submit(upload)

    def events(generation):
        return [
            record.getMessage().split(maxsplit=3)[2:]
            for record in caplog.records
            if record.name == logger and f" connection={generation} " in record.getMessage()
        ]

    assert events(first)[-2:] == [["wait_ended", "{'reason': 'timeout'}"], ["stale_callback", "{'length': 20}"]]
    matched = events(device.link.generation)
    assert [event for event, _fields in matched][-5:] == [
        "waiter_armed",
        "write_start",
        "notify",
        "ack",
        "write_return",
    ]
    assert "'matched': True" in matched[-2][1]


@pytest.mark.parametrize(
    ("answer", "error"), [("refused", RejectedError), ("unanswered", TimeoutError)], ids=["refused", "unanswered"]
)
async def test_an_upload_the_lamp_does_not_accept_is_never_started(device, lamp, answer, error) -> None:
    await device.refresh()
    lamp.uploads = answer
    before = len(lamp.written)

    with pytest.raises(error):
        await device.submit(PaletteDiy(((0, 0),), 50, ((255, 0, 0),), combined=False, code=1))

    assert lamp.written[before][0] == A3_PREFIX
    assert not [data for data in lamp.written[before:] if data[0] == COMMAND_PREFIX]  # the selector never went out
    assert lamp.mode is None


async def test_a_refused_graffiti_upload_does_not_start_its_scene(device, lamp, monkeypatch) -> None:
    scene = CatalogueScene("Test", 23, SceneType.GRAFFITI, bytes.fromhex("01000000000000000100000000"))
    monkeypatch.setattr("custom_components.ha_govee_led_ble.models.vocab.scenes", lambda _catalogue: {"test": scene})
    await device.refresh()
    lamp.uploads = "refused"
    lamp.written.clear()
    with pytest.raises(RejectedError):
        await device.submit(Scene("test"))
    assert lamp.written[-1][:2] == b"\xa3\xff"
    assert all(data[0] != COMMAND_PREFIX for data in lamp.written)


@A1_LAMP
async def test_a1_paces_each_write_and_waits_for_trailer_ack_before_activation(hass, lamp, monkeypatch) -> None:
    device = Device(hass, ADDRESS, A1_MODEL)
    device.advertisement(lamp.speaks.advertised, lamp.speaks.name)
    await device.refresh()
    lamp.uploads = "unanswered"
    handle = lamp.handle
    trailer = asyncio.Event()
    sent: list[tuple[bytes, float]] = []

    def capture(client, data: bytes) -> None:
        sent.append((data, monotonic()))
        handle(client, data)
        if data[:3] == b"\xa1\x02\xff":
            trailer.set()

    monkeypatch.setattr(lamp, "handle", capture)
    started = monotonic()
    task = asyncio.create_task(device.submit(A1_EFFECT))
    try:
        await asyncio.wait_for(trailer.wait(), 2)
        assert all(data[0] == A1_PREFIX for data, _ in sent)
        acknowledged = monotonic()
        lamp.clients[-1].notify(frame(0xA1, 0x02, 0, 0xFE))
        assert await task
        writes = [(data, sent_at) for data, sent_at in sent if data[0] in (A1_PREFIX, COMMAND_PREFIX)]
        assert [data[:3] for data, _ in writes] == [
            b"\xa1\x02\x00",
            b"\xa1\x02\x01",
            b"\xa1\x02\x02",
            b"\xa1\x02\xff",
            b"\x33\x05\x0a",
        ]
        assert writes[-1][0][3:5] == b"\x11\x00"
        clock = [started, *(sent_at for _, sent_at in writes[:-1])]
        assert all(after - before >= 0.120 for before, after in pairwise(clock))
        assert writes[-1][1] - acknowledged >= 0.120
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await device.release()


@A1_LAMP
@pytest.mark.parametrize(
    ("ack", "error"),
    [
        pytest.param(frame(0xA1, 0x02, 1), RejectedError, id="refused"),
        pytest.param(frame(0xA1, 0x03, 0), TimeoutError, id="other-opcode"),
        pytest.param(b"\xa1\x02\x00", TimeoutError, id="short"),
        pytest.param(None, TimeoutError, id="premature-only"),
    ],
)
async def test_a1_invalid_or_premature_acks_do_not_activate_the_item(hass, lamp, monkeypatch, ack, error) -> None:
    device = Device(hass, ADDRESS, A1_MODEL)
    device.advertisement(lamp.speaks.advertised, lamp.speaks.name)
    await device.refresh()
    lamp.uploads = "unanswered"
    lamp.written.clear()
    handle = lamp.handle

    def answer(client, data: bytes) -> None:
        handle(client, data)
        if data[:3] == b"\xa1\x02\x00":
            client.notify(frame(0xA1, 0x02, 0))
        elif data[:3] == b"\xa1\x02\xff" and ack is not None:
            client.notify(ack)

    monkeypatch.setattr(lamp, "handle", answer)
    try:
        with pytest.raises(error):
            await device.submit(A1_EFFECT)
        assert lamp.written[-1][:3] == b"\xa1\x02\xff"
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written)
    finally:
        await device.release()


@A1_LAMP
async def test_a_late_a1_ack_cannot_answer_a_later_upload(hass, lamp, monkeypatch) -> None:
    device = Device(hass, ADDRESS, A1_MODEL)
    device.advertisement(lamp.speaks.advertised, lamp.speaks.name)
    lamp.uploads = "unanswered"
    try:
        with pytest.raises(TimeoutError):
            await device.submit(A1_EFFECT)
        old = lamp.clients[-1]
        assert not device.link.connected
        handle = lamp.handle

        def answer(client, data: bytes) -> None:
            handle(client, data)
            if data[:3] == b"\xa1\x02\xff":
                old.callback(None, bytearray(frame(0xA1, 0x02, 0)))

        monkeypatch.setattr(lamp, "handle", answer)
        with pytest.raises(TimeoutError):
            await device.submit(A1_EFFECT)
        assert lamp.clients[-1] is not old
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written)
    finally:
        await device.release()


async def test_latest_request_wins(device, lamp) -> None:
    await device.refresh()
    lamp.written.clear()

    confirmed = await asyncio.gather(*(device.submit(Brightness(level)) for level in (10, 20, 30, 40)))

    assert confirmed == [True, False, False, True]
    assert [data[2] for data in lamp.written if data[:2] == b"\x33\x04"] == [10, 40]
    item = device.state.field("brightness")
    assert (item.requested, item.observed, item.confirmed) == (40, 40, True)


@pytest.mark.parametrize(
    ("where", "error"),
    [
        ("notify", BleakError("notify failed")),
        ("write", BleakError("write failed")),
        ("write", BleakCharacteristicNotFoundError("00010203-0405-0607-0809-0a0b0c0d2b11")),
        ("write", asyncio.CancelledError()),
    ],
    ids=["notify", "write", "stale-gatt", "cancelled"],
)
async def test_every_failure_closes_the_client(device, lamp, where, error) -> None:
    await device.refresh()
    await device.release()
    lamp.fail[where] = error

    with pytest.raises(type(error)):
        await device.submit(Power(True))

    client = lamp.clients[-1]
    assert not client.connected
    assert not device.link.connected
    assert client.cache_cleared == isinstance(error, BleakCharacteristicNotFoundError)
    assert device.state.field("power").requested is None  # nothing was delivered


async def test_an_unanswered_query_is_asked_again(device, lamp) -> None:
    lamp.drop = {Domain.brightness: MISSES_BEFORE_DROP}  # answered at the last try before the link would end

    await device.refresh()

    assert device.state.field("brightness").observed is not None
    assert device.link.connected


async def test_a_lamp_that_stops_answering_loses_its_link(device, lamp) -> None:
    lamp.drop = {Domain.brightness: MISSES_BEFORE_DROP + 1}

    with pytest.raises(TimeoutError, match="brightness"):
        await device.refresh()

    assert not device.link.connected
    assert not lamp.clients[-1].connected


async def test_later_reply_confirms_a_request_whose_evidence_was_lost(device, lamp) -> None:
    await device.refresh()
    lamp.drop = {Domain.brightness: MISSES_BEFORE_DROP + 1}  # the lamp applies the write, then stops answering

    await device.submit(Brightness(40))
    assert not device.state.field("brightness").confirmed
    assert not device.link.connected

    await device.refresh()
    item = device.state.field("brightness")
    assert (item.requested, item.confirmed) == (40, True)


async def test_an_idle_link_is_released_and_the_next_command_reconnects(hass, lamp) -> None:
    device = Device(hass, ADDRESS, replace(FAST, pacing=replace(FAST.pacing, idle_release=0.05)))
    await device.refresh()

    await asyncio.sleep(0.2)
    assert [client.connected for client in lamp.clients] == [False]  # released

    await device.submit(Brightness(40))
    assert device.link.connected
    assert device.state.field("brightness").confirmed
    await device.release()


async def test_a_reconnect_reads_identity_before_the_command_and_state_after(hass, device, lamp) -> None:
    await device.refresh()
    await device.release()
    lamp.versions[Domain.firmware] = b"1.09.00"  # updated while disconnected
    before = len(lamp.written)

    await device.submit(Power(True))

    sent = [data[:2].hex() for data in lamp.written[before:]]
    assert sent.index("aa06") < sent.index("3301")  # the lamp's identity is read before the command is built
    assert device.identity.firmware == "1.09.00"
    assert "aaa5" not in sent  # the call returned before state recovery finished
    await hass.async_block_till_done()
    sent = [data[:2].hex() for data in lamp.written[before:]]
    assert sent.index("3301") < sent.index("aaa5")  # state is read after the command
    assert sent.count("aa06") == 1  # identity is read once per connection


async def test_only_a_new_connection_reads_identity(device, lamp) -> None:
    await device.refresh()
    assert queries(lamp, Domain.firmware) == 1
    device.link.hold = True

    await device.refresh()  # the link is still open
    assert queries(lamp, Domain.firmware) == 1

    await device.release()
    await device.refresh()
    assert queries(lamp, Domain.firmware) == 2


async def test_recovery_waits_for_the_rest_of_the_call(hass, device, lamp) -> None:
    await device.refresh()
    await device.release()
    before = len(lamp.written)

    await device.submit(Power(True))  # one service call: power, then brightness
    await device.submit(Brightness(40))
    await hass.async_block_till_done()

    sent = [data[:2].hex() for data in lamp.written[before:]]
    assert sent.index("3304") < sent.index("aaa5")  # recovery runs after the call, not between its commands


async def test_an_unreadable_version_counts_as_no_answer(device, lamp) -> None:
    device.link.hold = True
    lamp.versions[Domain.firmware] = b"1.xx.00"
    with pytest.raises(TimeoutError, match="firmware"):
        await device.refresh()
    assert not device.link.connected  # the link ends, as after too many unanswered queries

    lamp.versions[Domain.firmware] = b"1.05.00"
    await device.refresh()
    assert device.identity.missing == []


@COUNTED_LAMP
@pytest.mark.parametrize("invalid_count", [-1, 0, 21])
async def test_reconnect_needs_a_valid_installed_count_before_a_mask_write(hass, lamp, invalid_count) -> None:
    device = Device(hass, ADDRESS, COUNTED)
    try:
        await device.refresh()
        await device.release()
        lamp.written.clear()
        lamp.versions[Domain.physical_ic_count] = invalid_count.to_bytes(2, signed=True)

        with pytest.raises(TimeoutError, match="physical ic count"):
            await device.submit(Colour((1, 2, 3)))

        assert queries(lamp, Domain.physical_ic_count) == MISSES_BEFORE_DROP + 1
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written)
        assert not device.link.connected

        lamp.versions[Domain.physical_ic_count] = (12).to_bytes(2)
        lamp.segments = lamp.segments[:6]
        assert await device.submit(Colour((1, 2, 3)))
        with pytest.raises(ValueError, match="segment 10 out of range"):
            await device.submit(SegmentColour((((10,), (4, 5, 6)),)))
        assert [data[12:14] for data in lamp.written if data[:4] == b"\x33\x05\x15\x01"] == [b"\x3f\x00"]
    finally:
        await device.release()


@FIXED_COUNTED_LAMP
async def test_fixed_sections_observe_both_count_directions_against_factory_geometry(hass, lamp) -> None:
    device = Device(hass, ADDRESS, FIXED_COUNTED)
    device.link.hold = True
    try:
        assert device.identity.missing == ["firmware version", "hardware version", "installed light count"]
        await device.refresh()
        for count in (37, 45, 13, 50):
            lamp.versions[Domain.physical_ic_count] = count.to_bytes(2)
            assert await device.submit(Query(Read.PHYSICAL_IC_COUNT))
            current = device.identity.current
            assert (current.segments, current.lights) == (14, count)
            assert current.music == replace(rgbic_music(count), recipe=Recipe.RGBIC)
            assert current.layered_presets[3].layers[0].selection.param_2 == count // 5

        lamp.versions[Domain.firmware] = b"0.99.00"
        assert await device.submit(Query(Read.FIRMWARE))
        assert device.identity.firmware == "0.99.00"
        assert device.identity.factory_geometry().lights == 30
        lamp.versions[Domain.physical_ic_count] = (31).to_bytes(2)
        await device.submit(Query(Read.PHYSICAL_IC_COUNT))
        assert device.identity.physical_ic_count == 50
    finally:
        await device.release()


@FIXED_COUNTED_LAMP
@pytest.mark.parametrize("invalid_count", [-1, 0, 51])
async def test_fixed_sections_reject_invalid_count_before_identity_is_ready(hass, lamp, invalid_count) -> None:
    device = Device(hass, ADDRESS, FIXED_COUNTED)
    lamp.versions[Domain.physical_ic_count] = invalid_count.to_bytes(2, signed=True)
    try:
        with pytest.raises(TimeoutError, match="physical ic count"):
            await device.refresh()
        assert device.identity.physical_ic_count is None
        assert device.identity.missing == ["installed light count"]
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written)
    finally:
        await device.release()


@pytest.mark.parametrize(
    "lamp",
    [
        Speaks(
            replace(COUNTED, geometry=Geometry(SectionLayout(2, 10), lights=19)),
            "synthetic",
            b"1.00.00",
            b"1.00.00",
            "segments",
            3,
            lights=15,
        )
    ],
    indirect=True,
)
async def test_dynamic_sections_keep_factory_count_below_section_product(hass, lamp) -> None:
    device = Device(hass, ADDRESS, lamp.speaks.model)
    device.link.hold = True
    try:
        await device.refresh()
        lamp.versions[Domain.physical_ic_count] = (20).to_bytes(2)
        await device.submit(Query(Read.PHYSICAL_IC_COUNT))
        assert (device.identity.current.lights, device.identity.current.segments) == (15, 8)

        lamp.versions[Domain.physical_ic_count] = (19).to_bytes(2)
        await device.submit(Query(Read.PHYSICAL_IC_COUNT))
        assert (device.identity.current.lights, device.identity.current.segments) == (19, 10)
        assert device.identity.current.light_capacity == 19
    finally:
        await device.release()


@COUNTED_LAMP
async def test_cancelled_installed_count_read_retires_the_held_subscription(hass, lamp, monkeypatch) -> None:
    device = Device(hass, ADDRESS, COUNTED)
    device.link.hold = True
    try:
        await device.refresh()
        await device.release()
        lamp.written.clear()
        lamp.versions[Domain.physical_ic_count] = b"\x00\x00"
        queried = asyncio.Event()
        reply = lamp._reply

        def notify_count_read(domain, group):
            if domain == Domain.physical_ic_count:
                queried.set()
            return reply(domain, group)

        monkeypatch.setattr(lamp, "_reply", notify_count_read)
        refresh = asyncio.create_task(device.refresh())
        await asyncio.wait_for(queried.wait(), 1)
        refresh.cancel()
        with pytest.raises(asyncio.CancelledError):
            await refresh

        assert not device.link.connected
        with pytest.raises(TimeoutError, match="physical ic count"):
            await device.submit(Colour((1, 2, 3)))
        assert not any(data[0] == COMMAND_PREFIX for data in lamp.written)
    finally:
        await device.release()


@COUNTED_LAMP
async def test_queued_masks_use_the_confirmed_calibration_on_a_held_link(hass, lamp) -> None:
    device = Device(hass, ADDRESS, COUNTED)
    device.link.hold = True
    try:
        await device.refresh()
        client = lamp.clients[-1]
        lamp.written.clear()
        lamp.write_started, lamp.write_gate = asyncio.Event(), asyncio.Event()
        calibration = asyncio.create_task(device.submit(SetLightCount(12)))
        await asyncio.wait_for(lamp.write_started.wait(), 1)

        async def queued(intent: Colour | SegmentColour, started: asyncio.Event) -> bool:
            started.set()
            return await device.submit(intent)

        whole_started, section_started = asyncio.Event(), asyncio.Event()
        whole = asyncio.create_task(queued(Colour((1, 2, 3)), whole_started))
        section = asyncio.create_task(queued(SegmentColour((((10,), (4, 5, 6)),)), section_started))
        await asyncio.wait_for(asyncio.gather(whole_started.wait(), section_started.wait()), 1)
        lamp.write_gate.set()

        calibrated, painted, refused = await asyncio.gather(calibration, whole, section, return_exceptions=True)
        assert calibrated is True
        assert painted is True
        assert [data[12:14] for data in lamp.written if data[:4] == b"\x33\x05\x15\x01"] == [b"\x3f\x00"]
        assert isinstance(refused, ValueError)
        assert lamp.clients == [client] and client.connected
    finally:
        await device.release()
