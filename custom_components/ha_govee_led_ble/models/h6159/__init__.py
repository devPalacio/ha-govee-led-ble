"""H6159 RGB strip light."""

from ..vocab import (
    COLOUR_MODE_1,
    COMPANION_WHOLE_COLOUR,
    EARLY_COMMANDS,
    FLAGGED_WHOLE_COLOUR,
    SINGLE_WHOLE_MUSIC,
    STATE_READS,
    VERSION_READS,
    WHOLE_LIGHT_PALETTE,
    WHOLE_MUSIC,
    BrightnessRegister,
    Capability,
    Case,
    Clock,
    EffectRoute,
    Geometry,
    KelvinRange,
    Model,
    Music,
    MusicMode,
    Pacing,
    PaletteSpec,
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
    WholeColourLayout,
    Writers,
    rgbic_music,
)

_CURRENT_ID = frozenset({ProtocolId(2, 1)})
_REGISTER = BrightnessRegister(6, 254)
_PERCENT = StandardCommands(kelvin=KelvinRange(2000, 9000))
_SINGLE_MUSIC = (MusicMode("music", 0),)
_INLINE_MUSIC = (MusicMode("dynamic", 0), MusicMode("soft", 1))
_EXPANDED_MUSIC = (
    *_INLINE_MUSIC,
    *(mode for mode in rgbic_music(1).modes if mode.slug in {"bloom", "shiny"}),
)
_EXPANDED_CURRENT = (
    When("2.04.00", "2.01.00", hardware_below="2.02.00", protocol_ids=_CURRENT_ID),
    When("2.04.00", "3.00.00", hardware_below="3.04.00", protocol_ids=_CURRENT_ID),
    When("2.04.00", "3.05.00", hardware_below="4.00.00", protocol_ids=_CURRENT_ID),
)
_A3_PALETTE = EffectRoute(Transfer.A3, Start.DIY, destination_range=(1, 240), default_code=1)
_A1_PALETTE = EffectRoute(Transfer.A1, Start.DIY, destination_range=(1, 240), default_code=1)

MODEL = Model(
    sku="H6159",
    protocol_ids=_CURRENT_ID,
    capabilities=frozenset(
        {
            Capability.POWER,
            Capability.BRIGHTNESS,
            Capability.RGB,
            Capability.COLOUR_TEMP,
            Capability.SCENE,
            Capability.MUSIC,
        }
    ),
    geometry=Geometry(sections=1),
    commands=_PERCENT,
    status=StandardStatus(
        connect=(*VERSION_READS, *STATE_READS),
        polled=(
            PolledRead(Read.POWER, Clock.EVERY_POLL),
            PolledRead(Read.BRIGHTNESS, Clock.STATE),
            PolledRead(Read.COLOUR_MODE, Clock.STATE),
        ),
        mode_colour=True,
        inline_music_snapshot=True,
        mode_colour_layout=WholeColourLayout.SIGNED_KELVIN,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    music=Music(),
    scenes=Scenes("h6159", selector_codes=frozenset({0, 1, 4, 5, 7, 8, 9})),
    palette=PaletteSpec(
        families=WHOLE_LIGHT_PALETTE.families[:3],
        basic_speed_min=0,
        combined_speed_min=0,
    ),
    pacing=Pacing(write_delay=0.3),
    rules=(
        Rule(
            "whole-light brightness range",
            cases=(
                Case(
                    (When(protocol_ids=_CURRENT_ID),),
                    {
                        "commands.brightness": _PERCENT.brightness,
                        "commands.brightness_reply": _PERCENT.brightness_reply,
                        "commands.writers.brightness": _PERCENT.writers.brightness,
                    },
                ),
            ),
            otherwise={
                "commands.brightness": _REGISTER.to_wire,
                "commands.brightness_reply": _REGISTER.from_wire,
                "commands.writers.brightness": EARLY_COMMANDS.brightness,
            },
        ),
        Rule(
            "picker whole-colour writer",
            cases=(
                Case((When(protocol_ids=_CURRENT_ID),), {"commands.writers.static_colour": COMPANION_WHOLE_COLOUR}),
            ),
            otherwise={"commands.writers.static_colour": FLAGGED_WHOLE_COLOUR},
        ),
        Rule(
            "music mode menu",
            cases=(
                Case(_EXPANDED_CURRENT, {"music.modes": _EXPANDED_MUSIC}),
                Case((When(protocol_ids=_CURRENT_ID),), {"music.modes": _INLINE_MUSIC}),
                Case((When("1.07.00"),), {"music.modes": _EXPANDED_MUSIC}),
                Case((When("1.03.00"),), {"music.modes": _INLINE_MUSIC}),
            ),
            otherwise={"music.modes": _SINGLE_MUSIC},
        ),
        Rule(
            "music selector language",
            cases=(
                Case((When(protocol_ids=_CURRENT_ID),), {"commands.writers.music_selector": Writers().music_selector}),
                Case((When("1.03.00"),), {"commands.writers.music_selector": WHOLE_MUSIC}),
            ),
            otherwise={"commands.writers.music_selector": SINGLE_WHOLE_MUSIC},
        ),
        Rule(
            "scene options or built-in scenes",
            cases=(Case((When(protocol_ids=_CURRENT_ID), When("1.03.00")), {"scenes.uploads": True}),),
            otherwise={"scenes.uploads": False},
        ),
        Rule(
            "normal palette DIY transfer",
            cases=(
                Case((When(protocol_ids=_CURRENT_ID),), {"effects.palette": _A3_PALETTE}),
                Case((When(hardware_at_least="1.00.00", hardware_below="2.00.00"),), {"effects.palette": _A1_PALETTE}),
            ),
            otherwise={"effects.palette": _A3_PALETTE},
        ),
        Rule(
            "normal combined palette DIY route",
            cases=(
                Case((When(protocol_ids=_CURRENT_ID),), {"effects.palette_combined": _A3_PALETTE}),
                Case(
                    (When("1.02.03", "1.00.00", hardware_below="2.00.00"),), {"effects.palette_combined": _A1_PALETTE}
                ),
                Case((When("1.02.03"),), {"effects.palette_combined": _A3_PALETTE}),
            ),
            otherwise={"effects.palette_combined": None},
        ),
    ),
)
