"""Shared vocabulary for model files. Data shapes only; a typo fails at import."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import KW_ONLY, dataclass, field, replace
from enum import IntEnum, StrEnum
from functools import partial
from types import MappingProxyType
from typing import Literal, NamedTuple

from ..protocol.advertisement import ProtocolId
from ..protocol.converters import (
    KELVIN_DIRECT_RGB,
    BrightnessRegister,
    KelvinRange,
    brightness_percent,
    segment_mask_lsb,
    segment_mask_pair,
)
from ..protocol.transport import Transfer
from ..protocol.writers import (
    early_commands,
    native_bodies,
    paired_colour,
    parts,
    standard_commands,
    standard_queries,
    video_settings,
    whole_colour,
)
from ..protocol.writers import light_count as _light_count
from ..protocol.writers.early_whole_colour import static_colour as FLAGGED_WHOLE_COLOUR  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.effect_bodies import matrix_scene as MATRIX_SCENE  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.masked_colour import static_colour as MASKED_COLOUR  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.masked_music import music_selector as MASKED_MUSIC  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.plain_music import music_selector as PLAIN_MUSIC  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.preview_direct_colour_14 import static_colour as PREVIEW_DIRECT_COLOUR_14  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.single_palette_diy import SIZED_PALETTE_MAX, SIZED_VARIANT_MAX, SizedVariant
from ..protocol.writers.whole_colour import companion_static_colour as COMPANION_WHOLE_COLOUR  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.whole_music import music_selector as WHOLE_MUSIC  # noqa: N812 - model data names the selected callable.
from ..protocol.writers.whole_music import single_music_selector as SINGLE_WHOLE_MUSIC  # noqa: N812 - model data names the selected callable.
from .authoring import (
    PALETTE_BLINKING,
    PALETTE_CHASE,
    PALETTE_FADE,
    PALETTE_FLOW,
    PALETTE_JUMPING,
    PALETTE_MARQUEE,
    PALETTE_MUSIC,
    PALETTE_STREAM,
    PHYSICAL_IC_PAINT,
    STANDARD_PAINT,
    STANDARD_PALETTE,
    STRIP_NON_MUSIC_FAMILIES,
    WHOLE_BASIC_FAMILIES,
    WHOLE_LIGHT_PALETTE,
    PaintSpec,
    PaletteFamily,
    PaletteSpec,
    PaletteSubstyle,
)
from .catalogue import Scene, SceneType, scenes
from .geometry import ConfiguredStrings, Geometry, Recipe, SectionLayout
from .layer_patterns import bloom_layers, meteor_layers, shower_layers, stack_layers
from .layered_presets import (
    DEFAULT_BLANK_LAYER,
    LayeredAreaSpec,
    LayeredBrightnessBlock,
    LayeredDistributionSpec,
    LayeredLayerSpec,
    LayeredMovementSpec,
    LayeredPreset,
    LayeredSelectionSpec,
    rgbic_layered_presets,
)
from .layered_presets import _brightness as brightness_block
from .layered_presets import _layer as preset_layer
from .music import (
    BLUE,
    CYAN,
    GRAFFITI_MUSIC_MODE,
    GREEN,
    MUSIC_PALETTE,
    NO_COLOUR,
    ORANGE,
    RED,
    RGBIC_SLUGS,
    SPRAWL_MUSIC_MODE,
    STANDARD_MUSIC_MODES,
    VIOLET,
    YELLOW,
    Music,
    MusicMode,
    MusicModeOverride,
    MusicParameterSpec,
    MusicPreset,
    Rgb,
    RgbicMusicOptions,
    rgbic_music,
)
from .rules import (
    Case,
    IdentityValue,
    Rule,
    Seen,
    When,
    _given,
    any_identity,
    build,
    facet,
    outcomes,
    raw_outcomes,
    required,
)
from .versions import Version, parse

NATIVE_BODIES = native_bodies
NATIVE_BODY_SUBTYPE = native_bodies.SUBTYPE
PAIRED_MUSIC = paired_colour.music
COMBINED_PARTS = parts.combined
SWAP_PARTS = parts.swap
WHOLE_COLOUR = whole_colour.static_colour
PICKER_WHOLE_COLOUR = whole_colour.picker_static_colour
EARLY_COMMANDS = early_commands
PAIRED_COLOUR = paired_colour
PART_COMMANDS = parts
MUSIC_SELECTOR_0F = standard_commands.music_selector_0f
MUSIC_SELECTOR_DYNAMIC_RHYTHM = partial(standard_commands.music_selector, dynamic_rhythm=True)
COLOUR_MODE_1 = standard_queries.colour_mode_1
COLOUR_SEGMENTS = standard_queries.colour_segments
EARLY_GRADUAL_QUERY = standard_queries.gradual_early
POWER_ON_QUERY_2 = standard_queries.power_on_behaviour_2


@dataclass(frozen=True)
class NativePreset:
    preset_id: int
    name: str
    family: int
    body: native_bodies.Body


class Capability(StrEnum):
    POWER = "power"
    BRIGHTNESS = "brightness"
    RGB = "rgb"
    COLOUR_TEMP = "colour_temp"
    SEGMENT_RGB = "segment_rgb"
    SEGMENT_BRIGHTNESS = "segment_brightness"
    SEGMENT_COLOUR_TEMP = "segment_colour_temp"
    SCENE = "scene"
    MUSIC = "music"
    VIDEO = "video"  # the lamp follows a screen through its camera


class EffectKind(StrEnum):
    """An effect the lamp takes as an upload."""

    NATIVE_DIY = "native_diy"
    NATIVE_PAINT = "native_paint"
    ACCUMULATION = "accumulation"
    SIZED_PALETTE = "sized_palette"
    PAINTED = "painted"  # a colour for each segment
    PALETTE = "palette"  # one palette DIY effect
    PALETTE_COMBINED = "palette_combined"  # several palette DIY effects at once
    LAYERED = "layered"  # authored layers


class Start(StrEnum):
    """The selector that starts an uploaded effect; values are the colour mode the lamp then reports."""

    DIY = "diy"
    SCENE = "scene"


@dataclass(frozen=True)
class EffectRoute:
    """How a lamp takes one kind of uploaded effect: the transfer its body travels in, and what starts it."""

    transfer: Transfer
    start: Start
    speed_max: int = field(default=100, kw_only=True)
    default_code: int | None = field(default=None, kw_only=True)
    fixed_code: int | None = field(default=None, kw_only=True)
    destination_range: tuple[int, int] | None = field(default=None, kw_only=True)
    layered_ack_prefix: bool = field(default=False, kw_only=True)


@dataclass(frozen=True)
class SizedPaletteVariant:
    variant: SizedVariant
    label: str
    palette_min: int

    def __post_init__(self) -> None:
        if (
            not 0 <= self.variant <= SIZED_VARIANT_MAX
            or not self.label.strip()
            or not 1 <= self.palette_min <= SIZED_PALETTE_MAX
        ):
            raise ValueError("a sized palette variant needs a label and a valid palette minimum")


@dataclass(frozen=True)
class NativeFamily:
    """How one native effect family's body travels, for the lamp's own scenes and for content authored for it."""

    body: EffectKind  # the body's format
    transfer: Transfer
    subtype: int  # the upload subtype the body travels under
    variants: tuple[SizedPaletteVariant, ...] = ()

    def __post_init__(self) -> None:
        if self.body is EffectKind.SIZED_PALETTE:
            if self.transfer is not Transfer.A3 or self.subtype != native_bodies.SUBTYPE:
                raise ValueError("sized palette families use A3/58")
            if not self.variants or len({variant.variant for variant in self.variants}) != len(self.variants):
                raise ValueError("sized palette families need distinct variants")
        elif self.variants:
            raise ValueError("only sized palette families take variant metadata")


def native_body_kind(body: native_bodies.Body) -> EffectKind:
    match body:
        case native_bodies.SizedPaletteBody():
            return EffectKind.SIZED_PALETTE
        case native_bodies.AccumulationBody():
            return EffectKind.ACCUMULATION
        case native_bodies.PaintBody():
            return EffectKind.NATIVE_PAINT
        case native_bodies.DiyBody():
            return EffectKind.NATIVE_DIY


DIY_ROUTE = EffectRoute(Transfer.A3, Start.DIY)
LAYERED_ROUTE = EffectRoute(Transfer.A3, Start.SCENE, default_code=403)
# Every uploaded effect of the standard language, each started by its own code.
STANDARD_EFFECTS: Mapping[EffectKind, EffectRoute] = MappingProxyType(
    {
        EffectKind.PAINTED: replace(DIY_ROUTE, default_code=800),
        EffectKind.PALETTE: replace(DIY_ROUTE, default_code=24),
        EffectKind.PALETTE_COMBINED: replace(DIY_ROUTE, default_code=24),
        EffectKind.LAYERED: LAYERED_ROUTE,
    }
)


HDR_POSITIONS = range(
    int(video_settings.Video.HdrPositionLimit.minimum), int(video_settings.Video.HdrPositionLimit.maximum) + 1
)


class VideoSetting(StrEnum):
    """What a video profile may set besides its mode; values are Studio's control names."""

    CAPTURE_REGION = "capture_region"
    SATURATION = "saturation"
    SOUND_EFFECTS = "sound_effects"
    WHITE_BALANCE = "white_balance"
    RELATIVE_BRIGHTNESS = "relative_brightness"
    BLANK_SCREEN = "blank_screen"
    HDR_CONTRAST = "hdr_contrast"
    BLACK_BORDER = "black_border"


