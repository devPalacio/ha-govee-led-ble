"""Replies decode in the form the lamp's identity gives: segment page layouts, and acknowledgements of its uploads."""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.effects.content import EffectError
from custom_components.ha_govee_led_ble.models.vocab import (
    Capability,
    Case,
    Geometry,
    Music,
    MusicMode,
    Read,
    Rule,
    When,
    resolve,
)
from custom_components.ha_govee_led_ble.protocol.converters import segment_mask_pair
from custom_components.ha_govee_led_ble.protocol.transport import A1_PREFIX, A1_UPLOAD, COMMAND_PREFIX, QUERY_PREFIX
from custom_components.ha_govee_led_ble.protocol.writers import paired_colour
from custom_components.ha_govee_led_ble.protocol.writers.standard_commands import Cmd
from custom_components.ha_govee_led_ble.protocol.writers.standard_queries import Query
from custom_components.ha_govee_led_ble.runtime.commands import _checks, _control
from custom_components.ha_govee_led_ble.runtime.intents import (
    MusicIntent,
    PaletteDiy,
    SegmentColour,
    SegmentColourTemp,
    frames,
    kelvin_segments,
)
from custom_components.ha_govee_led_ble.runtime.intents import Query as QueryIntent
from custom_components.ha_govee_led_ble.runtime.state import DeviceState
from custom_components.ha_govee_led_ble.runtime.status import Ack, Reply, decode, reply_keys
from custom_components.ha_govee_led_ble.studio import projection
from tests.fake_lamp import Lamp, Speaks, frame
from tests.lamps import HPAGES as MODEL
from tests.lamps import HRGBIC, NATIVE
from tests.lamps import HVIDEO as VIDEO_MODEL
from tests.models.check import _music_targets

RED, GREEN, BLUE, WHITE = (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)
PAGE = [(10, RED), (20, GREEN), (30, BLUE), (40, WHITE)]


def _full(group: int, records: list[tuple[int, tuple[int, int, int]]]) -> bytes:
    return frame(QUERY_PREFIX, Query.Domain.segments, group, b"".join(bytes([level, *rgb]) for level, rgb in records))


@pytest.mark.parametrize(
    ("model", "identity", "data", "fields"),
    [
        pytest.param(
            MODEL,
            ("1.06.00", "1.00.02", None),
            _full(2, PAGE[:3]),
            {
                **{("level", n): level for n, (level, _rgb) in enumerate(PAGE[:3], 4)},
                **{("colour", n): rgb for n, (_level, rgb) in enumerate(PAGE[:3], 4)},
            },
            id="three-per-page",
        ),
        pytest.param(
            MODEL,
            ("1.00.11", "3.08.01", (3, 1)),
            _full(2, PAGE),
            {
                **{("level", n): level for n, (level, _rgb) in enumerate(PAGE, 5)},
                **{("colour", n): rgb for n, (_level, rgb) in enumerate(PAGE, 5)},
            },
            id="four-per-page",
        ),
        pytest.param(
            VIDEO_MODEL,
            ("1.06.00", "1.00.05", (1, 1)),
            frame(QUERY_PREFIX, Query.Domain.colour_segments, 2, b"".join(bytes(rgb) for _level, rgb in PAGE)),
            {("colour", n): rgb for n, (_level, rgb) in enumerate(PAGE, 5)},
            id="colour-only",
        ),
    ],
)
def test_segment_pages_follow_the_identity(model, identity, data, fields) -> None:
    reply = decode(resolve(model, *identity), data)

    assert isinstance(reply, Reply) and dict(reply.fields) == fields


def test_segment_page_before_identity_resolves_group_size_is_ignored() -> None:
    assert MODEL.status.segment_group_size is None
    assert decode(MODEL, _full(2, PAGE[:3])) is None


