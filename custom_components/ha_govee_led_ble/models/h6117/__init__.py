"""H6117 Experimental strip."""

from ..vocab import (
    BLUE,
    COLOUR_MODE_1,
    COLOUR_SEGMENTS,
    EARLY_COMMANDS,
    FLAGGED_WHOLE_COLOUR,
    MASKED_COLOUR,
    MASKED_MUSIC,
    MUSIC_PALETTE,
    PHYSICAL_IC_PAINT,
    PLAIN_MUSIC,
    STANDARD_MUSIC_MODES,
    STANDARD_PALETTE,
    STANDARD_POLLED,
    STANDARD_READS,
    STATE_READS,
    VERSION_READS,
    BrightnessRegister,
    Capability,
    Case,
    Clock,
    EffectRoute,
    Geometry,
    KelvinRange,
    LayeredMovementSpec,
    LayeredPreset,
    Model,
    Music,
    MusicMode,
    Pacing,
    PolledRead,
    ProtocolId,
    Queries,
    Read,
    Recipe,
    Rule,
    Scenes,
    StandardCommands,
    StandardStatus,
    Start,
    Transfer,
    When,
    WholeColourLayout,
    bloom_layers,
    brightness_block,
    meteor_layers,
    preset_layer,
    replace,
    shower_layers,
    stack_layers,
)

