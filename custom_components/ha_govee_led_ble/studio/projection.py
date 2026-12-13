"""Per-device Effect Studio facts derived from a resolved model."""

from typing import Any

from ..effects.content import STATIC_RGB_KIND
from ..effects.layers import preset_layer_content
from ..effects.native import content as native_content
from ..effects.templates import layered_template, native_template_id
from ..models.music import MUSIC_PALETTE_MAX, MusicParameterSpec
from ..models.vocab import (
    DEFAULT_BLANK_LAYER,
    HDR_POSITIONS,
    Capability,
    EffectKind,
    Model,
    VideoLayout,
    VideoSetting,
    WhiteBalanceScale,
)
from ..protocol.writers import single_palette_diy as single

_DEFAULT_PERCENT = 100
_BLANK_DURATION_MAX = 0xFFFF
_VIDEO_SETTINGS = (
    VideoSetting.CAPTURE_REGION,
    VideoSetting.SOUND_EFFECTS,
    VideoSetting.BLANK_SCREEN,
    VideoSetting.HDR_CONTRAST,
    VideoSetting.BLACK_BORDER,
    VideoSetting.SATURATION,
    VideoSetting.WHITE_BALANCE,
    VideoSetting.RELATIVE_BRIGHTNESS,
)


def catalogue(model: Model) -> dict[str, Any]:
    sized_palette = _sized_palette(model)
    custom_kinds = [
        kind.value
        for kind in EffectKind
        if kind in model.effects
        and kind not in {EffectKind.NATIVE_DIY, EffectKind.NATIVE_PAINT}
        and (kind is not EffectKind.SIZED_PALETTE or sized_palette is not None)
    ]
    if Capability.SEGMENT_RGB in model.capabilities and model.segments > 0:
        custom_kinds.append(STATIC_RGB_KIND)
    accumulation = [
        {"id": native_template_id(model, preset), "label": preset.name}
        for preset in model.native_presets
        if (family := model.native_families.get(preset.family)) is not None
        and family.body is EffectKind.ACCUMULATION
        and family.body in model.effects
    ]
    return {
        "custom_kinds": custom_kinds,
        "destinations": {
            kind.value: {"min": route.destination_range[0], "max": route.destination_range[1]}
            for kind, route in model.effects.items()
            if route.destination_range is not None
        },
        "painted": _painted(model),
        "palette": _palette(model),
        "layered": _layered(model),
        **({"accumulation": accumulation} if accumulation else {}),
        **({"sized_palette": sized_palette} if sized_palette is not None else {}),
        "music": _music(model),
        "video": _video(model),
    }


def _sized_palette(model: Model) -> dict[str, Any] | None:
    if EffectKind.SIZED_PALETTE not in model.effects:
        return None
    variants = [
        {
            "family": family_id,
            "variant": variant.variant,
            "label": variant.label,
            "palette_min": variant.palette_min,
            "directions": list(single.sized_directions(variant.variant)),
        }
        for family_id, family in model.native_families.items()
        if family.body is EffectKind.SIZED_PALETTE
        for variant in family.variants
    ]
    return (
        {
            "variants": variants,
            "palette_max": single.SIZED_PALETTE_MAX,
            "speed_min": single.SIZED_SPEED_MIN,
            "speed_max": single.SIZED_SPEED_MAX,
            "default_speed": single.SIZED_SPEED_DEFAULT,
        }
        if variants
        else None
    )


def templates(model: Model) -> dict[str, dict[str, Any]]:
    found = {
        f"template:native-diy:{preset.preset_id}": layered_template(model, preset.preset_id)
        for preset in model.layered_presets
    }
    found.update(
        {
            native_template_id(model, preset): native_content(preset.body, preset.family, preset_id=preset.preset_id)
            for preset in model.native_presets
        }
    )
    return found


def video_settings(model: Model) -> tuple[VideoSetting, ...]:
    if Capability.VIDEO not in model.capabilities or model.video is None:
        return ()
    return tuple(setting for setting in _VIDEO_SETTINGS if setting in model.video_settings)


def _painted(model: Model) -> dict[str, Any] | None:
    route = model.effects.get(EffectKind.PAINTED)
    if route is None or model.paint is None:
        return None
    count = model.lights if model.paint.addressing == "lights" and model.lights is not None else model.segments
    return {
        "count": count,
        "addressing": model.paint.addressing,
        "background": list(model.paint.background),
        "effects": [{"id": style.key, "label": style.label} for style in model.paint.styles],
        "defaults": {
            "effect": model.paint.default_style,
            "speed": model.paint.default_speed,
            "brightness": model.paint.default_brightness,
        },
        "speed_min": 0,
        "speed_max": route.speed_max,
        "brightness_min": 0,
        "brightness_max": 100,
    }


