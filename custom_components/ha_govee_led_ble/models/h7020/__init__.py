"""H7020 outdoor bulb strings."""

from ..vocab import (
    COLOUR_MODE_1,
    MUSIC_SELECTOR_DYNAMIC_RHYTHM,
    SEGMENT_READS,
    STANDARD_EFFECTS,
    STANDARD_MUSIC_MODES,
    STANDARD_PALETTE,
    STATE_READS,
    VERSION_READS,
    Capability,
    Case,
    Clock,
    ConfiguredStrings,
    ConnectRead,
    Control,
    EffectKind,
    EffectRoute,
    Geometry,
    KelvinRange,
    LayeredAreaSpec,
    LayeredBrightnessBlock,
    LayeredDistributionSpec,
    LayeredLayerSpec,
    LayeredMovementSpec,
    LayeredPreset,
    LayeredSelectionSpec,
    Model,
    Music,
    PolledRead,
    ProtocolId,
    Queries,
    Read,
    Rule,
    Scenes,
    SectionLayout,
    StandardCommands,
    StandardStatus,
    Start,
    Transfer,
    When,
    Writers,
    palette_families,
    replace,
)

_IDS = frozenset({ProtocolId(1, 1), ProtocolId(2, 1)})
_IDENTITY_READS = (*VERSION_READS, ConnectRead(Read.CONFIGURED_STRINGS))

_SPIN_PALETTES = (
    ((255, 140, 7), (255, 254, 7), (97, 254, 8), (7, 254, 174), (7, 186, 254)),
    ((255, 140, 7), (255, 254, 7), (255, 94, 7), (255, 6, 61), (255, 6, 211), (180, 6, 254)),
    ((255, 140, 7), (255, 254, 7), (8, 255, 170), (6, 218, 254), (8, 125, 254), (215, 6, 255)),
    ((255, 140, 7), (255, 254, 7), (255, 6, 133), (245, 7, 255), (86, 102, 255), (7, 162, 255)),
    ((255, 140, 7), (255, 254, 7), (241, 80, 255), (7, 105, 255), (8, 255, 145), (8, 255, 15)),
)
_STILL = LayeredMovementSpec(0, 0, False, False, 128)
_ALL = LayeredSelectionSpec(0, 0, 1)
_SPIN = tuple(
    LayeredLayerSpec(
        area=LayeredAreaSpec(index * 2, 2),
        brightness_gradient=True,
        brightness_blocks=(LayeredBrightnessBlock(10, 128, 10, 3, 255, scope),),
        colour_retention=20,
        colour_speed=speed,
        distribution=LayeredDistributionSpec(False, 0),
        overall_movement=_STILL,
        palette=colours,
        priority=0,
        selected_movement=LayeredMovementSpec(direction, 0, True, True, 248),
        selection=_ALL,
    )
    for index, (colours, scope, speed, direction) in enumerate(
        zip(_SPIN_PALETTES, (126, 24, 25, 25, 25), (243, 243, 242, 243, 243), (1, 3, 1, 3, 1), strict=True)
    )
)
_RIBBON_COLOURS = ((255, 127, 0), (255, 255, 0), (0, 255, 0), (0, 255, 255), (0, 0, 255))
_RIBBON = (
    LayeredLayerSpec(
        area=LayeredAreaSpec(0, 0),
        brightness_gradient=True,
        brightness_blocks=(LayeredBrightnessBlock(0, 202, 0, 0, 255, 25),) * 2,
        colour_retention=10,
        colour_speed=202,
        distribution=LayeredDistributionSpec(False, 2),
        overall_movement=replace(_STILL, speed=0),
        palette=((255, 56, 0), *_RIBBON_COLOURS),
        priority=4,
        selected_movement=_STILL,
        selection=LayeredSelectionSpec(2, 10, 5),
    ),
    LayeredLayerSpec(
        area=LayeredAreaSpec(0, 0),
        brightness_gradient=True,
        brightness_blocks=(LayeredBrightnessBlock(20, 202, 20, 0, 196, 116),),
        colour_retention=10,
        colour_speed=202,
        distribution=LayeredDistributionSpec(False, 0),
        overall_movement=_STILL,
        palette=((255, 15, 7), *_RIBBON_COLOURS),
        priority=1,
        selected_movement=_STILL,
        selection=_ALL,
    ),
)