def test_binary_serial_device_info_reply_stays_out_of_identity_and_waiter_key() -> None:
    assert reply_keys(NATIVE, frames(NATIVE, QueryIntent(Read.HARDWARE))) == [("hardware", 0)]
    assert decode(NATIVE, frame(QUERY_PREFIX, Query.Domain.hardware, 2, b"12345678")) == Reply(("hardware", 2))
    assert decode(NATIVE, frame(QUERY_PREFIX, Query.Domain.firmware, 0)) == Reply(
        ("firmware", 0), identity={"firmware": ""}
    )


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (bytes.fromhex("1122330000000000"), (17, 34, 51)),
        (bytes.fromhex("ffffff0fa0ffd5a1"), 4000),
    ],
)
def test_standalone_whole_static_mode_decodes_rgb_and_kelvin(payload: bytes, expected: object) -> None:
    bulb = replace(
        MODEL,
        geometry=replace(MODEL.geometry, sections=1),
        status=replace(MODEL.status, mode_colour=True),
    )
    reply = decode(bulb, frame(QUERY_PREFIX, Query.Domain.colour_mode, Cmd.MultiSub.whole_static, payload))
    assert isinstance(reply, Reply) and reply.fields[("colour", 1)] == expected


def test_paired_colour_write_reply_confirmation_and_restore() -> None:
    model = replace(
        MODEL,
        sku="HPAIR",
        capabilities=frozenset(
            {Capability.RGB, Capability.COLOUR_TEMP, Capability.SEGMENT_RGB, Capability.SEGMENT_COLOUR_TEMP}
        ),
        geometry=Geometry(sections=2, lights=2),
        commands=replace(
            MODEL.commands,
            mask=segment_mask_pair,
            writers=replace(MODEL.commands.writers, static_colour=paired_colour.static_colour),
        ),
        status=replace(MODEL.status, mode_pair_colour=True),
        confirm={Capability.SEGMENT_RGB: Read.COLOUR_MODE, Capability.SEGMENT_COLOUR_TEMP: Read.COLOUR_MODE},
    )
    assert frames(model, SegmentColour((((1,), RED),)))[0][:9] == bytes.fromhex("33050d01ff00000000")
    assert reply_keys(model, frames(model, SegmentColour((((1,), RED),)))) == [("ack", 0x33, 5)]
    assert frames(model, SegmentColourTemp((2,), 4000))[0][:9] == bytes.fromhex("33050d10ffd5a10fa0")
    reply = decode(
        model,
        frame(QUERY_PREFIX, Query.Domain.colour_mode, Cmd.MultiSub.whole_static, bytes.fromhex("ff000000000000000fa0")),
    )
    assert isinstance(reply, Reply)
    assert reply.fields == {"mode": ("static", None), ("colour", 1): RED, ("colour", 2): 4000}
    state = DeviceState(lambda: model, retained_palette=False)
    generations = state.request({("colour", 2): 4000})
    state.observe(reply.fields)
    assert state.confirmed(generations)
    assert state.baseline == {("colour", 1): RED, ("colour", 2): 4000}
    invalid = decode(
        model,
        frame(QUERY_PREFIX, Query.Domain.colour_mode, Cmd.MultiSub.whole_static, bytes.fromhex("ff0000ffff1122330000")),
    )
    assert isinstance(invalid, Reply)
    assert ("colour", 1) not in invalid.fields
    assert invalid.fields[("colour", 2)] == (17, 34, 51)


@pytest.mark.parametrize(
    ("writer", "code", "prefix"),
    [(paired_colour.legacy_music, 5, "33050c051e010111ff0000"), (paired_colour.music, 3, "330513031e010111ff0000")],
)
def test_paired_music_uses_the_identity_writer(writer, code: int, prefix: str) -> None:
    model = replace(
        MODEL,
        sku="HPAIR",
        capabilities=frozenset({Capability.MUSIC}),
        music=Music(modes=(MusicMode("rhythm", code, supports_calm=True),)),
        commands=replace(MODEL.commands, writers=replace(MODEL.commands.writers, music_selector=writer)),
    )
    sent = frames(model, MusicIntent("rhythm", sensitivity=30, calm=True, colour=RED, power_on=False))
    assert sent[0].hex().startswith(prefix)
    assert reply_keys(model, sent) == [("ack", 0x33, 5)]


