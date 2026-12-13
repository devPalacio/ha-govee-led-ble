"""Saved-effect content to one runtime intent, checked against the model's Studio facts."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..models.catalogue import Scene
from ..models.music import MusicMode, check_music_palette, check_music_parameters
from ..models.vocab import (
    HDR_POSITIONS,
    INLINE_VIDEO_ZONES,
    BlankScreenPolicy,
    BlankScreenTimerChoices,
    Capability,
    EffectKind,
    EffectRoute,
    Model,
    PictureStyle,
    VideoSubmode,
    outcomes,
)
from ..protocol.converters import PERCENT_MAX, Rgb
from ..runtime import intents
from . import grouped, native, scenes
from .content import (
    LAYERED_KIND,
    MUSIC_KIND,
    NATIVE_KINDS,
    PAINTED_KIND,
    PALETTE_COMBINED_KIND,
    PALETTE_KIND,
    SCENE_BUILTIN_KIND,
    STATIC_RGB_KIND,
    VIDEO_KIND,
    EffectError,
    integer,
    rgb,
)

_DIY_CODE_MAX = 0xFFFF  # DIY codes travel as two bytes
_SECONDS_MAX = 0xFFFF  # blank-screen delays travel as two bytes
_BLANK_DETECTIONS = (1, 2)  # low brightness, same tone
_BLANK_POLICY = (
    "blank_screen_detection",
    "blank_screen_low_brightness_duration_seconds",
    "blank_screen_same_tone_duration_seconds",
)
_ALLOWED_VIDEO_KEYS = frozenset(
    {
        "kind",
        "mode",
        "full_screen",
        "capture_mode",
        "saturation",
        "sound_effects",
        "sound_effects_softness",
        "white_balance_position",
        "relative_brightness",
        "blank_screen",
        "black_border",
        "hdr_contrast",
        *_BLANK_POLICY,
    }
)


@dataclass(frozen=True)
class Compiled:
    intent: intents.Intent
    kind: str
    mode: tuple[str, int | None]  # the colour mode and code the lamp reports once the effect runs

    @property
    def signature(self) -> str:
        """What the lamp reports once the effect runs. Music is named by its mode, as earlier records name it: the
        code that mode reports differs between command languages."""
        if isinstance(self.intent, intents.MusicIntent):
            return music_signature(self.intent.mode)
        return self.mode[0] if self.mode[0] == "static" else f"{self.mode[0]}:{self.mode[1]}"

    @property
    def diy_code(self) -> int | None:
        return self.mode[1] if self.mode[0] == "diy" else None


def music_signature(mode: str) -> str:
    return f"music:{mode}"


def reported_signatures(model: Model, mode: tuple[str, int | None]) -> set[str]:
    """The signatures a compiled effect has that leaves the lamp reporting this mode: music by the name of each mode
    this lamp reports by that code."""
    if mode[0] == "music" and model.music is not None:
        return {music_signature(m.slug) for m in model.music.modes if m.code == mode[1]}
    if mode[0] == "static":
        return {"static"}
    return {f"{mode[0]}:{mode[1]}"}


def content_route(model: Model, content: Mapping[str, Any]) -> EffectRoute | None:
    """The upload route content uses, excluding catalogue scenes that start by their catalogue identity."""
    kind = content.get("kind")
    if not isinstance(kind, str):
        return None
    uploaded = {
        PAINTED_KIND: EffectKind.PAINTED,
        PALETTE_KIND: EffectKind.PALETTE,
        PALETTE_COMBINED_KIND: EffectKind.PALETTE_COMBINED,
        LAYERED_KIND: EffectKind.LAYERED,
    }.get(kind)
    if uploaded is not None:
        return model.effects.get(uploaded)
    if kind in NATIVE_KINDS:
        family_id = content.get("family")
        family = model.native_families.get(family_id) if isinstance(family_id, int) else None
        if family is not None and family.body.value == kind and content.get("template") is None:
            return model.effects.get(family.body)
    return None


def compile_content(model: Model, content: Mapping[str, Any], diy_code: int | None = None) -> Compiled:
    """The content as the model runs it, with the mode its start leaves the lamp reporting."""
    intent = _compile(model, content, diy_code)
    if (mode := intents.leaves(model, intent)) is None:
        raise EffectError(f"{model.sku} cannot start {content['kind']} effects")
    return Compiled(intent, content["kind"], mode)


def _compile(model: Model, content: Mapping[str, Any], diy_code: int | None) -> intents.Intent:
    kind = content["kind"]
    uploaded = {
        PAINTED_KIND: EffectKind.PAINTED,
        PALETTE_KIND: EffectKind.PALETTE,
        PALETTE_COMBINED_KIND: EffectKind.PALETTE_COMBINED,
    }.get(kind)
    if uploaded is not None:
        route = model.effects.get(uploaded)
        if route is None:
            raise EffectError(f"{model.sku} cannot run {kind} effects")
        code = _diy_code(model, route, diy_code)
        low = (
            0
            if uploaded is EffectKind.PAINTED
            else (model.palette.basic_speed_min if uploaded is EffectKind.PALETTE else model.palette.combined_speed_min)
            if model.palette is not None
            else 0
        )
        speed = integer(content, "speed", low, route.speed_max)
        if uploaded is EffectKind.PAINTED:
            return _paint(content, model, speed, code)
        return _palette(content, model, speed, code)
    if kind in NATIVE_KINDS:
        return _native(model, content, diy_code)
    if kind == SCENE_BUILTIN_KIND:
        return _scene(model, content, editable=False)
    if kind in {"scene_palette", "scene_layered"}:
        return _scene(model, content, editable=True)
    if kind == MUSIC_KIND:
        return _music(content, model)
    if kind == LAYERED_KIND:
        return _advanced(model, content, diy_code)
    if kind == VIDEO_KIND:
        return _video(content, model)
    if kind == STATIC_RGB_KIND:
        return _static_rgb(content, model)
    raise EffectError(f"{kind} effects cannot be applied by this release")


def _paint(content: Mapping[str, Any], model: Model, speed: int, code: int) -> intents.PaintDiy:
    paint = model.paint
    if paint is None:
        raise EffectError(f"{model.sku} has no paint authoring specification")
    names = {style.key: style.code for style in paint.styles}
    if content.get("effect") not in names:
        raise EffectError(f"unknown painted effect {content.get('effect')!r}")
    level = integer(content, "brightness", 0, PERCENT_MAX)
    segments = content.get("segments")
    capacity = model.lights if paint.addressing == "lights" else model.segments
    if not isinstance(capacity, int) or capacity < 1:
        raise EffectError("painted effects need addressing capacity")
    if not isinstance(segments, Sequence) or len(segments) != capacity:
        raise EffectError(f"painted effects need {capacity} {'lights' if paint.addressing == 'lights' else 'segments'}")
    groups: dict[tuple[int, int, int], list[int]] = {}
    for index, colour in enumerate(segments):
        if colour is not None:
            groups.setdefault(rgb(colour, "painted segment"), []).append(index)
    background = rgb(content.get("background", [0, 0, 0]), "painted background")
    return intents.PaintDiy(
        names[str(content["effect"])],
        speed,
        level,
        background,
        tuple((fill, tuple(indices)) for fill, indices in groups.items()),
        code,
    )


def _palette(content: Mapping[str, Any], model: Model, speed: int, code: int) -> intents.PaletteDiy:
    palette = model.palette
    if palette is None:
        raise EffectError(f"{model.sku} has no palette authoring specification")
    kind = content["kind"]
    raw: Sequence[Any]
    if kind == PALETTE_KIND:
        if "effects" in content:
            raise EffectError("single palette effects do not take an effects list")
        combined, raw = False, (content,)
    elif kind == PALETTE_COMBINED_KIND:
        effects = content.get("effects")
        if not isinstance(effects, Sequence) or isinstance(effects, str):
            raise EffectError("combined palette effects need an effects sequence")
        combined, raw = True, effects
    else:
        raise EffectError("palette content has an unknown kind")
    maximum = 4 if combined else 1
    if not isinstance(raw, Sequence) or not 1 <= len(raw) <= maximum:
        raise EffectError(f"Multi must contain 1 to {maximum} effects")
    families = {family.code: family for family in palette.families}
    pairs = []
    for pair in raw:
        family_code = pair.get("family") if isinstance(pair, Mapping) else None
        family = families.get(family_code) if type(family_code) is int else None
        variant = pair.get("variant") if isinstance(pair, Mapping) else None
        variants = {style.code for style in family.substyles} if family else set()
        if (
            family is None
            or type(variant) is not int
            or variant not in variants
            or (combined and not family.supports_multi)
        ):
            raise EffectError(f"effect {family_code}/{variant} is not in the catalogue")
        pairs.append((family.code, int(variant)))
    colours_raw = content.get("palette")
    palette_min, palette_max = palette.colour_bounds(tuple(pairs))
    if not isinstance(colours_raw, Sequence) or not palette_min <= len(colours_raw) <= palette_max:
        raise EffectError(f"palette must contain {palette_min} to {palette_max} colours")
    colours = tuple(rgb(colour, "palette colour") for colour in colours_raw)
    selected_family = families[pairs[0][0]]
    if combined and any(families[family_code].layout != "standard" for family_code, _variant in pairs):
        raise EffectError("this palette family cannot be combined")
    return intents.PaletteDiy(
        tuple(pairs), speed, colours, combined, code, selected_family.layout, selected_family.tail
    )


def _music(content: Mapping[str, Any], model: Model) -> intents.MusicIntent:
    # Content is compiled before identity is known; any identity's mode names it, and frames use the lamp's own.
    modes = [
        mode
        for resolved in outcomes(model)
        if resolved.music
        for mode in resolved.music.modes
        if mode.slug == content.get("mode")
    ]
    if not modes:
        raise EffectError(f"unknown music mode {content.get('mode')!r}")
    sensitivity_max = max((m.music.sensitivity_max for m in outcomes(model) if m.music is not None), default=0)
    sensitivity = integer(content, "sensitivity", 0, sensitivity_max)
    errors = []
    for mode in modes:
        try:
            return _music_for_mode(content, mode, sensitivity)
        except EffectError as error:
            errors.append(error)
    raise errors[0]


def _music_for_mode(content: Mapping[str, Any], mode: MusicMode, sensitivity: int) -> intents.MusicIntent:
    calm = content.get("calm")
    if calm is not None and not isinstance(calm, bool):
        raise EffectError("calm must be true, false or null")
    if calm is not None and not mode.supports_calm:
        raise EffectError(f"{mode.slug} has no calm style")
    colour = None if content.get("colour") is None else rgb(content.get("colour"), "music colour")
    if colour is not None and "specified" not in mode.colour_modes:
        raise EffectError(f"{mode.slug} has no fixed colour")
    target = content.get("colour_target")
    if target is not None:
        if not isinstance(target, str) or target not in mode.colour_targets:
            raise EffectError(f"{mode.slug} has no colour target {target!r}")
        if colour is None:
            raise EffectError("a music colour target needs a fixed colour")
    palette_raw = content.get("palette")
    palette = None
    if palette_raw is not None:
        if not isinstance(palette_raw, Sequence) or isinstance(palette_raw, (str, bytes)):
            raise EffectError("music palette must be a sequence of colours")
        try:
            check_music_palette(mode, palette_raw)
        except ValueError as error:
            raise EffectError(str(error)) from error
        palette = tuple(rgb(value, "music palette colour") for value in palette_raw)
    parameters = content.get("parameters", {})
    if not isinstance(parameters, Mapping):
        raise EffectError("music parameters must be a mapping")
    try:
        checked = check_music_parameters(mode.slug, mode.parameters, parameters)
    except ValueError as error:
        raise EffectError(str(error)) from error
    return intents.MusicIntent(
        mode.slug,
        sensitivity,
        calm,
        colour,
        palette,
        tuple(checked.items()),
        auto_colour="colour" in content and content["colour"] is None,
        colour_target=target,
        whole_colour=target is None,
    )


def _capture_mode(model: Model, capture: object) -> VideoSubmode | PictureStyle:
    video = model.video
    if video is None or not video.capture_modes:
        raise EffectError(f"{model.sku} has no three-value video capture mode")
    options = video.capture_modes
    if not isinstance(capture, str) or capture not in options:
        raise EffectError(f"{model.sku} does not support video capture mode {capture!r}")
    return options[capture]


def _blank_policy(content: Mapping[str, Any], choices: BlankScreenTimerChoices | None) -> BlankScreenPolicy | None:
    if not any(content.get(key) is not None for key in _BLANK_POLICY):
        return None
    if content.get("blank_screen") is None:
        raise EffectError("a blank-screen policy needs blank_screen")
    detection, low, same = _BLANK_POLICY
    policy = BlankScreenPolicy(
        integer(content, detection, min(_BLANK_DETECTIONS), max(_BLANK_DETECTIONS)),
        integer(content, low, 0, _SECONDS_MAX),
        integer(content, same, 0, _SECONDS_MAX),
    )
    if choices is not None:
        if policy.low_brightness_seconds not in choices.low_brightness:
            raise EffectError(f"{low} is not an offered duration")
        if policy.same_tone_seconds not in choices.same_tone:
            raise EffectError(f"{same} is not an offered duration")
    return policy


def _video(content: Mapping[str, Any], model: Model) -> intents.VideoIntent:
    """A profile's settings; which ones the lamp takes depends on identity, so frames refuse the rest."""
    video = model.video
    if video is None or content.get("mode") not in {mode.slug for mode in video.modes}:
        raise EffectError(f"unknown video mode {content.get('mode')!r}")
    unknown = sorted(key for key in content if key not in _ALLOWED_VIDEO_KEYS and content[key] is not None)
    if unknown:
        raise EffectError(f"{model.sku} has no video setting {', '.join(unknown)}")
    given: dict[str, Any] = {}
    if content.get("full_screen") is not None:
        given["whole_screen"] = _flag(content, "full_screen")
    if (capture := content.get("capture_mode")) is not None:
        selection = _capture_mode(model, capture)
        given["picture_style" if isinstance(selection, PictureStyle) else "submode"] = selection
    if content.get("saturation") is not None:
        given["saturation"] = integer(content, "saturation", 1 if video.fresh_mode else 0, PERCENT_MAX)
    if content.get("sound_effects") is not None:
        given["sound_effects"] = _flag(content, "sound_effects")
    if content.get("sound_effects_softness") is not None:
        softness = (0, PERCENT_MAX - 1) if video.inline_zones else (1, PERCENT_MAX)
        given["softness"] = integer(content, "sound_effects_softness", *softness)
    position = None
    if content.get("white_balance_position") is not None:
        position = integer(
            content,
            "white_balance_position",
            video.white_balance_positions.start,
            video.white_balance_positions.stop - 1,
        )
    zones = None
    if (levels := content.get("relative_brightness")) is not None:
        if not isinstance(levels, Mapping):
            raise EffectError("relative brightness must give a level for each zone")
        if video.inline_zones and any(zone not in video.brightness_zones for zone in levels):
            raise EffectError("relative brightness contains an unknown zone")
        zones = tuple(
            None
            if video.inline_zones and zone not in levels
            else integer(levels, zone, 1 if video.inline_zones else 0, PERCENT_MAX)
            for zone in video.brightness_zones
        )
    blank = None if content.get("blank_screen") is None else _flag(content, "blank_screen")
    policy = _blank_policy(content, video.blank_screen_timer_choices)
    settings: list[intents.VideoSettingIntent] = []
    if position is not None:
        settings.append(intents.WhiteBalance(position))
    if zones is not None:
        if video.inline_zones:
            if len(zones) != len(INLINE_VIDEO_ZONES):
                raise EffectError("inline video needs four zones")
            given["inline_zones"] = (zones[0], zones[1], zones[2], zones[3])
        else:
            settings.append(intents.EdgeBrightness(tuple(level for level in zones if level is not None)))
    if blank is not None:
        settings.append(intents.BlankScreen(blank, policy))
    if content.get("hdr_contrast") is not None:
        settings.append(intents.HdrContrast(integer(content, "hdr_contrast", HDR_POSITIONS.start, HDR_POSITIONS[-1])))
    if content.get("black_border") is not None:
        settings.append(intents.BlackBorder(_flag(content, "black_border")))
    return intents.VideoIntent(content["mode"], **given, settings=tuple(settings))


