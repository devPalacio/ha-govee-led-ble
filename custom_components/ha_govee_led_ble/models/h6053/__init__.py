"""H6053 Flow light bars."""

from ..vocab import (
    BLUE,
    COLOUR_MODE_1,
    DIY_ROUTE,
    EARLY_COMMANDS,
    GREEN,
    MUSIC_PALETTE,
    PAIRED_COLOUR,
    PART_COMMANDS,
    RED,
    SEGMENT_READS,
    STANDARD_CONFIRM,
    STANDARD_POLLED,
    STATE_READS,
    VERSION_READS,
    BrightnessRegister,
    Capability,
    Case,
    Clock,
    ConnectRead,
    EffectRoute,
    Geometry,
    KelvinRange,
    Model,
    Music,
    MusicMode,
    MusicModeOverride,
    MusicPreset,
    PaletteFamily,
    PaletteSpec,
    PaletteSubstyle,
    Part,
    PolledRead,
    ProtocolId,
    Queries,
    Read,
    Rule,
    Scenes,
    StandardCommands,
    StandardStatus,
    Start,
    Transfer,
    When,
    Writers,
    replace,
    segment_mask_pair,
)

_EARLY = frozenset({ProtocolId(1, 1)})
_STANDARD = frozenset({ProtocolId(2, 1)})
_PROTOCOL_IDS = _EARLY | _STANDARD
_CAPABILITIES = frozenset(
    {
        Capability.POWER,
        Capability.BRIGHTNESS,
        Capability.RGB,
        Capability.COLOUR_TEMP,
        Capability.SEGMENT_RGB,
        Capability.SEGMENT_COLOUR_TEMP,
        Capability.SCENE,
        Capability.MUSIC,
    }
)
_PART_CAPABILITIES = frozenset({Capability.RGB, Capability.COLOUR_TEMP, Capability.BRIGHTNESS})
_TARGETS = {"left_bar": 1, "right_bar": 16, "both": 17}
_BASE_MODES = (
    MusicMode("energetic", 5, colour_targets=_TARGETS),
    MusicMode("rhythm", 3, supports_calm=True, colour_targets=_TARGETS),
    MusicMode("impact", 8, colour_targets=_TARGETS),
    MusicMode("spray", 9, colour_targets=_TARGETS),
)
_EXPANDED_MODES = (
    *_BASE_MODES,
    MusicMode("beat", 73, MusicPreset((RED, GREEN, BLUE), {}), palette_range=(2, 8)),
    MusicMode("torch", 80, MusicPreset(MUSIC_PALETTE, {})),
    MusicMode("rainbow_ring", 81, MusicPreset(MUSIC_PALETTE, {}), palette_range=(6, 8)),
    MusicMode("glitter", 82, MusicPreset(MUSIC_PALETTE, {})),
)
_EARLY_CODES = {
    "energetic": MusicModeOverride(code=0),
    "rhythm": MusicModeOverride(code=5),
    "impact": MusicModeOverride(code=6),
    "spray": MusicModeOverride(code=7),
}
_REGISTER = BrightnessRegister(20, 254)
_PART_POLL = PolledRead(Read.PARTS, Clock.EVERY_POLL)
_STATUS = StandardStatus(
    connect=(*VERSION_READS, *STATE_READS, ConnectRead(Read.PARTS)),
    polled=(*STANDARD_POLLED[:-1], _PART_POLL),
    mode_pair_colour=True,
    queries=Queries(colour_mode=COLOUR_MODE_1),
)
_PALETTE_ROUTE = replace(DIY_ROUTE, destination_range=(1, 240))
_PALETTE_ROUTE_EARLY = EffectRoute(Transfer.A1, Start.DIY, destination_range=(1, 240))
_SELECTOR_CODES = frozenset({4, 7, 9, 10, 13, 15, 16, 21, 22, 24, 29, 30})
_PAIRED_CONFIRM = {
    **STANDARD_CONFIRM,
    Capability.SEGMENT_RGB: Read.COLOUR_MODE,
    Capability.SEGMENT_COLOUR_TEMP: Read.COLOUR_MODE,
}

