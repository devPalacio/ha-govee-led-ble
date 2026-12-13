"""Intents and their translation into guarded frames through a model's mappings."""

from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, fields, replace
from functools import partial
from typing import Any, Literal, cast

from ..models.catalogue import SceneType
from ..models.music import check_music_palette, check_music_parameters
from ..models.vocab import (
    ACK,
    DISPLAY_SETTING_READS,
    DREAMVIEW_READS,
    HDR_POSITIONS,
    INLINE_VIDEO_ZONES,
    NO_COLOUR,
    BlankScreenPolicy,
    Capability,
    Control,
    EffectKind,
    EffectRoute,
    Evidence,
    InlineVideoState,
    LowBlueLightSpec,
    Model,
    MusicPreset,
    NativeFamily,
    Part,
    PartDialect,
    PictureStyle,
    Read,
    Register,
    Start,
    VideoLayout,
    VideoSetting,
    VideoSettings,
    VideoSubmode,
    WhiteBalanceScale,
    native_body_kind,
    part_mask_bits,
)
from ..protocol.converters import PERCENT_MAX, Rgb
from ..protocol.frame import guard
from ..protocol.transport import Transfer, fragment_a3, fragment_a4
from ..protocol.writers import (
    bulk_status,
    camera_controls,
    compact_music,
    counted_palette_music,
    dreamview,
    dreamview_module,
    effect_bodies,
    native_bodies,
    standard_commands,
    standard_queries,
    video_settings,
)
from ..protocol.writers import (
    power_on as power_setting,
)
from .status import FieldKey


@dataclass(frozen=True)
class Power:
    on: bool


@dataclass(frozen=True)
class Brightness:
    percent: int


@dataclass(frozen=True)
class Colour:
    rgb: Rgb


@dataclass(frozen=True)
class ColourTemp:
    kelvin: int


@dataclass(frozen=True)
class SegmentColour:
    groups: tuple[tuple[tuple[int, ...], Rgb], ...]  # one write per (segments, colour) group


@dataclass(frozen=True)
class SegmentBrightness:
    segments: tuple[int, ...]
    percent: int


@dataclass(frozen=True)
class SegmentColourTemp:
    segments: tuple[int, ...]
    kelvin: int


@dataclass(frozen=True)
class PartPower:
    """Switch one part of the lamp on or off; the lamp's own power is separate."""

    key: str
    on: bool
    mask: int | None = None  # filled from a fresh read while the device lock is held


@dataclass(frozen=True)
class SwapParts:
    """Exchange parts without asserting an absolute orientation."""


@dataclass(frozen=True)
class Query:
    read: Read
    group: int = 0  # segment page, 1-based


@dataclass(frozen=True)
class Scene:
    key: str  # catalogue selector name
    speed: int | None = None  # a speed option the scene offers; None: its default
    body: bytes | None = None  # the user's own version of the scene; None: the catalogue's


@dataclass(frozen=True)
class MusicIntent:
    mode: str
    sensitivity: int | None = None  # None: the model's default
    calm: bool | None = None
    colour: Rgb | None = None
    palette: tuple[Rgb, ...] | None = None
    parameters: tuple[tuple[str, Any], ...] = ()
    auto_colour: bool = False
    power_on: bool = True
    sensitivity_only: bool = False
    colour_target: str | None = None
    whole_colour: bool = False


@dataclass(frozen=True)
class VideoIntent:
    """A setting left None keeps a reported value; inline layouts require a fresh reply, never a default."""

    mode: str
    whole_screen: bool | None = None
    saturation: int | None = None
    sound_effects: bool | None = None
    softness: int | None = None
    brightness: int | None = None
    settings: tuple[VideoSettingIntent, ...] = ()
    submode: VideoSubmode | None = None
    inline_zones: tuple[int | None, int | None, int | None, int | None] | None = None
    picture_style: PictureStyle | None = None


VIDEO_MODE_FIELDS = tuple(f.name for f in fields(VideoSettings))


@dataclass(frozen=True)
class CalibrateWhiteBalance:
    """Start one calibration, not a persistent white-balance setting."""


@dataclass(frozen=True)
class WhiteBalance:
    position: int  # from 1


@dataclass(frozen=True)
class EdgeBrightness:
    levels: tuple[int, ...]  # in the model's edge order


@dataclass(frozen=True)
class BlankScreen:
    enabled: bool
    policy: BlankScreenPolicy | None = None


@dataclass(frozen=True)
class HdrContrast:
    position: int


@dataclass(frozen=True)
class BlackBorder:
    enabled: bool


type VideoSettingIntent = WhiteBalance | EdgeBrightness | BlankScreen | BlackBorder | HdrContrast
DISPLAY_SETTING = "display_setting"
DREAMVIEW_MODULE, DREAMVIEW_SAME_BRIGHTNESS = "dreamview_module", "same_brightness"  # the query and its setting


@dataclass(frozen=True)
class DreamviewSwitch:
    enabled: bool


@dataclass(frozen=True)
class DreamviewSaturation:
    percent: int


@dataclass(frozen=True)
class DreamviewSample:
    area: str  # all, part
    content: str  # game, movie


@dataclass(frozen=True)
class DreamviewSound:
    enabled: bool
    softness: int


@dataclass(frozen=True)
class DreamviewSameBrightness:
    enabled: bool


@dataclass(frozen=True)
class DreamviewMemberBrightness:
    position: int  # 0 is the lamp itself, or the whole group with one brightness; members from 1
    level: int


@dataclass(frozen=True)
class DreamviewMemberConnection:
    member: int  # from 0, in group order
    connected: bool


type DreamviewIntent = (
    DreamviewSwitch
    | DreamviewSaturation
    | DreamviewSample
    | DreamviewSound
    | DreamviewSameBrightness
    | DreamviewMemberBrightness
    | DreamviewMemberConnection
)
_DREAMVIEW_EVIDENCE: dict[type, Read] = {
    DreamviewSwitch: Read.DREAMVIEW,
    DreamviewSaturation: Read.DREAMVIEW_SATURATION,
    DreamviewSample: Read.DREAMVIEW_SAMPLE,
    DreamviewSound: Read.DREAMVIEW_SOUND,
    DreamviewSameBrightness: Read.DREAMVIEW_SAME_BRIGHTNESS,
    DreamviewMemberBrightness: Read.DREAMVIEW_BRIGHTNESS,
    DreamviewMemberConnection: Read.DREAMVIEW_MEMBERS,
}
DREAMVIEW_INTENTS = tuple(_DREAMVIEW_EVIDENCE)


@dataclass(frozen=True)
class SetRegister:
    register: Register
    value: int  # 0 or 1


@dataclass(frozen=True)
class SetLightCount:
    count: int


@dataclass(frozen=True)
class SetLowBlueLight:
    enabled: bool
    level: int | None = None


@dataclass(frozen=True)
class PaintDiy:
    """A painted DIY body: zero-based segment groups sharing one fill, activated by `code`."""

    effect: int
    speed: int
    brightness: int
    background: Rgb
    groups: tuple[tuple[Rgb, tuple[int, ...]], ...]
    code: int


@dataclass(frozen=True)
class PaletteDiy:
    """A palette DIY body: one family and variant, or a combination of them, activated by `code`."""

    pairs: tuple[tuple[int, int], ...]
    speed: int
    palette: tuple[Rgb, ...]
    combined: bool
    code: int
    layout: Literal["standard", "strike"] = "standard"
    tail: tuple[int, ...] = ()


@dataclass(frozen=True)
class LayeredEffect:
    """Authored layers uploaded like a layered scene and activated through scene `code`."""

    layers: tuple[effect_bodies.Layer, ...]
    code: int
    scene: bool = False


@dataclass(frozen=True)
class NativeEffect:
    body: native_bodies.Body
    code: int
    family: int
    scene: bool = False  # the lamp's own scene, started as a scene; else authored content, started as its route says
    speeds: tuple[int, ...] = ()