def _flag(raw: Mapping[str, Any], key: str) -> bool:
    value = raw[key]
    if not isinstance(value, bool):
        raise EffectError(f"{key} must be true or false")
    return value


def _advanced(model: Model, content: Mapping[str, Any], diy_code: int | None) -> intents.LayeredEffect:
    route = model.effects.get(EffectKind.LAYERED)
    if route is None:
        raise EffectError(f"{model.sku} cannot run layered effects")
    content_code = content.get("preset_id")
    preset = next((p for p in model.layered_presets if p.preset_id == content_code), None)
    if content_code is not None and preset is None:
        raise EffectError("layered effects need one of the model's preset identifiers")
    if model.segments < 1 and (model.lights is None or model.lights < 1):
        raise EffectError("advanced effects need light geometry")
    scene_code = None if preset is None else preset.scene_code
    if scene_code is not None:
        code = scene_code
    elif content_code is not None:
        if diy_code not in (None, 0, content_code):
            raise EffectError(f"layered preset {content_code} runs only from code {content_code}")
        code = int(content_code)
    else:
        code = _diy_code(model, route, diy_code)
    layers = grouped.materialise(content, model).get("layers")
    if not isinstance(layers, Sequence) or not layers:
        raise EffectError("advanced effects need layers")
    return intents.LayeredEffect(
        tuple(scenes.layer_from_content(layer) for layer in layers), code, scene_code is not None
    )


