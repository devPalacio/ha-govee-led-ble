"""H70C2 RGBIC string lights."""

from ..vocab import (
    COLOUR_MODE_1,
    GRAFFITI_MUSIC_MODE,
    PHYSICAL_IC_PAINT,
    SPRAWL_MUSIC_MODE,
    STANDARD_EFFECTS,
    STANDARD_PALETTE,
    Capability,
    Case,
    Control,
    KelvinRange,
    Model,
    PaletteFamily,
    PaletteSubstyle,
    ProtocolId,
    Queries,
    Rule,
    SceneGeometry,
    Scenes,
    StandardCommands,
    StandardStatus,
    When,
    music_with_parameters,
    replace,
    rgbic_layered_presets,
    rgbic_music,
)

_LIGHTS = 200
_MUSIC = music_with_parameters(rgbic_music(_LIGHTS), _LIGHTS)
_EXTENDED_MUSIC = music_with_parameters(
    replace(_MUSIC, modes=(*_MUSIC.modes, SPRAWL_MUSIC_MODE, GRAFFITI_MUSIC_MODE)),
    _LIGHTS,
)
_EXTENDED_PALETTE = replace(
    STANDARD_PALETTE,
    families=(
        *STANDARD_PALETTE.families,
        PaletteFamily(
            138,
            "stacking",
            "Stacking",
            (
                PaletteSubstyle(9, "clockwise", "Clockwise"),
                PaletteSubstyle(10, "counter_clockwise", "Counterclockwise"),
            ),
        ),
        PaletteFamily(
            139,
            "colorful",
            "Colorful",
            (
                PaletteSubstyle(9, "clockwise", "Clockwise"),
                PaletteSubstyle(10, "counter_clockwise", "Counterclockwise"),
            ),
        ),
        PaletteFamily(
            140,
            "strike",
            "Strike",
            (PaletteSubstyle(0, "default", "Default"),),
            supports_multi=False,
            layout="strike",
            tail=(20, 80),
        ),
    ),
)

MODEL = Model(
    sku="H70C2",
    protocol_ids=frozenset({ProtocolId(1, 1), ProtocolId(2, 1)}),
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
    commands=StandardCommands(segments=10, kelvin=KelvinRange(2000, 9000)),
    status=StandardStatus(
        segment_group_size=4,
        retained_palette=True,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    scenes=Scenes("h70c2", scene_formats=frozenset({0, 1}), geometry=SceneGeometry(physical_ic_count=_LIGHTS)),
    effects=STANDARD_EFFECTS,
    paint=PHYSICAL_IC_PAINT,
    layered_presets=rgbic_layered_presets(_LIGHTS),
    lights=_LIGHTS,
    controls=frozenset({Control.POWER_ON_BEHAVIOUR, Control.GRADUAL}),
    rules=(
        Rule(
            "music modes",
            cases=(Case((When("1.00.09"),), {"music": _EXTENDED_MUSIC}),),
            otherwise={"music": _MUSIC},
        ),
        Rule(
            "palette families",
            cases=(Case((When("1.00.14"),), {"palette": _EXTENDED_PALETTE}),),
            otherwise={"palette": STANDARD_PALETTE},
        ),
    ),
    experimental=True,
    confirmation_issue=795,
)
