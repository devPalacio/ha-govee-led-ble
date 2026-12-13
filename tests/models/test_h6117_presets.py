"""Normal templates have their own scene, identity grant and upload acknowledgement."""

import json
from hashlib import sha256
from pathlib import Path

import pytest

from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.effects.templates import layered_template
from custom_components.ha_govee_led_ble.models.h6117 import MODEL
from custom_components.ha_govee_led_ble.models.vocab import EffectKind, resolve
from custom_components.ha_govee_led_ble.runtime.commands import RejectedError
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.intents import frames
from tests.fake_lamp import ADDRESS


@pytest.mark.parametrize(
    ("firmware", "hardware", "protocol", "templates", "uploads"),
    [
        (None, None, None, False, False),
        ("1.04.00", "1.00.01", (2, 1), False, False),
        ("1.03.99", "1.00.02", (1, 1), False, False),
        ("1.03.99", "1.00.02", (2, 1), True, False),
        ("1.04.00", "1.00.02", (1, 1), True, True),
    ],
)
def test_normal_templates_and_ble_scene_uploads_have_distinct_grants(firmware, hardware, protocol, templates, uploads):
    model = resolve(MODEL, firmware, hardware, protocol)
    assert bool(model.layered_presets) == (EffectKind.LAYERED in model.effects) == templates
    assert model.scenes is not None and model.scenes.uploads == uploads


def test_ordered_normal_templates_upload_their_records_then_select_the_scene() -> None:
    model = resolve(MODEL, "1.04.00", "1.00.02", (1, 1))
    assert [preset.preset_id for preset in model.layered_presets] == list(range(20, 33))
    assert [preset.name for preset in model.layered_presets] == [
        "Brilliant / Colorful 1",
        "Brilliant / Colorful 2",
        "Colorful Sky",
        "Meteor 1",
        "Meteor 2",
        "Meteor Shower 1",
        "Meteor Shower 2",
        "Shine",
        "Bloom 1",
        "Bloom 2",
        "Bloom 3",
        "Stack 1",
        "Stack 2",
    ]
    wire = bytearray()
    for preset in model.layered_presets:
        content = layered_template(model, preset.preset_id)
        packets = frames(model, compile_content(model, content).intent)
        assert packets[-1] == bytes.fromhex("330504d2070000000000000000000000000000e7")
        wire.extend(b"".join(packets))
    assert sha256(wire).hexdigest() == "0031482377b959ac6b2f332cdd47f12070dd57ea0ad4ebcc9a55c1d9a1ced239"


@pytest.mark.parametrize("lamp", [MODEL.sku], indirect=True)
async def test_refused_normal_template_upload_does_not_start_the_scene(hass, lamp) -> None:
    device = Device(hass, ADDRESS, MODEL)
    device.advertisement(lamp.speaks.advertised, lamp.speaks.name)
    try:
        await device.refresh()
        model = device.identity.current
        intent = compile_content(model, layered_template(model, 20)).intent
        lamp.uploads = "refused"
        lamp.written.clear()
        with pytest.raises(RejectedError):
            await device.submit(intent)
        assert lamp.written[-1][:2] == b"\xa3\xff"
        assert not any(packet.startswith(b"\x33\x05\x04") for packet in lamp.written)
    finally:
        await device.release()


def test_replay_pre_extraction_stored_layers() -> None:
    stored = json.loads((Path(__file__).parent / "fixtures" / "h6117_saved_layered.json").read_text())
    model = resolve(MODEL, "1.06.10", "1.00.05", (10, 1))
    packets = frames(model, compile_content(model, stored).intent)
    assert sha256(b"".join(packets)).hexdigest() == "dc1c5f213e4d4a012a99c145de7e85023b1ce3ad1fa257ca446f1009f47e1e23"
