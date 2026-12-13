"""H6139 RGB LED Strip."""

from ..vocab import (
    COLOUR_MODE_1,
    COMPANION_WHOLE_COLOUR,
    EARLY_COMMANDS,
    FLAGGED_WHOLE_COLOUR,
    SINGLE_WHOLE_MUSIC,
    STANDARD_CONFIRM,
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
    brightness_percent,
    rgbic_music,
)

# The device-list click accepts only these exact pairs for a parsed type-39 advertisement.
_TYPE_39_IDS = frozenset({ProtocolId(10, 1), ProtocolId(10, 2)})
_TYPE_39 = When(protocol_ids=_TYPE_39_IDS)
_STANDARD = Writers()
_REGISTER = BrightnessRegister(6, 254)

_DYNAMIC = MusicMode("dynamic", 0x00)
_SOFT = MusicMode("soft", 0x01)
_COMPANIONS = tuple(mode for mode in rgbic_music(1).modes if mode.slug in {"bloom", "shiny"})
_PALETTE_A1 = EffectRoute(Transfer.A1, Start.DIY, destination_range=(1, 240))
_PALETTE_A3 = EffectRoute(Transfer.A3, Start.DIY, destination_range=(1, 240))

MODEL = Model(
    sku="H6139",
    protocol_ids=_TYPE_39_IDS,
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
    commands=StandardCommands(kelvin=KelvinRange(2000, 9000)),
    status=StandardStatus(
        connect=(*VERSION_READS, *STATE_READS),
        polled=(
            PolledRead(Read.POWER, Clock.EVERY_POLL),
            PolledRead(Read.BRIGHTNESS, Clock.STATE),
            PolledRead(Read.COLOUR_MODE, Clock.STATE),
        ),
        mode_colour=True,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    protocol_id_names=("GBK_",),
    music=Music(),
    scenes=Scenes("h6139"),
    palette=PaletteSpec(families=WHOLE_LIGHT_PALETTE.families[:3], basic_speed_min=0, combined_speed_min=0),
    rules=(
        Rule(
            "brightness scale by protocol ID",
            cases=(
                Case(
                    (When(protocol_ids=_TYPE_39_IDS),),
                    {
                        "commands.brightness": brightness_percent,
                        "commands.brightness_reply": brightness_percent,
                        "commands.writers.brightness": _STANDARD.brightness,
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
            "whole-light colour write by product type",
            cases=(Case((_TYPE_39,), {"commands.writers.static_colour": COMPANION_WHOLE_COLOUR}),),
            otherwise={"commands.writers.static_colour": FLAGGED_WHOLE_COLOUR},
        ),
        Rule(
            "whole-light colour reply by product type",
            cases=(Case((_TYPE_39,), {"status.mode_colour_layout": WholeColourLayout.SIGNED_KELVIN}),),
            otherwise={"status.mode_colour_layout": WholeColourLayout.FLAGGED},
        ),
        Rule(
            "palette DIY transfer by protocol type",
            cases=(
                Case(
                    (When(protocol_ids=_TYPE_39_IDS),),
                    {"effects.palette": _PALETTE_A3, "effects.palette_combined": _PALETTE_A3},
                ),
            ),
            otherwise={"effects.palette": _PALETTE_A1, "effects.palette_combined": _PALETTE_A1},
        ),
        Rule(
            "music selector by product type and firmware",
            cases=(
                Case((_TYPE_39,), {"commands.writers.music_selector": _STANDARD.music_selector}),
                Case((When("1.03.00"),), {"commands.writers.music_selector": WHOLE_MUSIC}),
            ),
            otherwise={"commands.writers.music_selector": SINGLE_WHOLE_MUSIC},
        ),
        Rule(
            "music modes by product type and versions",
            cases=(
                Case(
                    (
                        When("2.04.00", "2.01.00", hardware_below="2.02.00", protocol_ids=_TYPE_39_IDS),
                        When("2.04.00", "3.00.00", hardware_below="3.04.00", protocol_ids=_TYPE_39_IDS),
                        When("2.04.00", "3.05.00", hardware_below="4.00.00", protocol_ids=_TYPE_39_IDS),
                    ),
                    {"music.modes": (_DYNAMIC, _SOFT, *_COMPANIONS)},
                ),
                Case((_TYPE_39,), {"music.modes": (_DYNAMIC, _SOFT)}),
                Case((When("1.07.00"),), {"music.modes": (_DYNAMIC, _SOFT, *_COMPANIONS)}),
                Case((When("1.03.00"),), {"music.modes": (_DYNAMIC, _SOFT)}),
            ),
            otherwise={"music.modes": (_DYNAMIC,)},
        ),
        Rule(
            "scene uploads by product type and firmware",
            cases=(Case((_TYPE_39, When("1.03.00")), {"scenes.uploads": True, "scenes.selector_codes": frozenset()}),),
            otherwise={"scenes.uploads": False, "scenes.selector_codes": frozenset({4, 5, 7, 8, 9, 10, 16})},
        ),
    ),
    confirm={**STANDARD_CONFIRM, Capability.RGB: Read.COLOUR_MODE, Capability.COLOUR_TEMP: Read.COLOUR_MODE},
    experimental=True,
    confirmation_issue=705,
)
