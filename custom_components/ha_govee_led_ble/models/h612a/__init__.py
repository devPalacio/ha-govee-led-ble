"""H612A RGBIC+W Strip Light."""

from ..vocab import (
    COLOUR_MODE_1,
    PHYSICAL_IC_PAINT,
    SEGMENT_READS,
    STANDARD_EFFECTS,
    STANDARD_PALETTE,
    STATE_READS,
    VERSION_READS,
    Capability,
    ConnectRead,
    Control,
    Geometry,
    KelvinRange,
    Model,
    Music,
    ProtocolId,
    Queries,
    Read,
    Recipe,
    Scenes,
    SectionLayout,
    StandardCommands,
    StandardStatus,
)

MODEL = Model(
    sku="H612A",
    protocol_ids=frozenset({ProtocolId(1, 1), ProtocolId(1, 2), ProtocolId(2, 1)}),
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
    geometry=Geometry(SectionLayout(per_section=2, max_sections=10), lights=20, fit_layered=True),
    commands=StandardCommands(kelvin=KelvinRange(2700, 6500)),
    status=StandardStatus(
        segment_group_size=4,
        connect=(*VERSION_READS, ConnectRead(Read.PHYSICAL_IC_COUNT), *STATE_READS, *SEGMENT_READS),
        retained_palette=True,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    music=Music(recipe=Recipe.RGBIC),
    scenes=Scenes("h612a", scene_formats=frozenset({0, 1})),
    effects=STANDARD_EFFECTS,
    paint=PHYSICAL_IC_PAINT,
    palette=STANDARD_PALETTE,
    layered_recipe=Recipe.RGBIC,
    controls=frozenset({Control.POWER_ON_BEHAVIOUR, Control.GRADUAL, Control.LIGHT_COUNT}),
)