MODEL = Model(
    sku="H6053",
    protocol_ids=_PROTOCOL_IDS,
    capabilities=_CAPABILITIES,
    geometry=Geometry(sections=2),
    commands=StandardCommands(
        kelvin=KelvinRange(2200, 6500),
        writers=Writers(
            part_mask=PART_COMMANDS.combined,
            swap_parts=PART_COMMANDS.swap,
        ),
    ),
    status=_STATUS,
    scenes=Scenes("h6053"),
    music=Music(),
    palette=PaletteSpec(
        families=(
            PaletteFamily(0, "fade", "Fade", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(1, "jumping", "Jumping", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(2, "blinking", "Blinking", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(5, "breathe", "Breathe", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(8, "stream", "Stream", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(9, "flow", "Flow", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(10, "chase", "Chase", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(11, "snow", "Snow", (PaletteSubstyle(0, "default", "Default"),)),
            PaletteFamily(13, "aurora", "Aurora", (PaletteSubstyle(0, "default", "Default"),)),
        ),
        combined_speed_min=1,
    ),
    rules=(
        Rule(
            "brightness register by protocol ID",
            cases=(
                Case(
                    (When(protocol_ids=_EARLY),),
                    {
                        "commands.brightness": _REGISTER.to_wire,
                        "commands.brightness_reply": _REGISTER.from_wire,
                        "commands.writers.brightness": EARLY_COMMANDS.brightness,
                    },
                ),
            ),
            otherwise={
                "commands.brightness": StandardCommands.brightness,
                "commands.brightness_reply": StandardCommands.brightness_reply,
                "commands.writers.brightness": Writers.brightness,
            },
        ),
        Rule(
            "paired sections with levels at positive hardware and firmware",
            cases=(
                Case(
                    (When("1.00.12", "1.00.00"),),
                    {
                        "capabilities": _CAPABILITIES | {Capability.SEGMENT_BRIGHTNESS},
                        "geometry.sections": 12,
                        "commands.mask": StandardCommands.mask,
                        "commands.writers.static_colour": Writers.static_colour,
                        "status": replace(
                            _STATUS,
                            segment_group_size=4,
                            connect=(*_STATUS.connect, *SEGMENT_READS),
                            polled=(*STANDARD_POLLED, _PART_POLL),
                            mode_pair_colour=False,
                            kelvin_bars=(tuple(range(1, 7)), tuple(range(7, 13))),
                        ),
                        "confirm": STANDARD_CONFIRM,
                        "parts": (
                            Part(
                                "left_bar", tuple(range(1, 7)), 0, _PART_CAPABILITIES | {Capability.SEGMENT_BRIGHTNESS}
                            ),
                            Part(
                                "right_bar",
                                tuple(range(7, 13)),
                                4,
                                _PART_CAPABILITIES | {Capability.SEGMENT_BRIGHTNESS},
                            ),
                        ),
                    },
                ),
            ),
            otherwise={
                "capabilities": _CAPABILITIES,
                "geometry.sections": 2,
                "commands.mask": segment_mask_pair,
                "commands.writers.static_colour": PAIRED_COLOUR.static_colour,
                "status": _STATUS,
                "confirm": _PAIRED_CONFIRM,
                "parts": (
                    Part("left_bar", (1,), 0, _PART_CAPABILITIES),
                    Part("right_bar", (2,), 4, _PART_CAPABILITIES),
                ),
            },
        ),
        Rule(
            "uploaded stock scenes",
            cases=(
                Case(
                    (When("1.01.00"),),
                    {
                        "scenes.scene_formats": frozenset({0, 1}),
                        "scenes.selector_codes": frozenset(),
                        "scenes.uploads": True,
                    },
                ),
            ),
            otherwise={
                "scenes.scene_formats": frozenset({0}),
                "scenes.selector_codes": _SELECTOR_CODES,
                "scenes.uploads": False,
            },
        ),
        Rule(
            "music selectors by protocol ID",
            cases=(
                Case(
                    (When(protocol_ids=_EARLY),),
                    {
                        "commands.writers.music_selector": PAIRED_COLOUR.legacy_music,
                        "music.mode_overrides": _EARLY_CODES,
                    },
                ),
            ),
            otherwise={"commands.writers.music_selector": PAIRED_COLOUR.music, "music.mode_overrides": {}},
        ),
        Rule(
            "four companion modes at firmware 1.08.00 on registered protocols",
            cases=(
                Case((When("1.08.00", protocol_ids=_PROTOCOL_IDS),), {"music.modes": _EXPANDED_MODES}),
                Case((When(protocol_ids=_PROTOCOL_IDS),), {"music.modes": _BASE_MODES}),
            ),
            otherwise={"music.modes": _EXPANDED_MODES},
        ),
        Rule(
            "normal palette transfer by protocol ID",
            cases=(
                Case(
                    (When(protocol_ids=_EARLY),),
                    {"effects.palette": _PALETTE_ROUTE_EARLY, "effects.palette_combined": _PALETTE_ROUTE_EARLY},
                ),
            ),
            otherwise={"effects.palette": _PALETTE_ROUTE, "effects.palette_combined": _PALETTE_ROUTE},
        ),
    ),
    experimental=True,
    confirmation_issue=662,
)