@dataclass(frozen=True)
class Snapshot:
    """What putting the lamp back writes: the effect it ran, where one request starts it again exactly, else its static
    appearance (a baseline); and the settings it reported, each written back where it has changed since."""

    appearance: Mapping[FieldKey, object] | None
    effect: Scene | MusicIntent | VideoIntent | None = None
    settings: Mapping[FieldKey, object] = field(default_factory=dict)
    exact: bool = True  # False: it ran an effect no request starts again, so its static appearance goes back instead


@dataclass(frozen=True)
class PutBack:
    """Leave whatever runs and put a snapshot back, as one request. Power is never touched."""

    snapshot: Snapshot


type Intent = (
    Power
    | Brightness
    | Colour
    | ColourTemp
    | SegmentColour
    | SegmentBrightness
    | SegmentColourTemp
    | PartPower
    | SwapParts
    | Query
    | Scene
    | MusicIntent
    | VideoIntent
    | CalibrateWhiteBalance
    | WhiteBalance
    | EdgeBrightness
    | BlankScreen
    | BlackBorder
    | HdrContrast
    | SetRegister
    | SetLightCount
    | SetLowBlueLight
    | DreamviewIntent
    | PaintDiy
    | PaletteDiy
    | LayeredEffect
    | NativeEffect
    | PutBack
)
_SETTING_READS = {
    WhiteBalance: Read.WHITE_BALANCE,
    EdgeBrightness: Read.RELATIVE_BRIGHTNESS,
    BlankScreen: Read.BLANK_SCREEN,
    HdrContrast: Read.HDR_CONTRAST,
    BlackBorder: Read.BLACK_BORDER,
}

# The lamp's saved default for the named effect a request runs: the user's own version of it, or None.
type Saved = Callable[[Intent], Intent | None]

CAPABILITIES = {
    Power: Capability.POWER,
    Brightness: Capability.BRIGHTNESS,
    Colour: Capability.RGB,
    ColourTemp: Capability.COLOUR_TEMP,
    SegmentColour: Capability.SEGMENT_RGB,
    SegmentBrightness: Capability.SEGMENT_BRIGHTNESS,
    SegmentColourTemp: Capability.SEGMENT_COLOUR_TEMP,
    Scene: Capability.SCENE,
    MusicIntent: Capability.MUSIC,
    VideoIntent: Capability.VIDEO,
    WhiteBalance: Capability.VIDEO,
    EdgeBrightness: Capability.VIDEO,
    BlankScreen: Capability.VIDEO,
    HdrContrast: Capability.VIDEO,
    BlackBorder: Capability.VIDEO,
}


def capability(intent: Intent) -> Capability | None:
    """The model capability this intent runs through."""
    return Capability.SCENE if isinstance(intent, NativeEffect) and intent.scene else CAPABILITIES.get(type(intent))


def effect_kind(intent: Intent) -> EffectKind | None:
    """The kind of uploaded effect an intent is, if it is one."""
    match intent:
        case NativeEffect(scene=True):
            return None
        case NativeEffect(body):
            return native_body_kind(body)
        case PaintDiy():
            return EffectKind.PAINTED
        case PaletteDiy(combined=combined):
            return EffectKind.PALETTE_COMBINED if combined else EffectKind.PALETTE
        case LayeredEffect():
            return EffectKind.LAYERED
    return None


def leaves(m: Model, intent: Intent) -> tuple[str, int | None] | None:
    """The colour mode and code a request leaves the lamp reporting, where it starts an effect."""
    match intent:
        case SegmentColour():
            return "static", None
        case Scene(key) if m.scenes is not None and (scene := m.scenes.by_name.get(key)) is not None:
            return "scene", m.scenes.selector(scene)
        case MusicIntent(slug) if m.music is not None:
            code = next((mode.code for mode in m.music.modes if mode.slug == slug), None)
            return None if code is None else ("music", code)
        case VideoIntent(slug) if m.video is not None:
            return "video", video_source(m, slug)
        case NativeEffect(scene=True, code=code):
            return "scene", code
    kind = effect_kind(intent)
    route = m.effects.get(kind) if kind is not None else None
    if route is None or not isinstance(intent, PaintDiy | PaletteDiy | LayeredEffect | NativeEffect):
        return None
    return _start_mode(route, intent).value, _start_code(m, route, intent)


def resumed(
    m: Model, mode: object, scene: str | None, reported: Callable[[FieldKey], object]
) -> Scene | MusicIntent | VideoIntent | None:
    """The request that starts what the lamp reports running again, where one names it exactly: a scene sharing its
    selector with others is the one last asked for."""
    match mode:
        case ("scene", int(code)) if m.scenes is not None and Capability.SCENE in m.capabilities:
            axis = m.scenes
            found = axis.by_name.items()
            keys = [key for key, each in found if axis.accepts(each) and axis.selector(each) == code]
            key = scene if scene in keys else keys[0] if len(keys) == 1 else None
            return None if key is None else Scene(key)
        case ("music", int(code)) if m.music is not None and Capability.MUSIC in m.capabilities:
            slug = next((each.slug for each in m.music.modes if each.code == code), None)
            return None if slug is None else MusicIntent(slug)
        case ("video", int(source)) if m.video is not None and Capability.VIDEO in m.capabilities:
            slug = next((each.slug for each in m.video.modes if each.source == source), None)
            if slug is None:
                return None
            return VideoIntent(slug) if m.video.fresh_mode else complete(VideoIntent(slug), reported, model=m)
    return None


def settings(m: Model, reported: Callable[[FieldKey], object]) -> dict[FieldKey, object]:
    """What the lamp reports that putting it back writes again where it changed: its brightness, its registers and
    display settings, and the video mode's own settings."""
    keys = ["brightness", *(read.value for read in m.setting_reads)]
    found: dict[FieldKey, object] = {
        key: value for key in keys if (value := reported(key)) is not None and _written(m, key, value) is not None
    }
    video = (f"video_{name}" for name in VIDEO_MODE_FIELDS) if m.video is not None else ()
    return found | {key: value for key in video if (value := reported(key)) is not None}


def _written(m: Model, key: FieldKey, value: Any) -> Intent | None:
    match key:
        case "brightness":
            return Brightness(value)
        case Read.WHITE_BALANCE.value:
            return WhiteBalance(value)
        case Read.RELATIVE_BRIGHTNESS.value:
            return EdgeBrightness(value)
        case Read.BLANK_SCREEN.value:
            return BlankScreen(*value)
        case Read.HDR_CONTRAST.value if type(value) is int and value in HDR_POSITIONS:
            return HdrContrast(value)
        case Read.BLACK_BORDER.value if isinstance(value, bool):
            return BlackBorder(value)
        case str() if key in Register:
            register = Register(key)
            if isinstance(value, int) and not isinstance(value, bool) and value in m.register_values(register):
                return SetRegister(register, value)
    return None


def put_back(m: Model, snapshot: Snapshot, reported: Callable[[FieldKey], object]) -> list[Intent]:
    """The writes that put a snapshot back: the settings changed since, then the effect it ran or its static
    appearance. A video mode keeps its own settings, so where a preview changed them they are written back too."""
    writes = [
        write
        for key, value in snapshot.settings.items()
        if reported(key) != value and (write := _written(m, key, value)) is not None
    ]
    video: dict[str, Any] = {
        name: snapshot.settings[f"video_{name}"] for name in VIDEO_MODE_FIELDS if f"video_{name}" in snapshot.settings
    }
    running = resumed(m, reported("mode"), None, reported)
    changed = any(reported(f"video_{name}") != value for name, value in video.items())
    if changed and not isinstance(snapshot.effect, VideoIntent) and m.video is not None and m.video.modes:
        previous = (
            replace(running, **video)
            if isinstance(running, VideoIntent)
            else VideoIntent(m.video.modes[0].slug, **video)
        )
        writes.append(previous)
    if snapshot.effect is not None:
        effect = (
            replace(snapshot.effect, power_on=False) if isinstance(snapshot.effect, MusicIntent) else snapshot.effect
        )
        return [*writes, effect]
    if snapshot.appearance is None:
        raise ValueError(f"{m.sku} has nothing to put back")
    return [*writes, *restore(m, snapshot.appearance)]