def _palette(model: Model) -> dict[str, Any] | None:
    kinds = {EffectKind.PALETTE, EffectKind.PALETTE_COMBINED}
    routes = [
        model.effects[kind] for kind in (EffectKind.PALETTE, EffectKind.PALETTE_COMBINED) if kind in model.effects
    ]
    if not kinds.intersection(model.effects) or model.palette is None:
        return None
    return {
        "effects": _effects(model),
        "default_palette": [list(colour) for colour in model.palette.default_colours],
        "palette_min": min(family.palette_min for family in model.palette.families),
        "palette_max": max((family.palette_max for family in model.palette.families), default=MUSIC_PALETTE_MAX),
        "multi_max": 4,
        "speed_min": 0,
        "speed_max": max((route.speed_max for route in routes), default=100),
    }


def _effects(model: Model) -> list[dict[str, Any]]:
    if model.palette is None:
        return []
    speed_max = min(
        (route.speed_max for kind, route in model.effects.items() if kind is EffectKind.PALETTE),
        default=100,
    )
    return [
        {
            "id": family.key,
            "label": family.label,
            "family": family.code,
            "category": "single_layer",
            "rate": "sensitivity" if family.key == "music" else "speed",
            "rate_min": model.palette.basic_speed_min,
            "rate_max": speed_max,
            "multi_rate_min": model.palette.combined_speed_min,
            "supports_multi": family.supports_multi,
            "palette_max": family.palette_max,
            "palette_min": family.palette_min,
            "variations": [
                {"id": style.key, "label": style.label, "variant": style.code} for style in family.substyles
            ],
        }
        for family in model.palette.families
    ]


def _layered(model: Model) -> dict[str, Any] | None:
    if EffectKind.LAYERED not in model.effects:
        return None
    return {
        "default_layer": preset_layer_content(DEFAULT_BLANK_LAYER),
        "templates": [
            {
                "id": f"template:native-diy:{preset.preset_id}",
                "label": preset.name,
                "category": preset.category,
            }
            for preset in model.layered_presets
        ],
    }


def _music(model: Model) -> dict[str, Any] | None:
    if Capability.MUSIC not in model.capabilities or model.music is None:
        return None
    return {
        "modes": [{"id": mode.slug, "label": mode.slug.replace("_", " ").title()} for mode in model.music.modes],
        "settings": _music_settings(model),
        "sensitivity_min": 0,
        "sensitivity_max": model.music.sensitivity_max,
    }


def _music_settings(model: Model) -> dict[str, Any]:
    if model.music is None:
        return {}
    return {
        mode.slug: {
            "available": True,
            "colour": "specified" in mode.colour_modes,
            **(
                {"colour_targets": [{"id": key, "label": key.replace("_", " ").title()} for key in mode.colour_targets]}
                if mode.colour_targets
                else {}
            ),
            "palette_size": len(mode.preset.palette) if mode.preset else 0,
            **(
                {
                    "palette": {
                        "min": mode.palette_range[0],
                        "max": mode.palette_range[1],
                        "default": [list(c) for c in mode.preset.palette],
                    }
                }
                if mode.preset
                else {}
            ),
            "style": mode.supports_calm,
            "calm_default": False,
            "parameters": {key: _music_parameter(spec) for key, spec in mode.parameters.items()},
            "evidence": "model music preset",
        }
        for mode in model.music.modes
    }


def _music_parameter(spec: MusicParameterSpec) -> dict[str, Any]:
    default = list(spec.default) if isinstance(spec.default, tuple) else spec.default
    if spec.kind == "colour":
        return {"kind": spec.kind, "default": default, "allow_none": spec.allow_none}
    return {
        "kind": spec.kind,
        "default": default,
        "min": spec.minimum,
        "max": spec.maximum,
        "options": list(spec.options),
    }


def _video(model: Model) -> dict[str, Any] | None:
    if Capability.VIDEO not in model.capabilities or model.video is None:
        return None
    return {
        "modes": [{"id": mode.slug, "label": mode.slug.replace("_", " ").title()} for mode in model.video.modes],
        "settings": [_video_setting(model, setting) for setting in video_settings(model)],
    }