# Every video lamp takes these in its mode command; the rest depend on identity.
VIDEO_MODE_SETTINGS = frozenset({VideoSetting.CAPTURE_REGION, VideoSetting.SATURATION})


class Read(StrEnum):
    """Readable status, named as the reply field it fills."""

    POWER = "power"
    BRIGHTNESS = "brightness"
    COLOUR_MODE = "colour_mode"
    FIRMWARE = "firmware"
    HARDWARE = "hardware"
    WIFI_FIRMWARE = "wifi_firmware"  # the Wi-Fi chip's own versions
    WIFI_HARDWARE = "wifi_hardware"
    PHYSICAL_IC_COUNT = "physical_ic_count"  # the lights the lamp counts installed
    CONFIGURED_STRINGS = "configured_strings"
    SEGMENTS = "segments"
    BULK_STATUS = "bulk_status"
    PARTS = "parts"
    POWER_ON_BEHAVIOUR = "power_on_behaviour"
    STRIP_DIRECTION = "strip_direction"
    CAMERA_POSITION = "camera_position"
    WHITE_BALANCE_CALIBRATED = "white_balance_calibrated"
    CAMERA_STATUS = "camera_status"
    GRADUAL = "gradual"
    CURRENT_LIMIT = "current_limit"
    LOW_BLUE_LIGHT = "low_blue_light"
    WHITE_BALANCE = "white_balance"
    BLANK_SCREEN = "blank_screen"
    HDR_CONTRAST = "hdr_contrast"
    BLACK_BORDER = "black_border"
    RELATIVE_BRIGHTNESS = "relative_brightness"
    DREAMVIEW = "dreamview"
    DREAMVIEW_SATURATION = "dreamview_saturation"
    DREAMVIEW_SAMPLE = "dreamview_sample"
    DREAMVIEW_SAME_BRIGHTNESS = "dreamview_same_brightness"
    DREAMVIEW_SOUND = "dreamview_sound"
    DREAMVIEW_MEMBERS = "dreamview_members"  # each member's connection
    DREAMVIEW_BRIGHTNESS = "dreamview_brightness"  # the lamp's then each member's