def restore(m: Model, baseline: Mapping[Any, object]) -> list[Intent]:
    """Intents that write a complete static appearance back, keeping Kelvin intent as Kelvin."""
    if not m.capabilities & {Capability.RGB, Capability.SEGMENT_RGB, Capability.COLOUR_TEMP}:
        raise ValueError(f"{m.sku} with this identity has no static colour to leave an effect with")
    if Capability.SEGMENT_RGB not in m.capabilities and (whole := baseline.get(("colour", 1))) is not None:
        return [ColourTemp(whole) if isinstance(whole, int) else Colour(whole), *_parts(m, baseline)]  # type: ignore[arg-type]
    colours: dict[object, list[int]] = defaultdict(list)
    levels: dict[object, list[int]] = defaultdict(list)
    for key, value in baseline.items():
        if isinstance(key, tuple) and key[0] in ("colour", "level"):
            (colours if key[0] == "colour" else levels)[value].append(key[1])
    out: list[Intent] = []
    if Capability.SEGMENT_COLOUR_TEMP not in m.capabilities and any(isinstance(value, int) for value in colours):
        if len(colours) == 1:  # one Kelvin across the lamp goes back as whole-lamp Kelvin
            out.append(ColourTemp(next(iter(colours))))  # type: ignore[arg-type]
            colours = {}
        else:  # mixed: sections without their own Kelvin take its colour
            mixed: dict[object, list[int]] = defaultdict(list)
            for value, segments in colours.items():
                mixed[m.commands.kelvin(value)[1] if isinstance(value, int) else value] += segments
            colours = mixed
    out += [
        SegmentColourTemp(tuple(segments), value)
        if isinstance(value, int)
        else SegmentColour(((tuple(segments), value),))  # type: ignore[arg-type]
        for value, segments in colours.items()
    ]
    out += [SegmentBrightness(tuple(segments), value) for value, segments in levels.items()]  # type: ignore[arg-type]
    return out + _parts(m, baseline)


def _parts(m: Model, baseline: Mapping[Any, object]) -> list[Intent]:
    """The panel/ring-style part flags the baseline knows, put back as they were."""
    return [
        PartPower(part.key, bool(baseline["part", part.enable]))
        for part in m.parts
        if ("part", part.enable) in baseline
    ]


def also_changed(m: Model, intent: Intent, mode: object) -> list[Read]:
    """What a write may change besides what it names, read back after it: a static write leaves a running effect, a
    lit section may switch the lamp on, and a DreamView member write moves what the members report."""
    found = []
    static = Colour | ColourTemp | SegmentColour | SegmentColourTemp | SegmentBrightness
    if isinstance(intent, static) and isinstance(mode, tuple) and mode[0] != "static":
        found.append(Read.COLOUR_MODE)
    dark = isinstance(intent, SegmentColour) and all(rgb == (0, 0, 0) for _segments, rgb in intent.groups)
    if isinstance(intent, SegmentColour | SegmentColourTemp | SegmentBrightness) and not dark:
        found.append(Read.POWER)
    if isinstance(intent, DreamviewMemberBrightness) and evidence(m, intent) != Read.DREAMVIEW_BRIGHTNESS:
        found.append(Read.DREAMVIEW_BRIGHTNESS)  # the positions are read back, not guessed
    if isinstance(intent, DreamviewMemberConnection):
        found.append(Read.DREAMVIEW_MEMBERS)
    if isinstance(intent, SetLightCount):
        found.extend((Read.POWER, Read.COLOUR_MODE))
        if Read.SEGMENTS not in m.status.bulk or Read.COLOUR_MODE not in m.reads:
            found.append(Read.SEGMENTS)
    return [read for read in found if read in m.reads]


def evidence(m: Model, intent: Intent) -> Evidence | None:
    """What confirms an intent. A video setting is confirmed by the lamp accepting it, as the reference does."""
    if isinstance(intent, DREAMVIEW_INTENTS) and m.dreamview is not None and m.dreamview.max_members is None:
        return _DREAMVIEW_EVIDENCE[type(intent)]
    if isinstance(intent, SetRegister):
        return intent.register.read
    if isinstance(intent, EdgeBrightness) and m.video is not None and m.video.preserve_edge_pair:
        return Read.RELATIVE_BRIGHTNESS
    if isinstance(intent, HdrContrast):
        return Read.HDR_CONTRAST
    if isinstance(intent, BlackBorder):
        return Read.BLACK_BORDER
    if (
        isinstance(intent, WhiteBalance)
        and m.video is not None
        and m.video.white_balance is WhiteBalanceScale.DIRECT_POSITION
    ):
        return Read.WHITE_BALANCE
    if isinstance(intent, SetLightCount):
        return Read.PHYSICAL_IC_COUNT
    if isinstance(intent, PartPower) and m.status.part_dialect is PartDialect.INDEXED:
        return ACK
    if isinstance(intent, PartPower) and Read.PARTS in m.reads:
        return Read.PARTS  # the lamp's fresh part flags, not a bare acknowledgement
    if isinstance(
        intent, (PartPower, SwapParts, WhiteBalance, EdgeBrightness, BlankScreen, SetLowBlueLight, *DREAMVIEW_INTENTS)
    ):
        return ACK
    if isinstance(intent, PutBack):  # the mode reply shows the effect left
        return Read.COLOUR_MODE if Read.COLOUR_MODE in m.reads else None
    cap = capability(intent) or effect_kind(intent)
    return m.evidence(cap) if cap is not None else None


def unsaved(_intent: Intent) -> Intent | None:
    return None


def complete[I: Intent](
    intent: I, reported: Callable[[FieldKey], object], saved: Saved = unsaved, *, model: Model | None = None
) -> I:
    """What a named effect means on this lamp (architecture §4): each setting the request leaves open comes from what
    the lamp last reported, then from the lamp's saved default, else stays open for the catalogue's."""
    match intent:
        case VideoIntent():
            default = saved(intent)
            kept = {}
            for name in VIDEO_MODE_FIELDS:
                if getattr(intent, name) is None:
                    value = reported(f"video_{name}")
                    kept[name] = getattr(default, name, None) if value is None else value
            given = intent.settings
            if not given and isinstance(default, VideoIntent):  # a setting the lamp reports keeps its value
                given = tuple(
                    each
                    for each in default.settings
                    if not isinstance(each, (BlackBorder, HdrContrast))
                    and not (
                        isinstance(each, WhiteBalance)
                        and model is not None
                        and model.video is not None
                        and model.video.white_balance is WhiteBalanceScale.DIRECT_POSITION
                    )
                    and reported(_SETTING_READS[type(each)].value) is None
                )
            settings = tuple(complete(setting, reported, model=model) for setting in given)
            return replace(intent, **kept, settings=settings)  # type: ignore[arg-type]
        case Scene(_key, speed, None) if isinstance(default := saved(intent), Scene):
            return replace(intent, speed=default.speed if speed is None else speed, body=default.body)
        case MusicIntent() if isinstance(default := saved(intent), MusicIntent):
            if intent.colour_target is not None and intent.colour is None:
                raise ValueError("a music colour target needs a fixed colour")
            return replace(
                intent,
                sensitivity=intent.sensitivity if intent.sensitivity is not None else default.sensitivity,
                calm=intent.calm if intent.calm is not None else default.calm,
                colour=(
                    None
                    if intent.auto_colour
                    or (intent.whole_colour and default.colour_target is not None and intent.colour is None)
                    else intent.colour
                    if intent.colour is not None
                    else default.colour
                ),
                colour_target=(
                    None
                    if (intent.auto_colour or intent.whole_colour) and intent.colour_target is None
                    else intent.colour_target
                    if intent.colour_target is not None
                    else default.colour_target
                ),
                palette=intent.palette if intent.palette is not None else default.palette,
                parameters=tuple({**dict(default.parameters), **dict(intent.parameters)}.items()),
            )
        case BlankScreen(_enabled, None) if isinstance(state := reported(Read.BLANK_SCREEN.value), tuple):
            return replace(intent, policy=state[1])
    return intent


