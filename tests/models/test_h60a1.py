import pytest

from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.effects.content import PALETTE_KIND, EffectError
from custom_components.ha_govee_led_ble.models.h60a1 import MODEL
from custom_components.ha_govee_led_ble.protocol.transport import uploads
from custom_components.ha_govee_led_ble.runtime.intents import frames
from custom_components.ha_govee_led_ble.studio import projection


def test_basic_fade_whole_light_accepts_zero_speed_and_encodes_red() -> None:
    content = {
        "kind": PALETTE_KIND,
        "family": 0,
        "variant": 0,
        "speed": 0,
        "palette": [[255, 0, 0]],
    }

    [(_, envelope)] = uploads(frames(MODEL, compile_content(MODEL, content).intent))

    assert envelope[3:10] == bytes.fromhex("00000003ff0000")


def test_h60a1_palette_whole_label_music_and_chase_limit() -> None:
    projected = projection.catalogue(MODEL)["palette"]["effects"]
    assert all(effect["id"] != "music" for effect in projected)
    assert [effect["variations"][0]["label"] for effect in projected[:3]] == ["Whole light"] * 3
    with pytest.raises(EffectError, match="4/8 is not in the catalogue"):
        compile_content(
            MODEL,
            {"kind": PALETTE_KIND, "family": 4, "variant": 8, "speed": 50, "palette": [[255, 0, 0]]},
        )
    compiled = compile_content(
        MODEL,
        {"kind": PALETTE_KIND, "family": 10, "variant": 0, "speed": 50, "palette": [[255, 0, 0]] * 8},
    )
    assert compiled.signature == "diy:254"
    with pytest.raises(EffectError, match="to 8 colours"):
        compile_content(
            MODEL,
            {"kind": PALETTE_KIND, "family": 10, "variant": 0, "speed": 50, "palette": [[255, 0, 0]] * 9},
        )