COUNT_READS = (Read.PHYSICAL_IC_COUNT, Read.CONFIGURED_STRINGS)
IDENTITY_READS = (Read.FIRMWARE, Read.HARDWARE, Read.WIFI_FIRMWARE, Read.WIFI_HARDWARE, *COUNT_READS)


@dataclass(frozen=True)
class ConnectRead:
    """One read a new connection makes, in our standard order (architecture §3.1). A required read is asked until it
    is answered, and the device is ready after the last one; an optional one is asked once, as the reference goes on
    without it."""

    read: Read
    optional: bool = False
    reply_interval: float | None = None  # wait for the opcode, not a usable identity value; repeat while connected


VERSION_READS = (ConnectRead(Read.FIRMWARE), ConnectRead(Read.HARDWARE))  # first on every connection
WIFI_VERSION_READS = (ConnectRead(Read.WIFI_FIRMWARE, optional=True), ConnectRead(Read.WIFI_HARDWARE, optional=True))
STATE_READS = (ConnectRead(Read.POWER), ConnectRead(Read.BRIGHTNESS), ConnectRead(Read.COLOUR_MODE))
SEGMENT_READS = (ConnectRead(Read.SEGMENTS),)
STANDARD_READS = (*VERSION_READS, *STATE_READS, *SEGMENT_READS)


class Clock(StrEnum):
    """When a held connection's poll reads a value: the clocks are the model's pacing."""

    EVERY_POLL = "every_poll"
    STATE = "state"  # pacing.state_poll
    SEGMENTS = "segments"  # pacing.segment_poll


@dataclass(frozen=True)
class PolledRead:
    """A value kept up to date on a held connection by asking for it again."""

    read: Read
    clock: Clock


class Reread(StrEnum):
    """An event after which a held connection reads the connect reads again (identity aside) and the settings."""

    POWER_CHANGED_OUTSIDE = "power_changed_outside"  # a poll or a report shows power changed without a command


STANDARD_POLLED = (
    PolledRead(Read.POWER, Clock.EVERY_POLL),
    PolledRead(Read.BRIGHTNESS, Clock.STATE),
    PolledRead(Read.COLOUR_MODE, Clock.STATE),
    PolledRead(Read.SEGMENTS, Clock.SEGMENTS),
)


class Register(StrEnum):
    """A setting the lamp keeps until told otherwise: one value, written and read back by the same code."""

    POWER_ON_BEHAVIOUR = "power_on_behaviour"
    GRADUAL = "gradual"  # colours blend between sections
    CURRENT_LIMIT = "current_limit"
    STRIP_DIRECTION = "strip_direction"
    CAMERA_POSITION = "camera_position"
    CONFIGURED_STRINGS = "configured_strings"

    @property
    def read(self) -> Read:
        return Read(self.value)


class Control(StrEnum):
    """An approved configuration or diagnostic control; values are entity translation keys and unique-ID suffixes."""

    POWER_ON_BEHAVIOUR = "power_on_behaviour"
    GRADUAL = "gradual"
    CURRENT_LIMIT = "current_limit"
    STRIP_DIRECTION = "strip_direction"
    CAMERA_POSITION = "camera_position"
    WHITE_BALANCE_CALIBRATED = "white_balance_calibrated"
    GRADIENT = "gradient"
    CAMERA_STATUS = "camera_status"
    LIGHT_COUNT = "light_count"
    CONFIGURED_STRINGS = "configured_strings"
    LOW_BLUE_LIGHT = "low_blue_light"


@dataclass(frozen=True)
class SwitchSpec:
    register: Register

    @property
    def read(self) -> Read:
        return self.register.read


@dataclass(frozen=True)
class SelectSpec:
    register: Register
    options: tuple[tuple[str, int], ...]
    _: KW_ONLY
    visible_default: bool = True
    enabled_default: bool = True

    @property
    def read(self) -> Read:
        return self.register.read


@dataclass(frozen=True)
class SensorSpec:
    read: Read
    options: tuple[str, ...]


@dataclass(frozen=True)
class NumberSpec:
    read: Read
    _: KW_ONLY
    visible_default: bool = True
    enabled_default: bool = False


@dataclass(frozen=True)
class LowBlueLightSpec:
    read: Read = Read.LOW_BLUE_LIGHT
    minimum: int = 1
    maximum: int = 100
    default_level: int = 100


type ControlSpec = SwitchSpec | SelectSpec | SensorSpec | NumberSpec | LowBlueLightSpec

_POWER_ON_OFF = 2

INSTALLATION_DIAGRAMS = SelectSpec(
    Register.STRIP_DIRECTION,
    (("diagram_1", 3), ("diagram_2", 4), ("diagram_3", 2), ("diagram_4", 5)),
    enabled_default=False,
)

CONTROL_SPECS: Mapping[Control, ControlSpec] = MappingProxyType(
    {
        Control.POWER_ON_BEHAVIOUR: SelectSpec(
            Register.POWER_ON_BEHAVIOUR,
            (("previous", 0), ("on", 1), ("off", _POWER_ON_OFF)),
            visible_default=False,
        ),
        Control.GRADUAL: SwitchSpec(Register.GRADUAL),
        Control.CURRENT_LIMIT: SwitchSpec(Register.CURRENT_LIMIT),
        Control.STRIP_DIRECTION: SelectSpec(
            Register.STRIP_DIRECTION,
            (("clockwise", 0), ("anticlockwise", 1)),
            enabled_default=False,
        ),
        Control.CAMERA_POSITION: SelectSpec(
            Register.CAMERA_POSITION,
            (("top", 0), ("bottom", 1)),
            enabled_default=False,
        ),
        Control.GRADIENT: SelectSpec(
            Register.GRADUAL,
            (("off", 0), ("on", 1)),
            enabled_default=False,
        ),
        Control.WHITE_BALANCE_CALIBRATED: SensorSpec(Read.WHITE_BALANCE_CALIBRATED, ("calibrated", "not_calibrated")),
        Control.CAMERA_STATUS: SensorSpec(
            Read.CAMERA_STATUS,
            ("absent", "healthy", "incompatible", "unknown"),
        ),
        Control.LIGHT_COUNT: NumberSpec(Read.PHYSICAL_IC_COUNT, enabled_default=False),
        Control.LOW_BLUE_LIGHT: LowBlueLightSpec(),
        Control.CONFIGURED_STRINGS: SelectSpec(
            Register.CONFIGURED_STRINGS, tuple((str(count), count) for count in range(1, 10))
        ),
    }
)
CAMERA_CONTROLS = frozenset({Control.STRIP_DIRECTION, Control.CAMERA_POSITION, Control.GRADIENT, Control.CAMERA_STATUS})