def steps(
    m: Model, intent: Intent, reported: Callable[[FieldKey], object], saved: Saved = unsaved
) -> tuple[Intent, ...]:
    """The intents run in turn, each with its own evidence."""
    if isinstance(intent, PutBack):
        writes = put_back(m, intent.snapshot, reported)
        return tuple(
            step for write in writes for step in steps(m, complete(write, reported, saved, model=m), reported, saved)
        )
    if isinstance(intent, VideoIntent) and intent.settings:
        return (replace(intent, settings=()), *intent.settings)
    return (intent,)


def setting_fields(m: Model, intent: Intent) -> dict[FieldKey, object]:
    match intent:
        case VideoIntent():
            return {key: value for setting in intent.settings for key, value in setting_fields(m, setting).items()}
        case WhiteBalance(position):
            return {Read.WHITE_BALANCE.value: position}
        case EdgeBrightness(levels):
            return {Read.RELATIVE_BRIGHTNESS.value: levels}
        case BlankScreen(enabled, policy):
            return {Read.BLANK_SCREEN.value: (enabled, policy or _blank_policy(m))}
        case HdrContrast(position):
            return {Read.HDR_CONTRAST.value: position}
        case BlackBorder(enabled):
            return {Read.BLACK_BORDER.value: enabled}
        case DreamviewMemberBrightness(0, level) if m.dreamview is not None and m.dreamview.max_members is None:
            return {("dreamview_brightness", 0): level}
        case DreamviewSwitch(enabled):
            return {Read.DREAMVIEW.value: enabled}
        case DreamviewSaturation(percent):
            return {Read.DREAMVIEW_SATURATION.value: percent}
        case DreamviewSample(area, content):
            return {Read.DREAMVIEW_SAMPLE.value: (area, content)}
        case DreamviewSound(enabled, softness):
            return {Read.DREAMVIEW_SOUND.value: (enabled, softness)}
        case DreamviewSameBrightness(enabled):
            return {Read.DREAMVIEW_SAME_BRIGHTNESS.value: enabled}
    return {}


def cancel_light_count(m: Model) -> bytes:
    """Build the guarded cancel frame that exits cuttable-strip calibration mode."""
    return guard(m.schema, [m.commands.writers.light_count_cancel()], m.transfers)[0]


def low_blue_light_frame(m: Model, enabled: bool, level: int) -> bytes:
    return guard(m.schema, [standard_commands.set_low_blue_light(enabled, level)], m.transfers)[0]


def frames(m: Model, intent: Intent) -> list[bytes]:
    """Build an intent's frames for a model with its rules applied, refusing anything its schema rejects."""
    cap = capability(intent)
    if cap is not None and cap not in m.capabilities:
        raise ValueError(f"{m.sku} does not support {cap}")
    kind = effect_kind(intent)
    if kind is not None and kind not in m.effects:
        raise ValueError(f"{m.sku} with this identity takes no {kind.replace('_', ' ')} effects")
    return guard(m.schema, _build(m, intent), m.transfers)


def _build(m: Model, intent: Intent) -> list[bytes]:
    cmd = m.commands
    every = tuple(range(1, m.segments + 1))
    write = cmd.writers
    match intent:
        case Power(on):
            return [standard_commands.power(on)]
        case Brightness(percent):
            return [write.brightness(cmd.brightness(percent))]
        case Colour(rgb):
            return [write.static_colour(rgb, 0, (0, 0, 0), cmd.mask(every, m.segments))]
        case ColourTemp(kelvin):
            return [_kelvin(m, every, kelvin)]
        case SegmentColour(groups):
            return [write.static_colour(rgb, 0, (0, 0, 0), cmd.mask(segments, m.segments)) for segments, rgb in groups]
        case SegmentBrightness(segments, percent):
            return [write.static_brightness(percent, cmd.mask(segments, m.segments))]
        case SegmentColourTemp(segments, kelvin):
            return [_kelvin(m, segments, kelvin)]
        case PartPower(key, on, mask):
            return [_part_power(m, key, on, mask)]
        case CalibrateWhiteBalance():
            if not m.calibrate_white_balance:
                raise ValueError(f"{m.sku} with this identity does not support white balance calibration")
            return [video_settings.calibrate_white_balance()]
        case SwapParts():
            return [_swap_parts(m)]
        case Query(read, group):
            return [_query(m, read, group)]
        case Scene(key, speed, body):
            return _scene(m, key, speed, body)
        case MusicIntent():
            return _music_frames(m, intent)
        case VideoIntent():
            return [_video(m, intent)]
        case WhiteBalance() | EdgeBrightness() | BlankScreen() | BlackBorder() | HdrContrast():
            return [_video_setting(m, intent)]
        case SetRegister(register, value):
            if register not in m.registers:
                raise ValueError(f"{m.sku} with this identity has no {register.replace('_', ' ')} setting")
            if isinstance(value, bool) or value not in m.register_values(register):
                raise ValueError(f"{register} does not accept {value}")
            if register is Register.GRADUAL:
                return [write.gradual(value)]
            if register is Register.POWER_ON_BEHAVIOUR and cmd.boolean_power_on:
                return [power_setting.boolean_setting(value)]
            return [_REGISTER_WRITERS[register](value)]
        case SetLightCount(count):
            if Control.LIGHT_COUNT not in m.controls:
                raise ValueError(f"{m.sku} with this identity has no light count setting")
            capacity = m.light_capacity
            if isinstance(count, bool) or capacity is None or not 1 <= count <= capacity:
                raise ValueError(f"light count must be between 1 and {capacity}")
            return write.light_count(count)
        case SetLowBlueLight(enabled, level):
            return [_low_blue_light(m, enabled, level)]
        case _ if isinstance(intent, DREAMVIEW_INTENTS):
            return [_dreamview(m, intent)]
        case NativeEffect():
            return _native(m, intent)
        case PaintDiy() | PaletteDiy() | LayeredEffect():
            return _uploaded(m, intent)
    raise ValueError(f"unknown intent {intent!r}")


def check_retained_edges(m: Model, intent: EdgeBrightness) -> None:
    _require(m, VideoSetting.RELATIVE_BRIGHTNESS)
    assert m.video is not None
    if len(intent.levels) != len(m.video.brightness_zones) or any(
        type(level) is not int or not 1 <= level <= PERCENT_MAX for level in intent.levels
    ):
        raise ValueError("relative brightness needs one percentage per edge")


def retained_edge_frame(m: Model, intent: EdgeBrightness, retained: bytes) -> list[bytes]:
    check_retained_edges(m, intent)
    return guard(m.schema, [video_settings.relative_brightness(intent.levels, retained)], m.transfers)


def _video_setting(m: Model, intent: VideoSettingIntent) -> bytes:
    match intent:
        case WhiteBalance(position):
            assert m.video is not None
            _require(m, VideoSetting.WHITE_BALANCE)
            positions = m.video.white_balance_positions
            if not isinstance(position, int) or isinstance(position, bool) or position not in positions:
                raise ValueError(f"white balance must be a position from {positions.start} to {positions.stop - 1}")
            if isinstance(m.video.white_balance, WhiteBalanceScale):
                return video_settings.white_balance_position(position)
            return video_settings.white_balance(*m.video.white_balance[position - 1])
        case EdgeBrightness(levels):
            assert m.video is not None
            if m.video.inline_zones:
                raise ValueError("inline video brightness requires a fresh mode reply")
            _require(m, VideoSetting.RELATIVE_BRIGHTNESS)
            if len(levels) != len(m.video.brightness_zones):
                raise ValueError(f"relative brightness needs a level for each of {', '.join(m.video.brightness_zones)}")
            if m.video.preserve_edge_pair:
                raise ValueError("relative brightness requires a fresh edge reply")
            return video_settings.relative_brightness(levels)
        case BlankScreen(enabled, policy):
            _require(m, VideoSetting.BLANK_SCREEN)
            policy = policy or _blank_policy(m)
            return video_settings.blank_screen(
                enabled, policy.detection, policy.low_brightness_seconds, policy.same_tone_seconds
            )
        case HdrContrast(position):
            _require(m, VideoSetting.HDR_CONTRAST)
            if type(position) is not int or position not in HDR_POSITIONS:
                raise ValueError("HDR contrast position must be 1 to 4")
            return video_settings.hdr_contrast(position)
        case BlackBorder(enabled):
            _require(m, VideoSetting.BLACK_BORDER)
            if not isinstance(enabled, bool):
                raise ValueError("black border must be true or false")
            return video_settings.black_border(enabled)
    raise ValueError(f"unknown video setting {intent!r}")