@pytest.mark.parametrize(
    ("writer", "code", "selector"),
    [(paired_colour.legacy_music, 5, 0x0C), (paired_colour.music, 3, 0x13)],
)
@pytest.mark.parametrize(("target", "mask"), [("left", 0x01), ("right", 0x10), (None, 0x11)])
def test_studio_paired_music_target_reaches_fake_lamp(
    writer, code: int, selector: int, target: str | None, mask: int
) -> None:
    model = replace(
        MODEL,
        sku="HPAIR",
        capabilities=frozenset({Capability.MUSIC}),
        music=Music(modes=(MusicMode("rhythm", code, supports_calm=True, colour_targets={"left": 1, "right": 16}),)),
        commands=replace(MODEL.commands, writers=replace(MODEL.commands.writers, music_selector=writer)),
    )
    settings = projection.catalogue(model)["music"]["settings"]["rhythm"]
    assert settings["colour_targets"] == [{"id": "left", "label": "Left"}, {"id": "right", "label": "Right"}]
    content = {"kind": "music", "mode": "rhythm", "sensitivity": 30, "colour": [1, 2, 3], "colour_target": target}
    intent = replace(compile_content(model, content).intent, power_on=False)
    packet = frames(model, intent)[0]
    lamp = Lamp(Speaks(model, "synthetic", b"1.0", b"1.0", "segments", 2))
    replies: list[bytes] = []
    lamp.handle(SimpleNamespace(notify=replies.append), packet)
    assert lamp.written == [packet]
    assert packet[:11] == bytes([0x33, 5, selector, code, 30, 0, 1, mask, 1, 2, 3])
    assert replies and lamp.mode == packet[2:5]


def test_music_targets_are_mode_and_identity_specific() -> None:
    model = replace(
        MODEL,
        sku="HPAIR",
        capabilities=frozenset({Capability.MUSIC}),
        music=Music(modes=(MusicMode("rhythm", 3, colour_targets={"left": 1}), MusicMode("other", 1))),
        commands=replace(MODEL.commands, writers=replace(MODEL.commands.writers, music_selector=paired_colour.music)),
    )
    base = {"kind": "music", "mode": "rhythm", "sensitivity": 30, "colour": [1, 2, 3]}
    for content in (
        {**base, "colour_target": "right"},
        {**base, "mode": "other", "colour_target": "left"},
        {**base, "colour": None, "colour_target": "left"},
    ):
        with pytest.raises(EffectError):
            compile_content(model, content)
    intent = replace(compile_content(model, {**base, "colour_target": "left"}).intent, power_on=False)
    other_identity = replace(model, music=Music(modes=(MusicMode("rhythm", 3),)))
    with pytest.raises(ValueError, match="no colour target"):
        frames(other_identity, intent)
    with pytest.raises(ValueError, match="fixed colour"):
        frames(model, MusicIntent("rhythm", colour_target="left", power_on=False))
    assert "colour_targets" not in projection.catalogue(other_identity)["music"]["settings"]["rhythm"]
    assert _control(intent) != _control(replace(intent, colour_target="right"))
    assert _control(intent) == _control(replace(intent, colour=(4, 5, 6)))


def test_music_target_declarations_require_a_compatible_writer_and_mask() -> None:
    mode = MusicMode("rhythm", 3, colour_targets={"left": 1})
    model = replace(
        MODEL,
        sku="HPAIR",
        capabilities=frozenset({Capability.MUSIC}),
        music=Music(modes=(mode,)),
        commands=replace(MODEL.commands, writers=replace(MODEL.commands.writers, music_selector=paired_colour.music)),
    )
    assert _music_targets(model) == []
    wrong_writer = replace(model, commands=MODEL.commands)
    assert "cannot be written" in " ".join(_music_targets(wrong_writer))
    wrong_mask = replace(model, music=Music(modes=(replace(mode, colour_targets={"left": 2}),)))
    assert "cannot be written" in " ".join(_music_targets(wrong_mask))
    with pytest.raises(ValueError, match="distinct positive masks"):
        replace(mode, colour_targets={"left": 1, "right": 1})