def _scene(model: Model, content: Mapping[str, Any], *, editable: bool) -> intents.Scene:
    """A saved scene runs at its saved speed option, with edited payload bytes when the kind is editable."""
    template = content.get("template")
    if model.scenes is None or not isinstance(template, Mapping):
        raise EffectError("a saved scene names its catalogue entry")
    found = _saved_scene(model.scenes.by_name, template)
    if found is None or not model.scenes.accepts(found[1]):
        raise EffectError("the saved scene is not in this lamp's catalogue")
    speed = content.get("speed_index")
    if speed is not None and (not isinstance(speed, int) or not found[1].accepts_speed(speed)):
        raise EffectError("scene speed index is outside its catalogue range")
    return intents.Scene(found[0], speed, scenes.encode(model, content, found[1]) if editable else None)


def _saved_scene(own: Mapping[str, Scene], template: Mapping[str, Any]) -> tuple[str, Scene] | None:
    """The one scene in this lamp's catalogue that a saved item names."""
    ids = (template.get("scene_id"), template.get("effect_id"))
    found = [(key, scene) for key, scene in own.items() if scene.template == ids]
    return found[0] if len(found) == 1 else None


def _native(model: Model, content: Mapping[str, Any], diy_code: int | None) -> intents.NativeEffect:
    template = content.get("template")
    body = native.decode(model, content, scene=template is not None)
    family = int(content["family"])
    scene = template is not None
    kind = None if scene else intents.effect_kind(intents.NativeEffect(body, 0, family))
    route = model.effects.get(kind) if kind is not None else None
    code = 0 if scene else _diy_code(model, route, diy_code)
    speeds: tuple[int, ...] = ()
    speed = content.get("speed_index")
    if speed is not None and (not isinstance(speed, int) or isinstance(speed, bool)):
        raise EffectError("a native scene speed index must be an integer")
    if not scene and speed is not None:
        raise EffectError("a native speed index needs a catalogue scene")
    if scene:
        if diy_code is not None:
            raise EffectError("native scenes do not take a DIY destination")
        if not isinstance(template, Mapping) or model.scenes is None:
            raise EffectError("native scene identity belongs to another catalogue")
        saved = _saved_scene(model.scenes.by_name, template)
        found = None if saved is None else saved[1]
        if found is None or found.native_family != content["family"] or not model.scenes.accepts(found):
            raise EffectError("native scene identity is not in the catalogue")
        code = model.scenes.selector(found)
        if speed is not None:
            index = integer(content, "speed_index", 0, found.speed_options - 1)
            speeds = found.native_speeds[index]
    return intents.NativeEffect(body, code, family, scene, speeds)