def _low_blue_light(m: Model, enabled: bool, level: int | None) -> bytes:
    if Control.LOW_BLUE_LIGHT not in m.controls:
        raise ValueError(f"{m.sku} with this identity has no low-blue-light setting")
    spec = m.control_spec(Control.LOW_BLUE_LIGHT)
    assert isinstance(spec, LowBlueLightSpec)
    if not isinstance(enabled, bool) or (
        level is not None and (type(level) is not int or not spec.minimum <= level <= spec.maximum)
    ):
        raise ValueError("invalid low-blue-light setting")
    return standard_commands.set_low_blue_light(enabled, spec.default_level if level is None else level)


def _music_frames(m: Model, intent: MusicIntent) -> list[bytes]:
    if intent.colour_target is not None and (intent.auto_colour or intent.whole_colour):
        raise ValueError("a music colour target cannot be combined with automatic or whole-light colour")
    mode, value, preset, calm, colour = _music(
        m, intent.mode, intent.sensitivity, intent.calm, intent.colour, intent.palette, dict(intent.parameters)
    )
    assert m.music is not None
    target_mask = _music_colour_target(m, intent.mode, intent.colour_target, colour)
    body_format = m.music.format_for(intent.mode)
    sensitivity_selector = body_format != "standard"
    if target_mask is not None and (intent.sensitivity_only or sensitivity_selector):
        raise ValueError("this music selector cannot target a fixed colour")
    if sensitivity_selector:
        codec = compact_music if body_format == "compact" else counted_palette_music
        selector = codec.selector(mode, value)
        if intent.sensitivity_only:
            return [selector]
        writer = codec.music_body
    else:
        if intent.sensitivity_only:
            if m.music.can_update_sensitivity(intent.mode):
                return [counted_palette_music.selector(mode, value)]
            raise ValueError("this music format has no sensitivity-only selector")
        options = {"mask": target_mask} if target_mask is not None else {}
        selector = m.commands.writers.music_selector(mode, value, calm=calm, colour=colour, **options)
        writer = effect_bodies.music_body
    upload = writer(mode, preset.palette, preset.settings) if preset else []
    return [*([standard_commands.power(True)] if intent.power_on else []), *upload, selector]


def _uploaded(m: Model, intent: PaintDiy | PaletteDiy | LayeredEffect) -> list[bytes]:
    """An uploaded effect through the lamp's route for its kind: its body, then what starts it."""
    match intent:
        case PaintDiy(effect, speed, level, background, groups):
            route = _transferred(m, EffectKind.PAINTED, Transfer.A3)
            return [*effect_bodies.paint_diy(effect, speed, level, background, groups), _start(m, route, intent)]
        case PaletteDiy(pairs, speed, palette, combined, _code, layout, tail):
            route = m.effects[EffectKind.PALETTE_COMBINED if combined else EffectKind.PALETTE]
            if m.palette is None:
                raise ValueError("model has no palette authoring specification")
            minimum, maximum = m.palette.colour_bounds(pairs)
            if not minimum <= len(palette) <= maximum:
                raise ValueError(f"palette must contain {minimum} to {maximum} colours")
            body = _PALETTE_UPLOADS[route.transfer](pairs, speed, palette, combined=combined, layout=layout, tail=tail)
            return [*body, _start(m, route, intent)]
    route = _transferred(m, EffectKind.LAYERED, Transfer.A3)
    geometry = effect_bodies.SceneGeometry(m.lights) if m.geometry.fit_layered and m.lights is not None else None
    return [*effect_bodies.layered_effect(intent.layers, geometry), _start(m, route, intent)]


def combined_query(m: Model, read: Read) -> bool:
    return bool(m.status.bulk) and (
        read in {Read.COLOUR_MODE, Read.BULK_STATUS} or (Read.GRADUAL in m.status.bulk and read in m.status.bulk)
    )


def _query(m: Model, read: Read, group: int) -> bytes:
    if read not in m.reads:
        raise ValueError(f"{m.sku} cannot read {read}")
    if combined_query(m, read):
        return bulk_status.query(r.value for r in m.bulk_domains)
    if read in m.status.bulk:
        return bulk_status.query((read.value,))
    queries = m.status.queries
    if read is Read.PARTS and m.status.part_dialect is PartDialect.INDEXED:
        return standard_queries.query("indexed_parts")
    if read is Read.COLOUR_MODE:
        return queries.colour_mode()
    if read is Read.SEGMENTS:
        return queries.segments(group)
    if read is Read.GRADUAL:
        return queries.gradual()
    if read is Read.POWER_ON_BEHAVIOUR:
        return queries.power_on_behaviour()
    if read in DISPLAY_SETTING_READS:
        if (
            read is Read.WHITE_BALANCE
            and m.video is not None
            and m.video.white_balance is WhiteBalanceScale.DIRECT_POSITION
        ):
            return standard_queries.query(DISPLAY_SETTING, setting="white_balance_position")
        return standard_queries.query(DISPLAY_SETTING, setting=read.value)
    if read in DREAMVIEW_READS and m.dreamview is not None and m.dreamview.module_addressed:
        return dreamview_module.query(read.value.removeprefix("dreamview_") if read is not Read.DREAMVIEW else "switch")
    if read is Read.DREAMVIEW_SAME_BRIGHTNESS:
        return standard_queries.query(DREAMVIEW_MODULE, setting=DREAMVIEW_SAME_BRIGHTNESS)
    return standard_queries.query(read.value, group)


_REGISTER_WRITERS: Mapping[Register, Callable[[int], bytes]] = {
    Register.CONFIGURED_STRINGS: standard_commands.configured_strings,
    Register.CURRENT_LIMIT: standard_commands.current_limit,
    Register.POWER_ON_BEHAVIOUR: power_setting.setting,
    Register.STRIP_DIRECTION: lambda value: camera_controls.control(Register.STRIP_DIRECTION.value, value),
    Register.CAMERA_POSITION: lambda value: camera_controls.control(Register.CAMERA_POSITION.value, value),
}

_PALETTE_UPLOADS = {Transfer.A3: effect_bodies.palette_diy, Transfer.A1: effect_bodies.palette_diy_a1}


def _transferred(m: Model, kind: EffectKind, transfer: Transfer) -> EffectRoute:
    """The lamp's route for a kind whose only writer uses this transfer."""
    route = m.effects[kind]
    if route.transfer is not transfer:
        raise ValueError(f"{kind.replace('_', ' ')} effects have no {route.transfer} writer")
    return route


def _start(m: Model, route: EffectRoute, intent: PaintDiy | PaletteDiy | LayeredEffect | NativeEffect) -> bytes:
    code = _start_code(m, route, intent)
    return (
        standard_commands.diy_selector(code)
        if _start_mode(route, intent) is Start.DIY
        else standard_commands.scene_selector(code)
    )


def _start_mode(route: EffectRoute, intent: PaintDiy | PaletteDiy | LayeredEffect | NativeEffect) -> Start:
    return Start.SCENE if isinstance(intent, LayeredEffect) and intent.scene else route.start


