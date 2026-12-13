"""Expand grouped template input; expanded layer records are never read back into this editor."""

from collections.abc import Mapping
from typing import Any, NamedTuple

from ..models.grouped_presets import MOVING_COLOURS, template_seeds
from ..models.music import MUSIC_PALETTE
from ..models.vocab import Model, Recipe
from .content import EffectError, integer, rgb
from .layers import preset_layer_content


class Family(NamedTuple):
    start: int
    directions: tuple[str, ...]
    groups: tuple[tuple[str, int], ...]
    control: str
    minimum: int
    default: int


_TWO_WAY = 2
_STACK = 24
_MAX_COLOURS = 8
_DIRECTIONS = ("Clockwise", "Counterclockwise")
_FAMILIES = (
    Family(17, _DIRECTIONS, (("Meteor colours", 1),), "Speed", 200, 253),
    Family(19, _DIRECTIONS, (("Shower colours", 3),), "Speed", 200, 253),
    Family(21, (*_DIRECTIONS, "Two-way"), (("Bloom colours", 2), ("Moving colours", 2)), "Brightness", 50, 255),
    Family(_STACK, _DIRECTIONS, (("Stack colours", 1), ("Moving colours", 1)), "Brightness", 25, 140),
)


def _family(preset_id: int) -> Family | None:
    return next((f for f in _FAMILIES if f.start <= preset_id < f.start + len(f.directions)), None)


def template(model: Model, preset_id: int) -> dict[str, Any] | None:
    if model.layered_recipe is not Recipe.GROUPED_METEORS or (family := _family(preset_id)) is None:
        return None
    palettes = [[list(colour) for colour in MUSIC_PALETTE]]
    if family.groups[1:]:
        palettes.append([list(colour) for colour in MOVING_COLOURS])
    return {
        "kind": "layered",
        "preset_id": preset_id,
        "layers": [],
        "grouped": {
            "recipe": Recipe.GROUPED_METEORS.value,
            "lights": model.lights,
            "direction": preset_id - family.start,
            "value": family.default,
            "palettes": palettes,
        },
        "editor": {
            "directions": family.directions,
            "groups": family.groups,
            "control": family.control,
            "minimum": family.minimum,
        },
    }


def materialise(content: Mapping[str, Any], model: Model | None = None) -> dict[str, Any]:
    """Store expanded records at the draft's geometry; require a matching grant before previewing it."""
    if content.get("kind") != "layered" or "grouped" not in content:
        return dict(content)
    draft = content["grouped"]
    if content.get("layers") != [] or not isinstance(draft, Mapping) or draft.get("recipe") != Recipe.GROUPED_METEORS:
        raise EffectError("expected a fresh grouped template without expanded layer records")
    preset_id = integer(content, "preset_id", 17, 25)
    lights = integer(draft, "lights", 1, 0xFFFF)
    if model is not None and (model.layered_recipe is not Recipe.GROUPED_METEORS or lights != model.lights):
        raise EffectError("grouped template does not match the current lamp geometry or recipe")
    family = _family(preset_id)
    if family is None:
        raise EffectError("unknown grouped template")
    direction = integer(draft, "direction", 0, len(family.directions) - 1)
    value = integer(draft, "value", family.minimum, 255)
    palettes = draft.get("palettes")
    if not isinstance(palettes, list) or len(palettes) != len(family.groups):
        raise EffectError("wrong number of template colour groups")
    presets = template_seeds(lights) if model is None else model.layered_presets
    seed = next(p for p in presets if p.preset_id == family.start + direction)
    layers = [preset_layer_content(layer) for layer in seed.layers]
    targets = {
        17: ((0,),),
        19: ((0, 1, 2),),
        21: ((0, 1), (2, 3) if direction == _TWO_WAY else (2,)),
        _STACK: ((0,), (1,)),
    }
    for palette, (label, minimum), indices in zip(palettes, family.groups, targets[family.start], strict=True):
        if not isinstance(palette, list) or not minimum <= len(palette) <= _MAX_COLOURS:
            raise EffectError(f"{label} needs {minimum} to 8 colours")
        colours = [list(rgb(colour, label)) for colour in palette]
        for offset, index in enumerate(indices):
            layers[index]["palette"] = colours[offset :: len(indices)]
    for layer in layers:
        if family.control == "Speed":
            layer["overall_movement"]["speed"] = value
        else:
            for pattern in layer["brightness_patterns"]:
                pattern["scope_high"] = value
                if family.start == _STACK:
                    pattern["scope_low"] = value
    return {"kind": "layered", "preset_id": preset_id, "layers": layers}