def _video_setting(model: Model, setting: VideoSetting) -> dict[str, Any]:
    video = model.video
    if video is None:
        raise ValueError("video settings need a video specification")
    defaults = video.authoring_defaults
    if setting is VideoSetting.CAPTURE_REGION:
        if modes := video.capture_modes:
            return {
                "id": setting.value,
                "label": "Picture style" if video.layout is VideoLayout.FOUR_STYLE else "Capture region",
                "kind": "scalar",
                "fields": [
                    {
                        "key": "capture_mode",
                        "label": "Picture style" if video.layout is VideoLayout.FOUR_STYLE else "Capture mode",
                        "section": "general",
                        "control": {
                            "kind": "select",
                            "default": next(iter(modes)),
                            "options": [{"value": value, "label": value.title()} for value in modes],
                        },
                    }
                ],
                "blank_screen_policy": None,
                **({"partial": True} if video.layout is VideoLayout.FOUR_STYLE else {}),
            }
        return {
            "id": setting.value,
            "label": "Capture region",
            "kind": "scalar",
            "fields": [
                {
                    "key": "full_screen",
                    "label": "Capture area",
                    "section": "general",
                    "control": {
                        "kind": "select",
                        "default": defaults.whole_screen,
                        "options": [
                            {"value": True, "label": "Full screen"},
                            {"value": False, "label": "Part screen"},
                        ],
                    },
                }
            ],
            "blank_screen_policy": None,
            **({"partial": True} if video.fresh_mode else {}),
        }
    if setting is VideoSetting.SOUND_EFFECTS:
        return {
            "id": setting.value,
            "label": "Sound effects",
            "kind": "scalar",
            "fields": [
                {
                    "key": "sound_effects",
                    "label": "Sound effects",
                    "section": "general",
                    "control": {"kind": "switch", "default": defaults.sound_effects},
                },
                {
                    "key": "sound_effects_softness",
                    "label": "Softness",
                    "section": "general",
                    "when_true": "sound_effects",
                    "control": {
                        "kind": "number",
                        "default": defaults.softness,
                        "min": 0 if video.inline_zones else 1,
                        "max": _DEFAULT_PERCENT - 1 if video.inline_zones else _DEFAULT_PERCENT,
                    },
                },
            ],
            "blank_screen_policy": None,
            **({"partial": True} if video.fresh_mode else {}),
        }
    if setting is VideoSetting.HDR_CONTRAST:
        return {
            "id": setting.value,
            "label": "HDR contrast",
            "kind": "scalar",
            "fields": [
                {
                    "key": setting.value,
                    "label": "HDR contrast",
                    "section": "image",
                    "control": {
                        "kind": "number",
                        "min": HDR_POSITIONS.start,
                        "max": HDR_POSITIONS[-1],
                        "default": HDR_POSITIONS.start,
                    },
                }
            ],
            "blank_screen_policy": None,
            "partial": True,
        }
    if setting is VideoSetting.BLACK_BORDER:
        return {
            "id": setting.value,
            "label": "Black bar elimination",
            "kind": "scalar",
            "fields": [
                {
                    "key": "black_border",
                    "label": "Black bar elimination",
                    "section": "image",
                    "control": {"kind": "switch", "default": False},
                }
            ],
            "blank_screen_policy": None,
        }
    if setting is VideoSetting.BLANK_SCREEN:
        policy = video.blank_screen
        if policy is None:
            raise ValueError("blank screen needs a default policy")
        return {
            "id": setting.value,
            "label": "Blank screen",
            "kind": "scalar",
            "fields": [
                {
                    "key": "blank_screen",
                    "label": "Blank screen",
                    "section": "general",
                    "control": {"kind": "switch", "default": False},
                }
            ],
            "blank_screen_policy": {
                "default_detection": policy.detection,
                "default_low_brightness_seconds": policy.low_brightness_seconds,
                "default_same_tone_seconds": policy.same_tone_seconds,
                "duration_min": 0,
                "duration_max": _BLANK_DURATION_MAX,
                **(
                    {"timer_choices": video.blank_screen_timer_choices._asdict()}
                    if video.blank_screen_timer_choices is not None
                    else {}
                ),
            },
        }
    if setting is VideoSetting.SATURATION:
        return {
            "id": setting.value,
            "label": "Saturation",
            "kind": "scalar",
            "fields": [
                {
                    "key": "saturation",
                    "label": "Saturation",
                    "section": "image",
                    "control": {
                        "kind": "number",
                        "default": defaults.saturation,
                        "min": 1 if video.fresh_mode else 0,
                        "max": _DEFAULT_PERCENT,
                    },
                }
            ],
            "blank_screen_policy": None,
            **({"partial": True} if video.fresh_mode else {}),
        }
    if setting is VideoSetting.WHITE_BALANCE:
        positions = video.white_balance_positions
        direct = video.white_balance is WhiteBalanceScale.DIRECT_POSITION
        return {
            "id": setting.value,
            "label": "White balance",
            "kind": "scalar",
            "fields": [
                {
                    "key": "white_balance_position",
                    "label": "White balance",
                    "section": "image",
                    "control": {
                        "kind": "number",
                        "default": None if direct else max(1, (len(positions) + 1) // 2),
                        "min": positions.start,
                        "max": max(1, positions.stop - 1),
                        **({} if direct else {"endpoints": ["Cool", "Warm"]}),
                    },
                }
            ],
            "blank_screen_policy": None,
        }
    return {
        "id": setting.value,
        "label": "Relative brightness",
        "kind": "zones",
        "key": "relative_brightness",
        "zones": list(video.brightness_zones),
        "min": 1,
        "max": _DEFAULT_PERCENT,
        "default": _DEFAULT_PERCENT,
        **({"partial": True} if video.inline_zones else {}),
    }