def _start_code(m: Model, route: EffectRoute, intent: PaintDiy | PaletteDiy | LayeredEffect | NativeEffect) -> int:
    """The route's fixed code, else the one selector a lamp runs every uploaded layered scene through, else its own."""
    if isinstance(intent, LayeredEffect) and intent.scene:
        return intent.code
    if route.fixed_code is not None:
        return route.fixed_code
    selectors = m.scenes.type_selectors if m.scenes is not None and isinstance(intent, LayeredEffect) else {}
    return selectors.get(SceneType.LAYERED, intent.code)


def lamp_part(m: Model, key: str) -> Part:
    found = next((part for part in m.parts if part.key == key), None)
    if found is None:
        raise ValueError(f"{m.sku} with this identity has no part {key}")
    return found


def kelvin_segments(m: Model, segments: tuple[int, ...]) -> tuple[int, ...]:
    """Whole bars are selected when this lamp reports one Kelvin value per bar."""
    m.commands.mask(segments, m.segments)
    if not m.status.kelvin_bars:
        return segments
    selected = set(segments)
    return tuple(segment for bar in m.status.kelvin_bars if selected.intersection(bar) for segment in bar)


def _part_power(m: Model, key: str, on: bool, mask: int | None) -> bytes:
    part = lamp_part(m, key)
    writer = m.commands.writers.part_mask
    if writer is None:
        return m.commands.writers.part_enable(part.enable, on)
    bits = part_mask_bits(m.parts)
    if mask is None or mask & ~bits or bool(mask & (1 << part.enable)) != on:
        raise ValueError("a combined part write needs a fresh complete mask")
    return writer(mask)


def _swap_parts(m: Model) -> bytes:
    if (writer := m.commands.writers.swap_parts) is None:
        raise ValueError(f"{m.sku} cannot swap parts")
    return writer()


def _kelvin(m: Model, segments: tuple[int, ...], kelvin: int) -> bytes:
    value, preview = m.commands.kelvin(kelvin)
    mask = m.commands.mask(kelvin_segments(m, segments), m.segments)
    return m.commands.writers.static_colour(m.commands.kelvin_direct_rgb, value, preview, mask)


def _scene(m: Model, key: str, speed_option: int | None = None, body: bytes | None = None) -> list[bytes]:
    assert m.scenes is not None
    scene = m.scenes.by_name.get(key)
    if scene is None:
        raise ValueError(f"{m.sku} has no scene {key!r}")
    if not m.scenes.accepts(scene):
        raise ValueError(f"{m.sku} scene {key!r} needs a scene format this lamp lacks")
    upload: list[bytes] = []
    param = b"" if m.scenes.by_selector(scene) else (body or scene.param)
    if speed_option is not None and not scene.accepts_speed(speed_option):
        raise ValueError(f"{m.sku} scene {key!r} has no speed option {speed_option}")
    speed = scene.speed_default if speed_option is None else speed_option
    if param and scene.scene_type is SceneType.LAYERED:
        layer_speed = None if body is not None and speed_option is None else speed
        upload = effect_bodies.layered_scene(param, scene.speed_pages, layer_speed)
    elif param and scene.scene_type is SceneType.NATIVE:
        if scene.speed_range is not None and speed_option is not None:
            param = native_bodies.matrix_speed(param, speed_option)
        elif scene.native_speeds and speed is not None:
            param = native_bodies.layer_speeds(param, scene.native_speeds[speed])
        if m.scenes.native_upload is not None:
            upload = m.scenes.native_upload(param)
        else:
            family = m.native_families.get(scene.native_family) if scene.native_family is not None else None
            if family is None or family.body is EffectKind.SIZED_PALETTE:
                raise ValueError("native scene has no family route on this identity")
            upload = _native_upload(family, param)
    elif param and scene.scene_type is SceneType.PALETTE:
        upload = effect_bodies.palette_scene(param)
    elif param and scene.scene_type is SceneType.GRAFFITI:
        upload = effect_bodies.graffiti_scene(param)
    elif param:
        raise ValueError(f"scene type {scene.scene_type} has no writer")
    return [*upload, standard_commands.scene_selector(m.scenes.selector(scene))]


def _dreamview(m: Model, intent: Intent) -> bytes:
    if m.dreamview is None or not m.dreamview.enabled:
        raise ValueError(f"{m.sku} with this identity has no DreamView")
    module = m.dreamview.module_addressed
    match intent:
        case DreamviewSwitch(enabled):
            return (dreamview_module.switch if module else dreamview.switch)(enabled)
        case DreamviewSaturation(percent):
            _percent(percent, "saturation")
            return (dreamview_module.saturation if module else dreamview.saturation)(percent)
        case DreamviewSample(area, content):
            return (dreamview_module.sample if module else dreamview.sample)(area, content)
        case DreamviewSound(enabled, softness):
            _percent(softness, "softness")
            return (dreamview_module.sound if module else dreamview.sound)(enabled, softness)
        case DreamviewSameBrightness(enabled):
            if not m.dreamview.same_brightness:
                raise ValueError(f"{m.sku} with this identity has no single DreamView brightness")
            return dreamview.same_brightness(enabled)
        case DreamviewMemberBrightness(position, level):
            _percent(level, "brightness")
            if m.dreamview.max_members is None:
                if position != 0:
                    raise ValueError("no evidenced DreamView member at this position")
            elif not 0 <= position <= m.dreamview.max_members:
                raise ValueError(f"position must be 0 for the lamp or 1 to {m.dreamview.max_members} for a member")
            return (dreamview_module.member_brightness if module else dreamview.member_brightness)(position, level)
        case DreamviewMemberConnection(member, connected):
            if m.dreamview.max_members is None:
                raise ValueError("no evidenced DreamView member at this index")
            if not 0 <= member < m.dreamview.max_members:
                raise ValueError(f"member must be from 0 to {m.dreamview.max_members - 1}")
            return (dreamview_module.member_connection if module else dreamview.member_connection)(member, connected)
    raise ValueError(f"not a DreamView intent: {intent}")


def _percent(value: int, name: str) -> None:
    if not 0 <= value <= PERCENT_MAX:
        raise ValueError(f"{name} must be from 0 to {PERCENT_MAX}")


def video_source(m: Model, slug: str) -> int:
    mode = next((mode for mode in m.video.modes if mode.slug == slug), None) if m.video is not None else None
    if mode is None:
        raise ValueError(f"{m.sku} has no video mode {slug}")
    return mode.source


def _require(m: Model, setting: VideoSetting) -> None:
    if setting not in m.video_settings:
        raise ValueError(f"{m.sku} with this firmware does not support video {setting}")


def _blank_policy(m: Model) -> BlankScreenPolicy:
    assert m.video is not None and m.video.blank_screen is not None
    return m.video.blank_screen


def _video(m: Model, intent: VideoIntent) -> bytes:
    assert m.video is not None
    if m.video.fresh_mode:
        raise ValueError("this video layout requires a fresh mode reply")
    if intent.submode is not None or intent.inline_zones is not None or intent.picture_style is not None:
        raise ValueError("this video layout does not support inline settings")
    defaults = m.video.defaults
    settings = replace(
        defaults, **{name: value for name in VIDEO_MODE_FIELDS if (value := getattr(intent, name)) is not None}
    )
    if settings.sound_effects:  # off is what a lamp without them does
        _require(m, VideoSetting.SOUND_EFFECTS)
    return standard_commands.video_selector(
        video_source(m, intent.mode),
        whole_screen=settings.whole_screen,
        saturation=settings.saturation,
        sound_effects=settings.sound_effects,
        softness=settings.softness,
        brightness=settings.brightness,
    )


PICTURE_PARAMETERS = ("saturation", "sound_effects", "softness")


@dataclass(frozen=True)
class PictureSettings:
    capture: bool | PictureStyle
    saturation: int
    sound_effects: bool
    softness: int


