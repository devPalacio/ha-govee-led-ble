import pytest

from custom_components.ha_govee_led_ble.protocol.frame import guard, parse, xor_checksum
from custom_components.ha_govee_led_ble.protocol.transport import uploads
from custom_components.ha_govee_led_ble.protocol.writers import counted_palette_music

PALETTE = ((1, 2, 3), (4, 5, 6), (7, 8, 9), (10, 11, 12), (13, 14, 15), (16, 17, 18))
PALETTE_BYTES = bytes(range(1, 19))


def test_counted_palette_body_preserves_raw_code_palette_and_parameter_order() -> None:
    opaque_code = 0
    settings = {"first": 0xA1, "colour": (0xB1, 0xB2, 0xB3), "last": 0xC1}

    frames = counted_palette_music.music_body(opaque_code, PALETTE, settings)
    [(end, envelope)] = uploads(frames)
    body = bytes((opaque_code, len(PALETTE))) + PALETTE_BYTES + bytes((0xA1, 0xB1, 0xB2, 0xB3, 0xC1))

    assert end == len(frames) - 1
    assert envelope[2 : 3 + len(body)] == bytes((0x41,)) + body
    decoded = parse(counted_palette_music.CountedPaletteMusic, body)
    assert (decoded.mode, decoded.num_palette, decoded.parameters) == (opaque_code, len(PALETTE), list(body[20:]))
    assert guard("musiccounted", frames) == frames


def test_counted_palette_selector_preserves_raw_code_and_sensitivity() -> None:
    opaque_code = 0
    sensitivity = 99
    sent = counted_palette_music.selector(opaque_code, sensitivity)
    expected = bytes.fromhex("330513") + bytes((opaque_code, sensitivity)) + bytes(14)

    assert sent[:-1] == expected
    assert sent[-1] == xor_checksum(expected)
    decoded = parse(counted_palette_music.CountedPaletteMusicSelector, sent)
    assert (decoded.mode, decoded.sensitivity) == (opaque_code, sensitivity)
    assert guard("musiccounted", [sent]) == [sent]


@pytest.mark.parametrize(
    "settings",
    [
        {"invalid_rgb": (1, 2)},
        {"negative": -1},
        {"too_large": 0x100},
    ],
)
def test_counted_palette_parameters_must_fit_the_wire_shape(settings: dict[str, int | tuple[int, ...]]) -> None:
    with pytest.raises(ValueError, match=r"must (be an RGB colour|fit in one byte)"):
        counted_palette_music.music_body(0, PALETTE, settings)
