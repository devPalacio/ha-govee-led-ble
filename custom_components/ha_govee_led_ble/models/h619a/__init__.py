"""H619A RGBIC Pro Strip."""

from ..vocab import (
    COLOUR_MODE_1,
    PHYSICAL_IC_PAINT,
    STANDARD_EFFECTS,
    STANDARD_PALETTE,
    Capability,
    Case,
    Control,
    EffectKind,
    EffectRoute,
    Geometry,
    KelvinRange,
    Model,
    Music,
    ProtocolId,
    Queries,
    Recipe,
    Rule,
    Scenes,
    StandardCommands,
    StandardStatus,
    Start,
    Transfer,
    When,
)

MODEL = Model(
    sku="H619A",
    protocol_ids=frozenset({ProtocolId(2, 1)}),
    capabilities=frozenset(
        {
            Capability.POWER,
            Capability.BRIGHTNESS,
            Capability.RGB,
            Capability.COLOUR_TEMP,
            Capability.SCENE,
            Capability.MUSIC,
            Capability.SEGMENT_RGB,
            Capability.SEGMENT_BRIGHTNESS,
            Capability.SEGMENT_COLOUR_TEMP,
        }
    ),
    geometry=Geometry(sections=10, lights=20, fit_layered=True),
    commands=StandardCommands(kelvin=KelvinRange(2000, 9000)),
    status=StandardStatus(segment_group_size=3, retained_palette=True, queries=Queries(colour_mode=COLOUR_MODE_1)),
    music=Music(recipe=Recipe.RGBIC),
    scenes=Scenes("h619a"),
    effects={
        **STANDARD_EFFECTS,
        EffectKind.LAYERED: EffectRoute(Transfer.A3, Start.SCENE, default_code=402),
    },
    paint=PHYSICAL_IC_PAINT,
    palette=STANDARD_PALETTE,
    layered_recipe=Recipe.RGBIC,
    controls=frozenset({Control.GRADUAL}),
    rules=(
        Rule(
            "scene format 1",
            cases=(Case((When("1.06.00", "1.00.02"),), {"scenes.scene_formats": frozenset({0, 1})}),),
            otherwise={"scenes.scene_formats": frozenset({0})},
        ),
    ),
)
