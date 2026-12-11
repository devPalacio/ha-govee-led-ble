"""Editable effect templates derived from a model's capabilities and data."""

from typing import Any

from ..models.vocab import Model
from .layers import preset_layer_content

_DEFAULT_PERCENT = 100


def music_template(model: Model, slug: str) -> dict[str, Any]:
    if model.music is None:
        raise KeyError(f"{model.sku} has no music template {slug}")
    mode = next((candidate for candidate in model.music.modes if candidate.slug == slug), None)
    if mode is None:
        raise KeyError(f"{model.sku} has no music template {slug}")
    content: dict[str, Any] = {
        "kind": "music",
        "mode": mode.slug,
        "sensitivity": model.music.sensitivity if mode.default_sensitivity is None else mode.default_sensitivity,
        "colour": None,
        "calm": None,
        "parameters": {
            key: list(spec.default) if isinstance(spec.default, tuple) else spec.default
            for key, spec in mode.parameters.items()
        },
    }
    if mode.preset is not None:
        content["palette"] = [list(colour) for colour in mode.preset.palette]
    return content


def video_template(model: Model, slug: str) -> dict[str, Any]:
    video = model.video
    if video is None:
        raise KeyError(f"{model.sku} has no video template {slug}")
    mode = next((candidate for candidate in video.modes if candidate.slug == slug), None)
    if mode is None:
        raise KeyError(f"{model.sku} has no video template {slug}")
    defaults = video.authoring_defaults
    settings = {setting.value for setting in model.video_settings}
    return {
        "kind": "video",
        "mode": mode.slug,
        "full_screen": defaults.whole_screen,
        "saturation": defaults.saturation,
        "sound_effects": defaults.sound_effects,
        "sound_effects_softness": defaults.softness,
        "white_balance_position": None,
        "relative_brightness": (
            dict.fromkeys(video.brightness_zones, _DEFAULT_PERCENT) if "relative_brightness" in settings else None
        ),
        "blank_screen": False if "blank_screen" in settings else None,
    }


def layered_template(model: Model, preset_id: int) -> dict[str, Any]:
    preset = next((candidate for candidate in model.layered_presets if candidate.preset_id == preset_id), None)
    if preset is None:
        raise KeyError(f"{model.sku} has no layered preset {preset_id}")
    return {
        "kind": "layered",
        "preset_id": preset.preset_id,
        "layers": [preset_layer_content(layer) for layer in preset.layers],
    }
