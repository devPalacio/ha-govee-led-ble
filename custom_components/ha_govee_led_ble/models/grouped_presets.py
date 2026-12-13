"""Geometry-dependent seeds for grouped meteor, bloom and stack editors."""

from dataclasses import replace

from .layered_presets import LayeredPreset
from .music import BLUE, GREEN, RED
from .normal_layered_presets import rgbic_normal_layered_presets

MOVING_COLOURS = (RED, GREEN, BLUE)
_MAX_SELECTION_WIDTH = 0xFFFF
_SPLIT_BLOOM = 23


def template_seeds(ic_count: int) -> tuple[LayeredPreset, ...]:
    """Construct the nine default records in menu order, before upload framing.

    The installed count controls rain and bloom selection widths. Serialise
    these layers without the generic free-form editor's geometry fit.
    """
    if type(ic_count) is not int or not 1 <= ic_count <= _MAX_SELECTION_WIDTH:
        raise ValueError("template geometry needs a positive two-byte IC count")
    normal = {preset.preset_id: preset for preset in rgbic_normal_layered_presets(ic_count)}
    seeds = []
    for seed_id, variant in enumerate((23, 24, 25, 26, 28, 29, 30, 31, 32), start=17):
        preset = normal[variant]
        layers = list(preset.layers)
        if seed_id in (21, 22):
            layers[2] = replace(layers[2], palette=MOVING_COLOURS)
        elif seed_id == _SPLIT_BLOOM:
            for index in (0, 1):
                layers[2 + index] = replace(layers[2 + index], palette=MOVING_COLOURS[index::2])
        elif seed_id in (24, 25):
            layers[1] = replace(layers[1], palette=MOVING_COLOURS)
        seeds.append(replace(preset, preset_id=seed_id, layers=tuple(layers)))
    return tuple(seeds)