def _static_rgb(content: Mapping[str, Any], model: Model) -> intents.SegmentColour:
    if Capability.SEGMENT_RGB not in model.capabilities:
        raise EffectError(f"{model.sku} cannot render static RGB segments")
    segments = content.get("segments")
    if not isinstance(segments, Sequence) or len(segments) != model.segments:
        raise EffectError(f"static RGB needs {model.segments} segments")
    scale = integer(content, "rgb_scale", 0, 100)
    groups: dict[Rgb, list[int]] = {}
    for index, value in enumerate(segments, 1):
        if value is not None:
            channels = rgb(value, "static RGB segment")
            scaled = (
                (channels[0] * scale + 50) // 100,
                (channels[1] * scale + 50) // 100,
                (channels[2] * scale + 50) // 100,
            )
            groups.setdefault(scaled, []).append(index)
    if not groups:
        raise EffectError("static RGB needs at least one segment")
    return intents.SegmentColour(tuple((tuple(indices), colour) for colour, indices in groups.items()))


def _diy_code(
    model: Model,
    route: EffectRoute | None,
    supplied: int | None,
    *,
    fallback: int | None = None,
    caller_required: bool = True,
) -> int:
    if route is None:
        raise EffectError(f"{model.sku} has no upload route for this effect")
    if route.fixed_code is not None:
        if supplied not in (None, 0, route.fixed_code):
            raise EffectError(f"{model.sku} runs this effect only from code {route.fixed_code}")
        return route.fixed_code
    if route.destination_range is not None:
        low, high = route.destination_range
        if supplied is None:
            raise EffectError(f"{model.sku} needs a DIY destination from {low} to {high}")
        if not low <= supplied <= high:
            raise EffectError(f"{model.sku} needs a DIY destination from {low} to {high}")
        return supplied
    code = supplied if supplied is not None else fallback if fallback is not None else route.default_code
    if code is None:
        code = supplied if supplied is not None and caller_required else fallback
    if code is None or isinstance(code, bool) or not 0 <= code <= _DIY_CODE_MAX:
        raise EffectError(f"DIY code must be an integer from 0 to {_DIY_CODE_MAX}")
    return code