# In the reference's order: settings, then the members' connections and brightness.
DREAMVIEW_READS = (
    Read.DREAMVIEW_SATURATION,
    Read.DREAMVIEW_SAMPLE,
    Read.DREAMVIEW_SAME_BRIGHTNESS,
    Read.DREAMVIEW_SOUND,
    Read.DREAMVIEW,
    Read.DREAMVIEW_MEMBERS,
    Read.DREAMVIEW_BRIGHTNESS,
)
DISPLAY_SETTING_READS = frozenset(
    {Read.WHITE_BALANCE, Read.BLANK_SCREEN, Read.HDR_CONTRAST, Read.BLACK_BORDER, Read.WHITE_BALANCE_CALIBRATED}
)
VIDEO_SETTING_READS = {
    VideoSetting.WHITE_BALANCE: Read.WHITE_BALANCE,
    VideoSetting.RELATIVE_BRIGHTNESS: Read.RELATIVE_BRIGHTNESS,
    VideoSetting.BLANK_SCREEN: Read.BLANK_SCREEN,
    VideoSetting.HDR_CONTRAST: Read.HDR_CONTRAST,
    VideoSetting.BLACK_BORDER: Read.BLACK_BORDER,
}


ACK: Literal["ack"] = "ack"
# What confirms a capability: an acknowledged write (write-only capabilities), or a fresh reply to a read.
type Evidence = Literal["ack"] | Read

# How a standard lamp confirms each capability; a model names only where it differs.
STANDARD_CONFIRM: Mapping[Capability | EffectKind, Evidence] = MappingProxyType(
    {
        Capability.POWER: Read.POWER,
        Capability.BRIGHTNESS: Read.BRIGHTNESS,
        # Whole-strip colour trusts the ACK: page reads cost a second per change; the poll re-reads them.
        Capability.RGB: ACK,
        Capability.COLOUR_TEMP: ACK,
        Capability.SEGMENT_RGB: Read.SEGMENTS,
        Capability.SEGMENT_BRIGHTNESS: Read.SEGMENTS,
        Capability.SEGMENT_COLOUR_TEMP: Read.SEGMENTS,
        Capability.SCENE: Read.COLOUR_MODE,
        Capability.MUSIC: Read.COLOUR_MODE,
        Capability.VIDEO: Read.COLOUR_MODE,
        **dict.fromkeys(EffectKind, Read.COLOUR_MODE),
    }
)


@dataclass(frozen=True)
class Pacing:
    """Seconds to wait for a write's acknowledgement, a read's reply, and between frames."""

    reply: float = 0.5
    read: float = 2.0
    write_delay: float = 0.0
    idle_release: float = 3.0  # release mode: disconnect after this long unused
    # Hold mode, as the reference checks a lamp: power every poll, which also keeps the link busy (lamps end an idle
    # link), and everything when power changed outside the integration. Brightness and mode,
    # then the segment pages, are read on slower clocks, since a lamp reports neither when they change.
    hold_poll: float = 2.0
    state_poll: float = 15.0
    segment_poll: float = 60.0
    handshake: float = 6.0


@dataclass(frozen=True)
class Writers:
    """The writer each action uses, standard unless named; a rule swaps any of them by version."""

    brightness: Callable[[int], bytes] = standard_commands.brightness
    static_colour: Callable[[Rgb, int, Rgb, int], bytes] = standard_commands.static_colour
    static_brightness: Callable[[int, int], bytes] = standard_commands.static_brightness
    gradual: Callable[[int], bytes] = standard_commands.gradual
    music_selector: Callable[..., bytes] = standard_commands.music_selector
    part_enable: Callable[[int, bool], bytes] = parts.enable
    part_mask: Callable[[int], bytes] | None = None
    swap_parts: Callable[[], bytes] | None = None
    light_count: Callable[[int], list[bytes]] = _light_count.direct_calibration
    light_count_cancel: Callable[[], bytes] = _light_count.direct_cancel


@dataclass(frozen=True)
class StandardCommands:
    """Command axis: the standard "33" frame and its selectors."""

    kelvin: KelvinRange
    brightness: Callable[[int], int] = brightness_percent  # a percentage to what the frame carries
    brightness_reply: Callable[[int], int] = brightness_percent  # what a reply carries to a percentage
    mask: Callable[[Iterable[int], int], int] = segment_mask_lsb
    writers: Writers = Writers()
    boolean_power_on: bool = False
    kelvin_direct_rgb: Rgb = KELVIN_DIRECT_RGB


# What a part's light can take: its colour and Kelvin are its own segments'; its brightness is its own segments'
# (SEGMENT_BRIGHTNESS) or the whole lamp's (BRIGHTNESS).
PART_CAPABILITIES = frozenset(
    {Capability.RGB, Capability.COLOUR_TEMP, Capability.BRIGHTNESS, Capability.SEGMENT_BRIGHTNESS}
)
_PART_MASK_WIDTH = 8


