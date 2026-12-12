"""H618A RGBIC Strip Lights."""

from ..vocab import (
    COLOUR_MODE_1,
    PHYSICAL_IC_PAINT,
    STANDARD_EFFECTS,
    STANDARD_PALETTE,
    Capability,
    Case,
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
    When,
)

_CHIP_3 = When(hardware_at_least="3.00.00", protocol_ids=frozenset({ProtocolId(3, 1)}))

MODEL = Model(
    sku="H618A",
    protocol_ids=frozenset({ProtocolId(2, 1), ProtocolId(3, 1)}),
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
    geometry=Geometry(sections=15, lights=15, fit_layered=True),
    commands=StandardCommands(kelvin=KelvinRange(2000, 9000)),
    status=StandardStatus(retained_palette=True, queries=Queries(colour_mode=COLOUR_MODE_1)),
    music=Music(recipe=Recipe.RGBIC),
    scenes=Scenes("h618a"),
    effects=STANDARD_EFFECTS,
    paint=PHYSICAL_IC_PAINT,
    palette=STANDARD_PALETTE,
    layered_recipe=Recipe.RGBIC,
    rules=(
        Rule(
            "segment read-back. Deviation: four per page observed on 3/1 hardware 3.08.01, firmware 1.00.11; the "
            "reference reads three",
            cases=(Case((_CHIP_3,), {"status.segment_group_size": 4}),),
            otherwise={"status.segment_group_size": 3},
        ),
        Rule(
            "scene format 1. Deviation: accepted on 3/1 hardware 3.08.01, firmware 1.00.11 despite 1.00.11 < 1.06.00",
            cases=(Case((When("1.06.00", "1.00.02"), _CHIP_3), {"scenes.scene_formats": frozenset({0, 1})}),),
            otherwise={"scenes.scene_formats": frozenset({0})},
        ),
    ),
)