def check_video(m: Model, intent: VideoIntent) -> tuple[VideoSettingIntent, ...]:
    """Validate supplied fresh-layout fields, without filling omissions or constructing a frame."""
    if m.video is None or not m.video.fresh_mode or Capability.VIDEO not in m.capabilities:
        raise ValueError(f"{m.sku} does not support fresh-layout video")
    if Read.COLOUR_MODE not in m.reads or video_source(m, intent.mode) not in (0, 1):
        raise ValueError("fresh-layout video needs a mode read and a supported picture source")
    if intent.brightness is not None:
        raise ValueError("this video layout has no whole-strip brightness field")
    for name in ("whole_screen", "sound_effects"):
        if (value := getattr(intent, name)) is not None and type(value) is not bool:
            raise ValueError(f"video {name} must be Boolean")
    for name, low, high in (
        ("saturation", 1, PERCENT_MAX),
        ("softness", 0 if m.video.inline_zones else 1, 99 if m.video.inline_zones else PERCENT_MAX),
    ):
        if (value := getattr(intent, name)) is not None and (type(value) is not int or not low <= value <= high):
            raise ValueError(f"video {name} must be between {low} and {high}")
    if intent.sound_effects:
        _require(m, VideoSetting.SOUND_EFFECTS)
    if m.video.layout is VideoLayout.FOUR_STYLE:
        if intent.whole_screen is not None:
            raise ValueError("four-style video does not support Boolean capture area")
        if intent.picture_style is not None and not isinstance(intent.picture_style, PictureStyle):
            raise ValueError("invalid picture style")
    elif intent.picture_style is not None:
        raise ValueError("this video layout does not support picture style")
    if m.video.inline_zones:
        return _check_inline_video(m, intent)
    if m.video.layout is VideoLayout.STANDARD:
        raise ValueError(f"{m.sku} does not support picture/capture video")
    if intent.submode is not None or intent.inline_zones is not None:
        raise ValueError("picture/capture video has no brightness or inline-zone field")
    return intent.settings


def _check_inline_video(m: Model, intent: VideoIntent) -> tuple[VideoSettingIntent, ...]:
    assert m.video is not None
    if m.video.brightness_zones != INLINE_VIDEO_ZONES:
        raise ValueError("inline video must identify its four zones in wire order")
    if intent.submode is not None and not isinstance(intent.submode, VideoSubmode):
        raise ValueError("invalid video submode")
    if intent.whole_screen is not None and (m.video.three_submodes or intent.submode is not None):
        raise ValueError("Boolean capture area is not valid for this video layout")
    if intent.submode is VideoSubmode.TWO and not m.video.three_submodes:
        raise ValueError("this identity does not support the third video submode")
    zones: tuple[int | None, ...] | None = intent.inline_zones
    remaining = []
    for setting in intent.settings:
        if isinstance(setting, EdgeBrightness):
            if zones is not None or len(setting.levels) != len(INLINE_VIDEO_ZONES):
                raise ValueError("inline video needs one value for each of four zones")
            zones = setting.levels
        else:
            remaining.append(setting)
    if zones is not None:
        _require(m, VideoSetting.RELATIVE_BRIGHTNESS)
        if len(zones) != len(INLINE_VIDEO_ZONES):
            raise ValueError("inline video needs four zone positions")
        if any(value is not None and (type(value) is not int or not 1 <= value <= PERCENT_MAX) for value in zones):
            raise ValueError("inline video zone levels must be between 1 and 100")
    return tuple(remaining)


def picture_video_settings(
    capture: object, saturation: object, sound_effects: object, softness: object
) -> PictureSettings | None:
    if not isinstance(capture, (bool, PictureStyle)) or type(sound_effects) is not bool:
        return None
    if type(saturation) is not int or type(softness) is not int:
        return None
    if not 1 <= saturation <= PERCENT_MAX or not 1 <= softness <= PERCENT_MAX:
        return None
    return PictureSettings(capture, saturation, sound_effects, softness)


def picture_capture_video(
    m: Model, intent: VideoIntent, observed: PictureSettings | None
) -> tuple[PictureSettings, list[bytes], tuple[VideoSettingIntent, ...]]:
    remaining = check_video(m, intent)
    assert m.video is not None
    if m.video.inline_zones:
        raise ValueError(f"{m.sku} does not support picture/capture video")
    values = {
        name: getattr(intent, name) if getattr(intent, name) is not None else getattr(observed, name, None)
        for name in PICTURE_PARAMETERS
    }
    capture = getattr(intent, m.video.picture_field)
    if capture is None and observed is not None:
        capture = observed.capture
    if capture is None or any(value is None for value in values.values()):
        raise ValueError("partial video settings need a fresh usable current mode")
    target = picture_video_settings(capture, **values)
    if target is None:
        raise ValueError(
            "video needs a supported capture setting, Boolean sound and saturation/softness between 1 and 100"
        )
    if target.sound_effects:
        _require(m, VideoSetting.SOUND_EFFECTS)
    source = video_source(m, intent.mode)
    selector = (
        partial(standard_commands.four_style_video_selector, source, picture_style=target.capture)
        if isinstance(target.capture, PictureStyle)
        else partial(standard_commands.picture_capture_video_selector, source, whole_screen=target.capture)
    )
    frame = selector(saturation=target.saturation, sound_effects=target.sound_effects, softness=target.softness)
    return target, guard(m.schema, [frame], m.transfers), remaining


def inline_video(
    m: Model, intent: VideoIntent, observed: InlineVideoState | None
) -> tuple[InlineVideoState, list[bytes], tuple[VideoSettingIntent, ...]]:
    """Merge into observed inline state, or build a complete explicit request without remembered state."""
    remaining = check_video(m, intent)
    assert m.video is not None
    if not m.video.inline_zones:
        raise ValueError(f"{m.sku} does not support inline video")
    requested_zones: tuple[int | None, ...] | None = intent.inline_zones
    if requested_zones is None:
        requested_zones = next(
            (setting.levels for setting in intent.settings if isinstance(setting, EdgeBrightness)), None
        )
    submode: VideoSubmode | None
    if intent.whole_screen is not None:
        submode = VideoSubmode(int(intent.whole_screen))
    else:
        submode = intent.submode if intent.submode is not None else observed.submode if observed is not None else None
    if observed is None:
        if (
            submode is None
            or intent.saturation is None
            or intent.sound_effects is None
            or intent.softness is None
            or requested_zones is None
            or any(value is None for value in requested_zones)
        ):
            raise ValueError("inline video needs a fresh complete video reply for partial settings")
        observed = InlineVideoState(
            submode,
            video_source(m, intent.mode),
            intent.saturation,
            intent.sound_effects,
            intent.softness,
            cast(tuple[int, int, int, int], requested_zones),
        )
    assert submode is not None
    if requested_zones is not None:
        zones = tuple(
            old if value is None else value for old, value in zip(observed.zones, requested_zones, strict=True)
        )
    else:
        zones = observed.zones
    target = replace(
        observed,
        source=video_source(m, intent.mode),
        submode=submode,
        saturation=observed.saturation if intent.saturation is None else intent.saturation,
        sound_effects=observed.sound_effects if intent.sound_effects is None else intent.sound_effects,
        softness=observed.softness if intent.softness is None else intent.softness,
        zones=(zones[0], zones[1], zones[2], zones[3]),
    )
    if target.sound_effects:
        _require(m, VideoSetting.SOUND_EFFECTS)
    frame = standard_commands.inline_zone_video_selector(
        target.source,
        submode=target.submode,
        saturation=target.saturation,
        sound_effects=target.sound_effects,
        softness=target.softness,
        zones=target.zones,
    )
    return target, guard(m.schema, [frame], m.transfers), remaining


def _music_colour_target(m: Model, slug: str, target: str | None, colour: Rgb | None) -> int | None:
    if target is None:
        return None
    assert m.music is not None
    mode = next((mode for mode in m.music.modes if mode.slug == slug), None)
    if mode is None or target not in mode.colour_targets:
        raise ValueError(f"{m.sku} music mode {slug} has no colour target {target!r}")
    if colour is None:
        raise ValueError("a music colour target needs a fixed colour")
    return mode.colour_targets[target]