@dataclass(frozen=True)
class Part:
    """A physically separate light of the lamp, shown as its own light entity beside the main light."""

    key: str  # its entity's translation key and unique ID suffix
    segments: tuple[int, ...]  # the lamp's segments it is made of, from 1
    enable: int  # its number in the part enable command and in the light status report
    capabilities: frozenset[Capability] = frozenset()  # from PART_CAPABILITIES; none: on and off only

    def __post_init__(self) -> None:
        if not self.capabilities <= PART_CAPABILITIES:
            extra = sorted(self.capabilities - PART_CAPABILITIES)
            raise ValueError(f"part {self.key} names capabilities a part cannot take: {extra}")


def part_mask_bits(parts: tuple[Part, ...]) -> int:
    indices = [part.enable for part in parts]
    if not indices or len(set(indices)) != len(indices) or any(not 0 <= index < _PART_MASK_WIDTH for index in indices):
        raise ValueError("combined parts need distinct bit positions in one byte")
    return sum(1 << index for index in indices)


@dataclass(frozen=True)
class Queries:
    """The standalone query each read uses, standard unless named; a rule swaps any of them by version."""

    colour_mode: Callable[[], bytes] = standard_queries.colour_mode
    segments: Callable[[int], bytes] = standard_queries.segments
    gradual: Callable[[], bytes] = standard_queries.gradual
    power_on_behaviour: Callable[[], bytes] = standard_queries.power_on_behaviour


class WholeColourLayout(StrEnum):
    FLAGGED = "flagged"
    SIGNED_KELVIN = "signed_kelvin"


class PartDialect(StrEnum):
    INDEXED = "indexed"


@dataclass(frozen=True)
class StandardStatus:
    """Status axis: standard "aa" queries; segment pages hold `segment_group_size` records."""

    segment_group_size: int | None = None  # None: the lamp has no segment pages
    # Read once when a connection opens, versions first, then the initial state (our order, architecture §3.1).
    connect: tuple[ConnectRead, ...] = STANDARD_READS
    # Kept up to date afterwards by polling. The lamp's own reports and the reads after a write (Model.confirm) keep
    # values current too; a value may be read at connect, kept up to date, or both.
    polled: tuple[PolledRead, ...] = STANDARD_POLLED
    reread_on: frozenset[Reread] = frozenset({Reread.POWER_CHANGED_OUTSIDE})
    # What the lamp's combined reply can carry beyond power, brightness and mode. Empty: no combined reply.
    bulk: frozenset[Read] = frozenset()
    bulk_partial: bool = False  # a well-framed combined reply answers the read even when records are absent
    retained_palette: bool = False  # segment writes publish no pages; during effects, pages report static colours
    mode_colour: bool = False  # the mode reply carries a one-segment lamp's static colour, which Cancel puts back
    mode_colour_layout: WholeColourLayout | None = None  # standalone replies whose tag does not determine the layout
    inline_music_snapshot: bool = False  # styled whole-light replies carry the settings needed for Cancel
    mode_pair_colour: bool = False  # the mode reply carries one static colour for each of two lights
    kelvin_bars: tuple[tuple[int, ...], ...] = ()  # the sections each of two mode-reply Kelvin values covers
    part_dialect: PartDialect | None = None
    queries: Queries = Queries()

    @property
    def reads(self) -> frozenset[Read]:
        return frozenset(step.read for step in self.connect) | frozenset(step.read for step in self.polled)

    @property
    def page_size(self) -> int:
        """Records per segment page, on a lamp that has pages."""
        if self.segment_group_size is None:
            raise ValueError("the lamp has no segment pages")
        return self.segment_group_size


@dataclass(frozen=True)
class Scenes:
    catalogue: str  # the model folder whose scenes.json this is: normally the model's own
    scene_formats: frozenset[int] = frozenset({0})  # scene formats the lamp accepts for type-2 catalogue scenes
    selector_codes: frozenset[int] = frozenset()  # built-in scenes it runs by their selector alone, uploading nothing
    uploads: bool = True  # it takes scene uploads, which every other scene needs
    # Lamps that run uploaded scenes of a type through one selector, whichever scene it is.
    type_selectors: Mapping[SceneType, int] = field(default_factory=dict, hash=False)
    operations: frozenset[int] | None = None
    native_upload: Callable[[bytes], list[bytes]] | None = None

    @property
    def by_name(self) -> Mapping[str, Scene]:
        return scenes(self.catalogue)

    def selector(self, scene: Scene) -> int:
        return self.type_selectors.get(scene.scene_type, scene.code)

    def by_selector(self, scene: Scene) -> bool:
        return scene.code in self.selector_codes

    def accepts(self, scene: Scene) -> bool:
        if not self.uploads and not self.by_selector(scene):
            return False
        if self.operations is not None:
            return scene.operation in self.operations
        if scene.scene_type is SceneType.GRAFFITI:
            return True
        return scene.scene_format in (self.scene_formats if scene.scene_type is SceneType.LAYERED else {0})


@dataclass(frozen=True)
class VideoMode:
    slug: str
    source: int  # what the lamp's camera picture is treated as


_VIDEO_START = 50  # the reference's saturation, softness and brightness before a lamp reports its own


@dataclass(frozen=True)
class VideoSettings:
    """What a video mode command carries besides its source: the reference's values until the lamp reports its own."""

    whole_screen: bool = False
    saturation: int = _VIDEO_START
    sound_effects: bool = False
    softness: int = _VIDEO_START
    brightness: int = _VIDEO_START


class VideoSubmode(IntEnum):
    """Raw inline-video submode; its labels depend on the resolved layout."""

    ZERO = 0
    ONE = 1
    TWO = 2


class VideoLayout(StrEnum):
    STANDARD = "standard"
    PICTURE_CAPTURE = "picture_capture"
    PICTURE_CAPTURE_NORMALISED = "picture_capture_normalised"
    FOUR_STYLE = "four_style"


class PictureStyle(IntEnum):
    SOLID = 9
    VIVID = 8
    SMOOTH = 10
    DELICATE = 11


INLINE_VIDEO_ZONES = ("left", "top", "right", "bottom")