_EARLY_IDS = frozenset({ProtocolId(1, 1), ProtocolId(1, 2)})
_LATER_IDS = frozenset({ProtocolId(2, 1), ProtocolId(2, 2), ProtocolId(3, 1)})
_LIGHTS = 50
_NORMAL_SCENE = 2002
_COMMANDS = StandardCommands(kelvin=KelvinRange(2000, 9000))
_BRIGHTNESS = BrightnessRegister(6, 254)
_A1_PALETTE = EffectRoute(Transfer.A1, Start.DIY, default_code=24)
_A3_PALETTE = EffectRoute(Transfer.A3, Start.DIY, default_code=24)
_BRILLIANT = (
    preset_layer(
        palette=(BLUE,),
        selection=(0, 0, 1),
        brightness_blocks=brightness_block(0, 0, 0, 1, 25, 25),
        colour_speed=250,
        colour_retention=0,
        distribution=(False, 2),
    ),
    preset_layer(
        palette=MUSIC_PALETTE[::2],
        selection=(2, 10, 5),
        brightness_blocks=brightness_block(0, 200, 0, 1, 255, 25),
        colour_speed=250,
        colour_retention=10,
        distribution=(False, 2),
        priority=1,
    ),
    preset_layer(
        palette=MUSIC_PALETTE[1::2],
        selection=(2, 30, 10),
        brightness_blocks=brightness_block(0, 200, 0, 1, 255, 25),
        colour_speed=250,
        colour_retention=10,
        distribution=(False, 1),
        priority=2,
    ),
)
_STAR_MAX = max(1, min(25, _LIGHTS * 2 // 5))
_SKY = tuple(
    preset_layer(
        palette=palette,
        selection=(2, _STAR_MAX, 1),
        brightness_blocks=brightness_block(retention, 200, retention, 1, 255, low),
        colour_speed=200,
        colour_retention=50,
        distribution=(False, 2),
        selected_movement=LayeredMovementSpec(0, 0, False, False, 0),
        priority=priority,
    )
    for palette, retention, low, priority in ((MUSIC_PALETTE[::2], 50, 0, 1), (MUSIC_PALETTE[1::2], 20, 50, 0))
)
_SHINE = (
    preset_layer(
        palette=MUSIC_PALETTE,
        selection=(2, 20, 10),
        brightness_blocks=brightness_block(0, 240, 0, 0, 255, 0),
        colour_speed=240,
        colour_retention=0,
        distribution=(False, 1),
        brightness_gradient=True,
        selected_movement=LayeredMovementSpec(0, 0, False, False, 240),
        overall_movement=LayeredMovementSpec(0, 1, True, False, 240),
        priority=1,
    ),
    preset_layer(
        palette=(BLUE,),
        selection=(1, 0, 0),
        brightness_blocks=brightness_block(0, 0, 0, 0, 20, 20),
        colour_speed=0,
        colour_retention=50,
    ),
)
_METEOR, _METEOR_REVERSE = meteor_layers()
_SHOWER, _SHOWER_REVERSE = shower_layers(_LIGHTS)
_BLOOM, _BLOOM_REVERSE, _BLOOM_OUT = bloom_layers(_LIGHTS)
_STACK, _STACK_REVERSE = stack_layers()
_NORMAL_PRESETS = tuple(
    LayeredPreset(identifier, name, "advanced", layers, _NORMAL_SCENE)
    for identifier, name, layers in (
        (20, "Brilliant / Colorful 1", tuple(replace(layer, colour_retention=50) for layer in _BRILLIANT)),
        (21, "Brilliant / Colorful 2", _BRILLIANT),
        (22, "Colorful Sky", _SKY),
        (23, "Meteor 1", _METEOR),
        (24, "Meteor 2", _METEOR_REVERSE),
        (25, "Meteor Shower 1", _SHOWER),
        (26, "Meteor Shower 2", _SHOWER_REVERSE),
        (27, "Shine", _SHINE),
        (28, "Bloom 1", _BLOOM),
        (29, "Bloom 2", _BLOOM_REVERSE),
        (30, "Bloom 3", _BLOOM_OUT),
        (31, "Stack 1", _STACK),
        (32, "Stack 2", _STACK_REVERSE),
    )
)
_RGB_SCENE_CODES = frozenset({0, 1, 4, 5, 7, 8, 9, 15})
_RGBIC_SCENE_CODES = frozenset({0, 1, 4, 5, 7, 8, 9, 10, 15, 16, 21, 22})

MODEL = Model(
    sku="H6117",
    protocol_ids=_EARLY_IDS | _LATER_IDS,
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
    geometry=Geometry(sections=1, lights=_LIGHTS),
    commands=_COMMANDS,
    status=StandardStatus(queries=Queries(colour_mode=COLOUR_MODE_1)),
    music=Music(),
    scenes=Scenes(
        "h6117",
        scene_formats=frozenset({0, 1}),
    ),
    palette=STANDARD_PALETTE,
    rules=(
        Rule(
            "local scene controller roster",
            cases=(Case((When(hardware_at_least="1.00.02"),), {"scenes.selector_codes": _RGBIC_SCENE_CODES}),),
            otherwise={"scenes.selector_codes": _RGB_SCENE_CODES},
        ),
        Rule(
            "logical colour sections and their read-back",
            cases=(
                Case(
                    (When(hardware_at_least="1.00.02"), When(firmware_at_least="1.03.18")),
                    {
                        "geometry.sections": 15,
                        "capabilities.segment_rgb": True,
                        "capabilities.segment_colour_temp": True,
                        "status.connect": STANDARD_READS,
                        "status.polled": STANDARD_POLLED,
                        "status.mode_colour": False,
                        "status.mode_colour_layout": None,
                    },
                ),
            ),
            otherwise={
                "geometry.sections": 1,
                "capabilities.segment_rgb": False,
                "capabilities.segment_colour_temp": False,
                "status.connect": (*VERSION_READS, *STATE_READS),
                "status.polled": (
                    PolledRead(Read.POWER, Clock.EVERY_POLL),
                    PolledRead(Read.BRIGHTNESS, Clock.STATE),
                    PolledRead(Read.COLOUR_MODE, Clock.STATE),
                ),
                "status.mode_colour": True,
                "status.mode_colour_layout": WholeColourLayout.FLAGGED,
            },
        ),
        Rule(
            "normal colour controller",
            cases=(
                Case(
                    (When("1.06.00", "1.00.02"),),
                    {"commands.writers.static_colour": _COMMANDS.writers.static_colour},
                ),
                Case(
                    (When(hardware_at_least="1.00.02"), When(firmware_at_least="1.03.18")),
                    {"commands.writers.static_colour": MASKED_COLOUR},
                ),
            ),
            otherwise={"commands.writers.static_colour": FLAGGED_WHOLE_COLOUR},
        ),
        Rule(
            "Telink brightness register",
            cases=(
                Case(
                    (When(hardware_at_least="1.00.00", hardware_below="2.00.00"),),
                    {
                        "commands.brightness": _BRIGHTNESS.to_wire,
                        "commands.brightness_reply": _BRIGHTNESS.from_wire,
                        "commands.writers.brightness": EARLY_COMMANDS.brightness,
                    },
                ),
            ),
            otherwise={
                "commands.brightness": _COMMANDS.brightness,
                "commands.brightness_reply": _COMMANDS.brightness_reply,
                "commands.writers.brightness": _COMMANDS.writers.brightness,
            },
        ),
        Rule(
            "part-brightness support",
            cases=(
                Case(
                    (
                        When("1.06.00", "1.00.02"),
                        When(hardware_at_least="1.00.02", protocol_ids=_LATER_IDS),
                    ),
                    {
                        "capabilities.segment_brightness": True,
                        "status.segment_group_size": 3,
                        "status.queries.segments": Queries().segments,
                        "effects.painted": EffectRoute(Transfer.A3, Start.DIY, default_code=800),
                        "paint": PHYSICAL_IC_PAINT,
                    },
                ),
            ),
            otherwise={
                "capabilities.segment_brightness": False,
                "status.segment_group_size": 4,
                "status.queries.segments": COLOUR_SEGMENTS,
                "effects.painted": None,
                "paint": None,
            },
        ),
        Rule(
            "active music controller",
            cases=(
                Case(
                    (When(hardware_at_least="1.00.02", protocol_ids=_EARLY_IDS),),
                    {
                        "commands.writers.music_selector": MASKED_MUSIC,
                        "music.modes": (
                            MusicMode("energetic", 16, colour_modes=(), default_colour_mode=None),
                            MusicMode("rhythm", 17, supports_calm=True),
                            MusicMode("spectrum", 18),
                            MusicMode("rolling", 19),
                        ),
                    },
                ),
                Case(
                    (When(hardware_at_least="1.00.02", protocol_ids=_LATER_IDS),),
                    {
                        "commands.writers.music_selector": _COMMANDS.writers.music_selector,
                        "music.modes": STANDARD_MUSIC_MODES,
                    },
                ),
            ),
            otherwise={
                "commands.writers.music_selector": PLAIN_MUSIC,
                "music.modes": (
                    MusicMode("energetic", 0, colour_modes=(), default_colour_mode=None),
                    MusicMode("rhythm", 3, colour_modes=(), default_colour_mode=None),
                    MusicMode("spectrum", 1, colour_modes=("specified",), default_colour_mode="specified"),
                    MusicMode("rolling", 2, colour_modes=("specified",), default_colour_mode="specified"),
                ),
            },
        ),
        Rule(
            "companion music admission",
            cases=(
                Case(
                    (
                        When("1.07.00", "1.00.02", protocol_ids=_EARLY_IDS),
                        When("2.04.00", "2.01.00", hardware_below="2.02.00", protocol_ids=_LATER_IDS),
                        When("3.01.00", "3.00.00", hardware_below="3.04.00", protocol_ids=_LATER_IDS),
                        When("3.01.00", "3.05.00", hardware_below="4.00.00", protocol_ids=_LATER_IDS),
                    ),
                    {"music.recipe": Recipe.RGBIC},
                ),
            ),
            otherwise={"music.recipe": None},
        ),
        Rule(
            "hardware screen palette roster",
            cases=(Case((When(hardware_at_least="1.00.02"),), {"palette.families": STANDARD_PALETTE.families}),),
            otherwise={
                "palette.families": tuple(
                    replace(family, supports_multi=None) if family.supports_multi else family
                    for family in STANDARD_PALETTE.families
                    if family.code in {0, 1, 2, 3, 4}
                ),
            },
        ),
        Rule(
            "legacy mixed palette admission",
            cases=(Case((When(firmware_at_least="1.02.03"),), {"palette.multi_families": frozenset({0, 1, 2, 3})}),),
            otherwise={"palette.multi_families": frozenset()},
        ),
        Rule(
            "normal palette upload transport",
            cases=(
                Case(
                    (When(protocol_ids=_LATER_IDS),),
                    {"effects.palette": _A3_PALETTE, "effects.palette_combined": _A3_PALETTE},
                ),
            ),
            otherwise={"effects.palette": _A1_PALETTE, "effects.palette_combined": _A1_PALETTE},
        ),
        Rule(
            "normal template DIY version",
            cases=(
                Case(
                    (When("1.04.00", "1.00.02"), When(hardware_at_least="1.00.02", protocol_ids=_LATER_IDS)),
                    {
                        "effects.layered": EffectRoute(Transfer.A3, Start.SCENE, default_code=_NORMAL_SCENE),
                        "layered_presets": _NORMAL_PRESETS,
                    },
                ),
            ),
            otherwise={"effects.layered": None, "layered_presets": ()},
        ),
        Rule(
            "BLE scene upload admission",
            cases=(Case((When("1.04.00", "1.00.02"),), {"scenes.uploads": True}),),
            otherwise={"scenes.uploads": False},
        ),
        Rule(
            "RGBIC power-off memory setting admission",
            cases=(
                Case(
                    (When(hardware_at_least="1.00.02", protocol_ids=frozenset({ProtocolId(3, 1)})),),
                    {"controls.power_on_behaviour": True},
                ),
            ),
            otherwise={"controls.power_on_behaviour": False},
        ),
    ),
    pacing=Pacing(write_delay=0.12),
    experimental=True,
    confirmation_issue=537,
)
