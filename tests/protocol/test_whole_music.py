"""Whole-device music carries RGB only for a fixed colour, and a mode code only when the lamp has styles."""

import pytest
from kaitaistruct import KaitaiStructError

from custom_components.ha_govee_led_ble.protocol.converters import Rgb
from custom_components.ha_govee_led_ble.protocol.frame import parse
from custom_components.ha_govee_led_ble.protocol.writers import whole_music


@pytest.mark.parametrize(
    ("sensitivity", "colour", "expected"),
    [
        (99, None, "3305030063000000000000000000000000000056"),
        (0, (18, 52, 86), "3305030100123456000000000000000000000044"),
    ],
)
def test_single_music_names_no_mode(sensitivity: int, colour: Rgb | None, expected: str) -> None:
    assert whole_music.single_music_selector(7, sensitivity, colour=colour).hex() == expected


@pytest.mark.parametrize(
    ("body", "colour"),
    [("0063", None), ("0163ff0000", (255, 0, 0)), ("0263ff0000", (255, 0, 0))],
)
def test_single_music_reply_reads_any_nonzero_flag_as_fixed_colour(body: str, colour: Rgb | None) -> None:
    reply = parse(whole_music.WholeMusic.SingleMusic, bytes.fromhex(body).ljust(16, b"\0"))
    assert reply.sensitivity == 99
    assert reply.has_fixed_colour is (colour is not None)
    assert (None if colour is None else (reply.rgb.red, reply.rgb.green, reply.rgb.blue)) == colour


@pytest.mark.parametrize(
    ("mode", "sensitivity", "colour", "expected"),
    [
        (0, 99, None, "33050e006300000000000000000000000000005b"),
        (1, 42, (18, 52, 86), "33050e012a011234560000000000000000000062"),
    ],
)
def test_styled_music_writes_style_sensitivity_and_optional_colour(
    mode: int, sensitivity: int, colour: Rgb | None, expected: str
) -> None:
    assert whole_music.music_selector(mode, sensitivity, colour=colour).hex() == expected


def test_whole_music_refuses_what_its_selectors_cannot_carry() -> None:
    with pytest.raises(KaitaiStructError):
        whole_music.music_selector(0, 100)
    with pytest.raises(KaitaiStructError):
        whole_music.single_music_selector(0, 100)
    with pytest.raises(ValueError, match="is not a valid"):
        whole_music.music_selector(2, 99)
    with pytest.raises(ValueError, match="no calm flag"):
        whole_music.single_music_selector(0, 99, calm=True)