def test_music_target_compilation_cannot_mix_identity_capabilities() -> None:
    targeted = MusicMode("rhythm", 3, colour_targets={"left": 1})
    styled = MusicMode("rhythm", 3, supports_calm=True)
    rule = Rule(
        "target by identity",
        cases=(Case((When("2.00.00"),), {"music.modes": (targeted,)}),),
        otherwise={"music.modes": (styled,)},
    )
    model = replace(
        MODEL,
        sku="HPAIR",
        capabilities=frozenset({Capability.MUSIC}),
        music=Music(modes=(styled,)),
        rules=(rule,),
        commands=replace(MODEL.commands, writers=replace(MODEL.commands.writers, music_selector=paired_colour.music)),
    )
    content = {"kind": "music", "mode": "rhythm", "sensitivity": 30, "colour": [1, 2, 3], "colour_target": "left"}
    with pytest.raises(EffectError):
        compile_content(model, {**content, "calm": True})
    intent = replace(compile_content(model, content).intent, power_on=False)
    old = resolve(model, "1.00.00", "1.00.00", None)
    new = resolve(model, "2.00.00", "1.00.00", None)
    assert frames(new, intent)[0][7] == 1
    with pytest.raises(ValueError, match="no colour target"):
        frames(old, intent)


@pytest.mark.parametrize("selector", [Cmd.MultiSub.static, Cmd.MultiSub.whole_static])
def test_segmented_bar_kelvin_is_authoritative_over_page_colours(selector: int) -> None:
    model = replace(
        MODEL,
        sku="HPAIR",
        geometry=Geometry(sections=4, lights=4),
        status=replace(MODEL.status, segment_group_size=3, kelvin_bars=((1, 2), (3, 4))),
    )
    reply = decode(model, frame(QUERY_PREFIX, Query.Domain.colour_mode, selector, bytes.fromhex("000fa00000")))
    assert isinstance(reply, Reply)
    assert reply.fields == {
        "mode": ("static", None),
        ("bar_kelvin", 1): 4000,
        ("bar_kelvin", 2): 0,
        ("colour", 1): 4000,
        ("colour", 2): 4000,
    }
    state = DeviceState(lambda: model, retained_palette=False)
    state.observe(reply.fields)
    page = {("colour", 1): RED, ("colour", 2): RED, ("colour", 3): BLUE}
    assert state.overlay_bar_kelvin(page) == {("colour", 1): 4000, ("colour", 2): 4000, ("colour", 3): BLUE}
    assert kelvin_segments(model, (2,)) == (1, 2)
    assert _checks(model, Read.SEGMENTS, {("colour", 2): 4000}) == [
        QueryIntent(Read.COLOUR_MODE),
        QueryIntent(Read.SEGMENTS, 1),
    ]
    assert not state.matches(("colour", 3), 4000, model.commands.kelvin(4000)[1])


def test_an_early_upload_waits_for_one_acknowledgement_at_its_end() -> None:
    model = resolve(VIDEO_MODEL, "1.06.00", "1.00.05", (1, 1))  # protocol 1/1 speaks the early language
    sent = frames(model, PaletteDiy(((0, 0),), 50, (RED, GREEN), combined=False, code=1))

    keys = reply_keys(model, sent)

    upload_ack = ("ack", A1_PREFIX, A1_UPLOAD)
    assert keys == [None] * (len(sent) - 2) + [upload_ack, ("ack", COMMAND_PREFIX, Cmd.CommandOp.multi)]
    assert decode(model, frame(A1_PREFIX, A1_UPLOAD)) == Ack(upload_ack, True)


@pytest.mark.parametrize("raw", [b"\x00\x00", b"\xff\xff", b"\x00\x1f"])
def test_out_of_range_physical_ic_count_reply_does_not_update_identity(raw: bytes) -> None:
    reply = decode(HRGBIC, frame(QUERY_PREFIX, Query.Domain.physical_ic_count, raw[0], raw[1:]))
    assert reply == Reply(("physical_ic_count", 0))
