from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.effects.content import PALETTE_KIND
from custom_components.ha_govee_led_ble.models.h60a1 import MODEL
from custom_components.ha_govee_led_ble.protocol.transport import uploads
from custom_components.ha_govee_led_ble.runtime.intents import frames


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