_SUPPORTED: dict[str, object] = {
    "capabilities": frozenset(
        {
            Capability.POWER,
            Capability.BRIGHTNESS,
            Capability.RGB,
            Capability.COLOUR_TEMP,
            Capability.SEGMENT_RGB,
            Capability.SEGMENT_BRIGHTNESS,
            Capability.SEGMENT_COLOUR_TEMP,
            Capability.SCENE,
            Capability.MUSIC,
        }
    ),
    "controls": frozenset({Control.CONFIGURED_STRINGS, Control.POWER_ON_BEHAVIOUR}),
    "effects": {
        EffectKind.PALETTE: STANDARD_EFFECTS[EffectKind.PALETTE],
        EffectKind.PALETTE_COMBINED: STANDARD_EFFECTS[EffectKind.PALETTE_COMBINED],
        EffectKind.LAYERED: EffectRoute(Transfer.A3, Start.DIY, default_code=24, layered_ack_prefix=True),
    },
    "layered_presets": (
        LayeredPreset(17, "Spin 1", "advanced", _SPIN, scene_code=508),
        LayeredPreset(
            18,
            "Spin 2",
            "advanced",
            tuple(
                replace(
                    layer,
                    selected_movement=replace(layer.selected_movement, direction=4 - layer.selected_movement.direction),
                )
                for layer in _SPIN
            ),
            scene_code=508,
        ),
        LayeredPreset(19, "Ribbon", "advanced", _RIBBON, scene_code=509),
    ),
    "music": Music(modes=STANDARD_MUSIC_MODES),
    "palette": replace(STANDARD_PALETTE, families=palette_families(include_music=False), combined_speed_min=1),
    "scenes": Scenes("h7020", scene_formats=frozenset({0, 1})),
    "status": StandardStatus(
        segment_group_size=3,
        connect=(*_IDENTITY_READS, *STATE_READS, *SEGMENT_READS, ConnectRead(Read.GRADUAL, optional=True)),
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
}
_BASE_CAPABILITIES = frozenset({Capability.POWER, Capability.BRIGHTNESS})
_BASE_STATUS = StandardStatus(
    connect=(*_IDENTITY_READS, ConnectRead(Read.POWER), ConnectRead(Read.BRIGHTNESS)),
    polled=(PolledRead(Read.POWER, Clock.EVERY_POLL), PolledRead(Read.BRIGHTNESS, Clock.STATE)),
)
MODEL = Model(
    sku="H7020",
    protocol_ids=_IDS,
    capabilities=_BASE_CAPABILITIES,
    geometry=Geometry(SectionLayout(1, 30, max_lights=30), lights=30, configured_strings=ConfiguredStrings(15, 2)),
    commands=StandardCommands(
        kelvin=KelvinRange(2000, 9000),
        kelvin_direct_rgb=(0, 0, 0),
        writers=Writers(music_selector=MUSIC_SELECTOR_DYNAMIC_RHYTHM),
        boolean_power_on=True,
    ),
    status=_BASE_STATUS,
    rules=(
        Rule(
            "Outdoor bulb string admission requires protocol 1/1 or 2/1",
            cases=(Case((When(protocol_ids=_IDS),), _SUPPORTED),),
            otherwise={
                "capabilities": _BASE_CAPABILITIES,
                "controls": frozenset(),
                "effects": {},
                "layered_presets": (),
                "music": None,
                "palette": None,
                "scenes": None,
                "status": _BASE_STATUS,
            },
        ),
    ),
)