@dataclass(frozen=True)
class InlineVideoState:
    """A complete video-mode reply in the inline four-zone layout."""

    submode: VideoSubmode
    source: int
    saturation: int
    sound_effects: bool
    softness: int
    zones: tuple[int, int, int, int]


@dataclass(frozen=True)
class BlankScreenPolicy:
    """When the lamp treats the screen as blank: by low brightness (1) or a single tone (2), each after its delay."""

    detection: int
    low_brightness_seconds: int
    same_tone_seconds: int


class BlankScreenTimerChoices(NamedTuple):
    """Delays offered for explicit edits, in seconds; not limits on register values."""

    low_brightness: tuple[int, ...] = (*range(5, 60), *range(60, 301, 60))
    same_tone: tuple[int, ...] = tuple(range(120, 1801, 60))


class WhiteBalanceGains(NamedTuple):
    """One position on a camera lamp's cool-to-warm white-balance calibration scale."""

    red: int
    blue: int


class WhiteBalanceScale(StrEnum):
    DIRECT_POSITION = "direct_position"


@dataclass(frozen=True)
class Video:
    modes: tuple[VideoMode, ...]
    defaults: VideoSettings = VideoSettings()
    authoring_defaults: VideoSettings = VideoSettings()
    white_balance: tuple[WhiteBalanceGains, ...] | WhiteBalanceScale = ()
    brightness_zones: tuple[str, ...] = ()  # relative-brightness zones in wire order; count and names vary by model
    blank_screen: BlankScreenPolicy | None = None  # the policy sent when a profile names none
    sound_effects: bool = False
    registers: frozenset[VideoSetting] = frozenset()  # white balance, relative brightness, blank screen
    preserve_edge_pair: bool = False
    inline_zones: bool = False  # four brightness values travel in the mode selector, not 0xae
    three_submodes: bool = False  # the resolved inline layout offers value 2 as well as 0 and 1
    layout: VideoLayout = VideoLayout.STANDARD
    blank_screen_timer_choices: BlankScreenTimerChoices | None = None

    @property
    def fresh_mode(self) -> bool:
        return self.inline_zones or self.layout is not VideoLayout.STANDARD

    @property
    def picture_field(self) -> str:
        return "picture_style" if self.layout is VideoLayout.FOUR_STYLE else "whole_screen"

    @property
    def capture_modes(self) -> Mapping[str, VideoSubmode | PictureStyle]:
        if self.layout is VideoLayout.FOUR_STYLE:
            return {style.name.lower(): style for style in PictureStyle}
        if self.inline_zones:
            if self.three_submodes:
                return {"smooth": VideoSubmode.TWO, "vivid": VideoSubmode.ZERO, "solid": VideoSubmode.ONE}
            return {"part": VideoSubmode.ZERO, "all": VideoSubmode.ONE}
        return {}

    @property
    def white_balance_positions(self) -> range:
        if self.white_balance is WhiteBalanceScale.DIRECT_POSITION:
            return video_settings.WHITE_BALANCE_POSITIONS
        return range(1, len(self.white_balance) + 1)


@dataclass(frozen=True)
class DreamView:
    """DreamView sync-group leadership: member capacity and identity-gated capabilities."""

    max_members: int | None  # None when no member roster or capacity is available
    enabled: bool = False  # leads a DreamView group of member lamps
    same_brightness: bool = False
    module_addressed: bool = False


