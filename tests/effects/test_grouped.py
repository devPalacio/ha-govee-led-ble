"""Fresh grouped input compiles to the qualified records without altering expanded replay."""

from dataclasses import replace

import pytest

from custom_components.ha_govee_led_ble.effects.compiler import compile_content
from custom_components.ha_govee_led_ble.effects.content import EffectError
from custom_components.ha_govee_led_ble.effects.layers import preset_layer_content
from custom_components.ha_govee_led_ble.models.grouped_presets import template_seeds
from custom_components.ha_govee_led_ble.models.vocab import Geometry, Recipe, build
from custom_components.ha_govee_led_ble.runtime.intents import frames
from custom_components.ha_govee_led_ble.studio import Studio
from custom_components.ha_govee_led_ble.studio.projection import templates
from tests.lamps import HRGBIC


def _model(count: int):
    return build(replace(HRGBIC, geometry=Geometry(14, count), layered_recipe=Recipe.GROUPED_METEORS))


@pytest.mark.parametrize("count", [3, 81, 90])
def test_fresh_grouped_frames_match_expanded_seed(count: int) -> None:
    model = _model(count)
    menu = templates(model)
    for seed in template_seeds(count):
        draft = menu[f"template:native-diy:{seed.preset_id}"]
        expanded = {
            "kind": "layered",
            "preset_id": seed.preset_id,
            "layers": [preset_layer_content(layer) for layer in seed.layers],
        }
        packets = frames(model, compile_content(model, draft).intent)
        assert packets == frames(model, compile_content(model, expanded).intent)
        assert packets[-1][:5] == bytes.fromhex("330504d207")


@pytest.mark.parametrize(
    ("start", "targets"),
    [
        (17, ((0,),)),
        (18, ((0,),)),
        (19, ((0, 1, 2),)),
        (20, ((0, 1, 2),)),
        (21, ((0, 1), (2,))),
        (22, ((0, 1), (2,))),
        (23, ((0, 1), (2, 3))),
        (24, ((0,), (1,))),
        (25, ((0,), (1,))),
    ],
)
def test_edited_grouped_frames(start, targets) -> None:
    model = _model(81)
    menu = templates(model)
    draft = menu[f"template:native-diy:{start}"]
    palettes = [[[group, i, 71] for i in range(5 + group)] for group in range(len(targets))]
    speed = start <= 20
    value = 211 if speed else 99
    assert "directions" not in draft["editor"] and "direction" not in draft["grouped"]
    draft["grouped"].update(palettes=palettes, value=value)
    seed = next(seed for seed in template_seeds(81) if seed.preset_id == start)
    layers = [preset_layer_content(layer) for layer in seed.layers]
    for palette, indices in zip(palettes, targets, strict=True):
        for offset, index in enumerate(indices):
            layers[index]["palette"] = palette[offset :: len(indices)]
    for layer in layers:
        if speed:
            layer["overall_movement"]["speed"] = value
        else:
            layer["brightness_patterns"][0]["scope_high"] = value
            if start >= 24:
                layer["brightness_patterns"][0]["scope_low"] = value
    expanded = {"kind": "layered", "preset_id": start, "layers": layers}
    actual = frames(model, compile_content(model, draft).intent)
    assert actual == frames(model, compile_content(model, expanded).intent)
    layers[0]["priority"] = 7
    assert actual != frames(model, compile_content(model, expanded).intent)


@pytest.mark.parametrize("preset", range(17, 26))
async def test_saved_variant_retains_its_expanded_layers_when_count_changes(hass, preset) -> None:
    studio = Studio(hass)
    await studio.load()
    model, resized = _model(81), _model(90)
    draft = templates(model)[f"template:native-diy:{preset}"]
    item = await studio.create("Rain", draft, None)
    draft["grouped"]["value"] = 211
    updated = await studio.update(item.id, item.name, draft, item.version, item.updated_at, None)
    assert "grouped" not in updated.content and "editor" not in updated.content
    assert updated.content["preset_id"] == preset
    expected = frames(model, compile_content(model, draft).intent)
    assert frames(resized, compile_content(resized, updated.content).intent) == expected
    with pytest.raises(EffectError, match="geometry"):
        compile_content(resized, draft)
    draft["grouped"]["direction"] = int(preset in (17, 19, 21, 24))
    with pytest.raises(EffectError, match="direction"):
        compile_content(model, draft)


@pytest.mark.parametrize(
    ("preset", "patch"), [(19, {"palettes": [[[1, 2, 3]]]}), (21, {"direction": 3}), (24, {"value": 24})]
)
def test_invalid_grouped_fields_are_not_uploaded(preset, patch) -> None:
    model = _model(90)
    draft = templates(model)[f"template:native-diy:{preset}"]
    draft["grouped"].update(patch)
    with pytest.raises(EffectError):
        compile_content(model, draft)