def _music(
    m: Model,
    slug: str,
    sensitivity: int | None,
    calm: bool | None,
    colour: Rgb | None,
    palette: tuple[Rgb, ...] | None,
    parameters: Mapping[str, Any],
) -> tuple[int, int, MusicPreset | None, bool, Rgb | None]:
    """The mode's code, the sensitivity to send and its preset."""
    assert m.music is not None
    mode = next((mode for mode in m.music.modes if mode.slug == slug), None)
    if mode is None:
        raise ValueError(f"{m.sku} does not support music mode {slug}")
    if sensitivity is None:
        sensitivity = m.music.sensitivity
    if sensitivity < 0:
        raise ValueError("music sensitivity is outside model limits")
    if calm is not None and not mode.supports_calm:
        raise ValueError(f"music mode {slug} has no calm style")
    body_format = m.music.format_for(slug)
    if calm is not None and body_format != "standard":
        raise ValueError("music styles must use mode parameters")
    if colour is not None and "specified" not in mode.colour_modes:
        raise ValueError(f"music mode {slug} has no fixed colour")
    if palette is not None:
        check_music_palette(mode, palette)
    checked = check_music_parameters(slug, mode.parameters, parameters)
    preset = mode.preset
    if slug == "day_and_night" and m.music.rgbic.positional_day_and_night:
        # The first two editor positions feed speed and fade; neither piece count nor the fade picker is written.
        speed = mode.parameters["speed"]
        pieces = checked.get("segment_count", mode.parameters["segment_count"].default)
        assert isinstance(pieces, int)
        checked = {
            "speed": min(speed.maximum, max(speed.minimum, pieces)),
            "gradient": checked.get("speed", speed.default) == 1,
        }
    changed_parameters = {
        name: value
        for name, value in checked.items()
        if body_format == "counted_palette"
        or preset is None
        or value != _preset_parameter(name, preset.settings, mode.parameters[name].default)
    }
    changed_palette = palette if palette != (preset.palette if preset is not None else None) else None
    if preset is not None and (calm is not None or changed_palette is not None or changed_parameters):
        if body_format != "standard":
            settings = dict(preset.settings)
            for name, value in changed_parameters.items():
                spec = mode.parameters[name]
                if spec.kind == "select":
                    if len(spec.wire_values) != len(spec.options):
                        raise ValueError(f"music parameter {name} has no wire values")
                    settings[name] = spec.wire_values[spec.options.index(value)]
                else:
                    settings[name] = int(value) if isinstance(value, bool) else value
            preset = MusicPreset(changed_palette if changed_palette is not None else preset.palette, settings)
        else:
            preset = _edited_music_preset(
                mode.slug,
                preset,
                calm,
                changed_palette,
                changed_parameters,
                m.lights,
                m.music.rgbic.scaled_piano,
                m.music.rgbic.zero_fountain_pieces,
            )
    # A lamp whose scale stops short of 100 runs a higher request at its top.
    return mode.code, min(sensitivity, m.music.sensitivity_max), preset, calm is True, colour


_RGBIC_LONG_STRIP_LIGHTS = 30


def _preset_parameter(name: str, settings: Mapping[str, int | str | Rgb], default: object) -> object:
    if name == "relative_brightness" and "rel_brightness" in settings:
        return settings["rel_brightness"]
    if name == "segment_count" and "piece_count" in settings:
        return settings["piece_count"]
    if name == "direction" and isinstance(point := settings.get("start_point"), int):
        return ("clockwise", "two_way", "counterclockwise")[point]
    if name == "start_point" and isinstance(point := settings.get("start_point"), int):
        return ("up", "out", "down")[point]
    if name == "background" and "background" in settings:
        return None if settings["background"] == NO_COLOUR else settings["background"]
    if name == "gradient" and "gradient" in settings:
        return bool(settings["gradient"])
    return settings.get(name, default)


def _edited_music_preset(
    slug: str,
    preset: MusicPreset,
    calm: bool | None,
    palette: tuple[Rgb, ...] | None,
    parameters: Mapping[str, Any],
    lights: int | None,
    preserve_piano_speed: bool,
    zero_fountain_pieces: bool,
) -> MusicPreset:
    settings = dict(preset.settings)
    values = dict(parameters)
    settings |= {name: value for name, value in values.items() if name != "direction"}
    long = (lights or 0) >= _RGBIC_LONG_STRIP_LIGHTS
    if slug == "bloom":
        if calm is not None:
            settings |= {"no_rhythm_speed": 10, "rhythm_speed": 20 if calm else 80}
    elif slug == "shiny":
        if calm is not None:
            minimum, maximum = (20, 70) if calm else (5, 100)
            settings |= {"minimum_brightness": minimum, "maximum_brightness": maximum, "speed": 10}
    elif slug == "separation":
        if "gradient" in values:
            gradient = bool(settings["gradient"])
            settings["speed"] = (98 if gradient else 99) if long else (94 if gradient else 97)
    elif slug == "hopping":
        if "background" in values:
            settings["background"] = NO_COLOUR if values["background"] is None else values["background"]
        if "relative_brightness" in values:
            settings["rel_brightness"] = settings.pop("relative_brightness")
    elif slug == "piano_keys":
        if {"off_minimum", "key_count"} & values.keys():
            if lights is not None and "off_minimum" not in values:
                if not preserve_piano_speed:
                    settings["speed"] = 35 if lights > _RGBIC_LONG_STRIP_LIGHTS else 10
                settings["off_minimum"] = 1 if long else max(1, (lights + 3) // 4)
            settings["off_maximum"] = max(
                _music_number(settings, "off_minimum"),
                _music_number(settings, "key_count") // 2,
            )
    elif slug == "fountain":
        if (direction := values.get("direction")) is not None:
            if not isinstance(direction, str):
                raise ValueError("music direction must be a string")
            start = {"clockwise": 0, "counterclockwise": 2, "two_way": 1}[direction]
            two = start == 1
            count = lights or 1
            settings["start_point"] = start
            settings["piece_len"] = (2 if two else 3) if long else 1
            settings["piece_num"] = max(
                int(not zero_fountain_pieces),
                ((count + 9) // 10 if two else (count * 8 + 49) // 50) if long else (count // 4 if two else count // 3),
            )
            if lights is not None:
                settings["speed"] = 85 if long else 80
    elif slug == "day_and_night":
        settings["piece_count"] = settings.pop("segment_count", settings["piece_count"])
    return MusicPreset(palette or preset.palette, settings)


def _music_number(settings: Mapping[str, int | str | Rgb], key: str) -> int:
    value = settings[key]
    if not isinstance(value, int):
        raise ValueError(f"music parameter {key} must be an integer")
    return value


def _native(m: Model, intent: NativeEffect) -> list[bytes]:
    family = m.native_families.get(intent.family)
    if family is None:
        raise ValueError(f"{m.sku} with this identity has no native family {intent.family}")
    if native_body_kind(intent.body) is not family.body:
        raise ValueError("native body does not match its family")
    if isinstance(intent.body, native_bodies.SizedPaletteBody):
        body = intent.body
        if intent.scene or intent.speeds:
            raise ValueError("sized palette families take only authored content")
        if not any(
            variant.variant == body.variant and len(body.palette) >= variant.palette_min for variant in family.variants
        ):
            raise ValueError("sized palette body is outside the family's variant bounds")
    if intent.scene:
        route = EffectRoute(family.transfer, Start.SCENE)
    elif (authored := m.effects.get(family.body)) is not None:
        route = authored
    else:
        raise ValueError(f"{m.sku} with this identity takes no authored content of family {intent.family}")
    encoded = native_bodies.encode(intent.body)
    if intent.speeds:
        encoded = native_bodies.layer_speeds(encoded, intent.speeds)
    return [*_native_upload(family, encoded), _start(m, route, intent)]


def _native_upload(family: NativeFamily, body: bytes) -> list[bytes]:
    if family.transfer is Transfer.A3:
        return fragment_a3(family.subtype, body)
    if family.transfer is Transfer.A4:
        return fragment_a4(family.subtype, body)
    raise ValueError("native body has no writer for this transfer")