@dataclass(frozen=True)
class Model:
    sku: str
    protocol_ids: frozenset[ProtocolId]
    capabilities: frozenset[Capability]
    geometry: Geometry
    commands: StandardCommands
    status: StandardStatus
    rules: tuple[Rule, ...] = ()
    confirm: Mapping[Capability | EffectKind, Evidence] = STANDARD_CONFIRM
    # Bluetooth name prefixes under which the reference reads the advertised protocol ID; under any other name the lamp
    # counts as advertising none. None: under every name.
    protocol_id_names: tuple[str, ...] | None = None
    require_named_protocol_id: bool = False  # a pairless matching name cannot establish a fresh identity
    parts: tuple[Part, ...] = ()  # physically separate lights, each its own entity; none: the main light only
    scenes: Scenes | None = None
    music: Music | None = None
    effects: Mapping[EffectKind, EffectRoute] = field(default_factory=dict)
    paint: PaintSpec | None = None
    palette: PaletteSpec | None = None
    layered_recipe: Recipe | None = None
    layered_presets: tuple[LayeredPreset, ...] = ()
    native_presets: tuple[NativePreset, ...] = ()
    # Native effect families by ID: how each body travels. Its scenes need only this; authored content of a family also
    # needs the family's body format among `effects`.
    native_families: Mapping[int, NativeFamily] = field(default_factory=dict)
    video: Video | None = None
    calibrate_white_balance: bool = False
    controls: frozenset[Control] = frozenset()
    installation_diagrams: bool = False  # strip direction is an installation diagram rather than a rotation
    dreamview: DreamView | None = None  # DreamView sync-group leadership
    # Effect families (scenes, music, video) an entry lists when its options name none; None: every supported one.
    default_effect_families: frozenset[str] | None = None
    pacing: Pacing = Pacing()
    experimental: bool = False
    confirmation_issue: int | None = None  # the model's support request, linked from setup and Studio

    @property
    def segments(self) -> int:
        sections = self.geometry.sections
        if isinstance(sections, SectionLayout):
            return sections.count(self.geometry.lights) if self.geometry.lights is not None else 0
        return sections

    @property
    def lights(self) -> int | None:
        return self.geometry.lights

    @property
    def restorable(self) -> bool:
        """Whether leaving an effect can put the lamp back: a static colour write to leave the effect with, and a read
        of the colour it would put back (section pages, alone or in the combined reply, or the mode reply)."""
        colour_read = Read.SEGMENTS in self.reads or self.status.mode_colour or self.status.mode_pair_colour
        return colour_read and bool(
            self.capabilities & {Capability.RGB, Capability.SEGMENT_RGB, Capability.COLOUR_TEMP}
        )

    @property
    def transfers(self) -> frozenset[Transfer]:
        """The transfers its uploads may travel in."""
        effects = {route.transfer for route in self.effects.values()}
        return frozenset({Transfer.A3, *effects, *(family.transfer for family in self.native_families.values())})

    def evidence(self, capability: Capability | EffectKind) -> Evidence | None:
        """What confirms a capability. A section write trusts its ACK where the section pages are not read."""
        found = self.confirm.get(capability)
        if found == Read.SEGMENTS and Read.SEGMENTS not in self.reads:
            return ACK
        return found

    @property
    def registers(self) -> frozenset[Register]:
        """The registers something on the lamp writes."""
        return frozenset(
            spec.register
            for control in Control
            if control in self.controls and isinstance(spec := self.control_spec(control), SwitchSpec | SelectSpec)
        )

    def control_spec(self, control: Control) -> ControlSpec:
        if control is Control.STRIP_DIRECTION and self.installation_diagrams:
            return INSTALLATION_DIAGRAMS
        if control is Control.POWER_ON_BEHAVIOUR and self.commands.boolean_power_on:
            return SwitchSpec(Register.POWER_ON_BEHAVIOUR)
        if control is Control.CONFIGURED_STRINGS and (layout := self.geometry.configured_strings) is not None:
            return SelectSpec(Register.CONFIGURED_STRINGS, layout.options)
        return CONTROL_SPECS[control]

    def register_values(self, register: Register) -> frozenset[int]:
        if register is Register.CONFIGURED_STRINGS and self.geometry.configured_strings is None:
            return frozenset()
        values: set[int] = set()
        for control in CONTROL_SPECS:
            spec = self.control_spec(control)
            if isinstance(spec, SwitchSpec | SelectSpec) and spec.register is register:
                values.update((0, 1) if isinstance(spec, SwitchSpec) else (wire for _, wire in spec.options))
        return frozenset(values)

    @property
    def light_capacity(self) -> int | None:
        """The uncut factory light count, preserved when `SectionLayout` resolves a reported count."""
        sections = self.geometry.sections
        if isinstance(sections, SectionLayout):
            return sections.max_lights or self.geometry.lights
        return self.geometry.lights

    @property
    def setting_reads(self) -> tuple[Read, ...]:
        controls = tuple(
            read
            for control in Control
            if control in self.controls and (read := CONTROL_SPECS[control].read) not in IDENTITY_READS
        )
        video = (
            tuple(
                read
                for setting, read in VIDEO_SETTING_READS.items()
                if setting in self.video.registers
                and not (self.video.inline_zones and setting is VideoSetting.RELATIVE_BRIGHTNESS)
            )
            if self.video is not None
            else ()
        )
        dreamview = tuple(
            read
            for read in DREAMVIEW_READS
            if self.dreamview is not None
            and self.dreamview.enabled
            and (read is not Read.DREAMVIEW_SAME_BRIGHTNESS or self.dreamview.same_brightness)
        )
        parts = (Read.PARTS,) if self.parts and Read.PARTS in self.status.bulk else ()
        return tuple(dict.fromkeys((*controls, *video, *dreamview, *parts)))

    @property
    def reads(self) -> frozenset[Read]:
        bulk = {Read.BULK_STATUS, *self.bulk_domains} if self.status.bulk else set()
        return self.status.reads | frozenset(self.setting_reads) | bulk

    @property
    def bulk_domains(self) -> tuple[Read, ...]:
        """What the combined read asks for on this identity, in the reference's order."""
        settings = tuple(read for read in self.setting_reads if read in self.status.bulk and read is not Read.GRADUAL)
        segments = (Read.SEGMENTS,) if Read.SEGMENTS in self.status.bulk else ()
        gradual = (Read.GRADUAL,) if Read.GRADUAL in self.setting_reads and Read.GRADUAL in self.status.bulk else ()
        return (*settings, *segments, *gradual)

    @property
    def edge_evidence(self) -> Evidence:
        return Read.RELATIVE_BRIGHTNESS if self.video is not None and self.video.preserve_edge_pair else ACK

    @property
    def video_settings(self) -> frozenset[VideoSetting]:
        if self.video is None:
            return frozenset()
        sound = {VideoSetting.SOUND_EFFECTS} if self.video.sound_effects else set()
        return VIDEO_MODE_SETTINGS | sound | self.video.registers

    @property
    def folder(self) -> str:
        """models/<folder>/ holds the model's schema, scenes and Studio facts; it is named for the model."""
        return self.sku.lower()

    @property
    def schema(self) -> str:
        """The generated Kaitai module of models/<folder>/<folder>.ksy."""
        return self.folder


def resolve(
    model: Model,
    firmware: str | None,
    hardware: str | None,
    protocol_id: ProtocolId | tuple[int, int] | None = None,
    *,
    advertised: bool = True,
    wifi_firmware: str | None = None,
    wifi_hardware: str | None = None,
    lights: int | None = None,
    configured_strings: int | None = None,
) -> Model:
    """The model with each rule's outcome for this identity, and the segments its installed lights give.

    An unlisted protocol ID is our miss: the lamp is treated like the model's newest listed one and marked experimental.
    """
    resolved = resolve_rules(
        model,
        firmware,
        hardware,
        protocol_id,
        advertised=advertised,
        wifi_firmware=wifi_firmware,
        wifi_hardware=wifi_hardware,
    )
    sections = resolved.geometry.sections
    if (strings := resolved.geometry.configured_strings) is not None and configured_strings is not None:
        if not 1 <= configured_strings <= strings.maximum:
            raise ValueError(f"{model.sku} cannot configure {configured_strings} strings")
        lights = configured_strings * strings.per_string
    if lights is not None:
        layout = (
            replace(sections, max_lights=resolved.light_capacity) if isinstance(sections, SectionLayout) else sections
        )
        resolved = replace(resolved, geometry=replace(resolved.geometry, sections=layout, lights=lights))
    return build(resolved)


def resolve_rules(
    model: Model,
    firmware: str | None,
    hardware: str | None,
    protocol_id: ProtocolId | tuple[int, int] | None = None,
    *,
    advertised: bool = True,
    wifi_firmware: str | None = None,
    wifi_hardware: str | None = None,
) -> Model:
    """Apply identity rules before installed geometry and recipes are resolved."""
    normalised = None if protocol_id is None else ProtocolId(*protocol_id)
    unlisted = normalised is not None and normalised not in model.protocol_ids
    protocol = max(model.protocol_ids) if unlisted else normalised
    seen = Seen(parse(firmware), parse(hardware), protocol, advertised, parse(wifi_firmware), parse(wifi_hardware))
    resolved = _given(model, [rule.outcome(seen) for rule in model.rules])
    return replace(resolved, experimental=True) if unlisted else resolved


__all__ = [
    "ACK",
    "BLUE",
    "COLOUR_MODE_1",
    "COLOUR_SEGMENTS",
    "COMBINED_PARTS",
    "COMPANION_WHOLE_COLOUR",
    "CONTROL_SPECS",
    "CYAN",
    "DEFAULT_BLANK_LAYER",
    "DISPLAY_SETTING_READS",
    "DIY_ROUTE",
    "DREAMVIEW_READS",
    "EARLY_COMMANDS",
    "EARLY_GRADUAL_QUERY",
    "FLAGGED_WHOLE_COLOUR",
    "GRAFFITI_MUSIC_MODE",
    "GREEN",
    "INLINE_VIDEO_ZONES",
    "INSTALLATION_DIAGRAMS",
    "LAYERED_ROUTE",
    "MASKED_COLOUR",
    "MASKED_MUSIC",
    "MATRIX_SCENE",
    "MUSIC_PALETTE",
    "MUSIC_SELECTOR_0F",
    "MUSIC_SELECTOR_DYNAMIC_RHYTHM",
    "NATIVE_BODIES",
    "NATIVE_BODY_SUBTYPE",
    "NO_COLOUR",
    "ORANGE",
    "PAIRED_COLOUR",
    "PAIRED_MUSIC",
    "PALETTE_BLINKING",
    "PALETTE_CHASE",
    "PALETTE_FADE",
    "PALETTE_FLOW",
    "PALETTE_JUMPING",
    "PALETTE_MARQUEE",
    "PALETTE_MUSIC",
    "PALETTE_STREAM",
    "PART_CAPABILITIES",
    "PART_COMMANDS",
    "PHYSICAL_IC_PAINT",
    "PICKER_WHOLE_COLOUR",
    "PLAIN_MUSIC",
    "POWER_ON_QUERY_2",
    "PREVIEW_DIRECT_COLOUR_14",
    "RED",
    "RGBIC_SLUGS",
    "SINGLE_WHOLE_MUSIC",
    "SPRAWL_MUSIC_MODE",
    "STANDARD_CONFIRM",
    "STANDARD_EFFECTS",
    "STANDARD_MUSIC_MODES",
    "STANDARD_PAINT",
    "STANDARD_PALETTE",
    "STANDARD_POLLED",
    "STANDARD_READS",
    "STATE_READS",
    "STRIP_NON_MUSIC_FAMILIES",
    "SWAP_PARTS",
    "VERSION_READS",
    "VIDEO_MODE_SETTINGS",
    "VIDEO_SETTING_READS",
    "VIOLET",
    "WHOLE_BASIC_FAMILIES",
    "WHOLE_COLOUR",
    "WHOLE_LIGHT_PALETTE",
    "WHOLE_MUSIC",
    "WIFI_VERSION_READS",
    "YELLOW",
    "BrightnessRegister",
    "Capability",
    "Case",
    "Clock",
    "ConfiguredStrings",
    "ConnectRead",
    "Control",
    "ControlSpec",
    "DreamView",
    "EffectKind",
    "EffectRoute",
    "Evidence",
    "Geometry",
    "IdentityValue",
    "InlineVideoState",
    "KelvinRange",
    "LayeredAreaSpec",
    "LayeredBrightnessBlock",
    "LayeredDistributionSpec",
    "LayeredLayerSpec",
    "LayeredMovementSpec",
    "LayeredPreset",
    "LayeredSelectionSpec",
    "Model",
    "Music",
    "MusicMode",
    "MusicModeOverride",
    "MusicParameterSpec",
    "MusicPreset",
    "NativeFamily",
    "NativePreset",
    "NumberSpec",
    "Pacing",
    "PaintSpec",
    "PaletteFamily",
    "PaletteSpec",
    "PaletteSubstyle",
    "Part",
    "PolledRead",
    "ProtocolId",
    "Queries",
    "Read",
    "Recipe",
    "Register",
    "Reread",
    "Rgb",
    "RgbicMusicOptions",
    "Rule",
    "Scene",
    "SceneType",
    "Scenes",
    "SectionLayout",
    "Seen",
    "SelectSpec",
    "SensorSpec",
    "StandardCommands",
    "StandardStatus",
    "Start",
    "SwitchSpec",
    "Transfer",
    "Version",
    "Video",
    "VideoLayout",
    "VideoMode",
    "VideoSetting",
    "VideoSettings",
    "VideoSubmode",
    "When",
    "WhiteBalanceGains",
    "WholeColourLayout",
    "Writers",
    "any_identity",
    "bloom_layers",
    "brightness_block",
    "brightness_percent",
    "build",
    "facet",
    "meteor_layers",
    "outcomes",
    "parse",
    "preset_layer",
    "raw_outcomes",
    "replace",
    "required",
    "resolve",
    "resolve_rules",
    "rgbic_layered_presets",
    "rgbic_music",
    "scenes",
    "segment_mask_lsb",
    "segment_mask_pair",
    "shower_layers",
    "stack_layers",
]
