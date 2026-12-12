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
    EffectKind,
    Geometry,
    KelvinRange,
    Model,
    Music,
    PaletteFamily,
    PaletteSubstyle,
    ProtocolId,
    Queries,
    Recipe,
    RgbicMusicOptions,
    Rule,
    Scenes,
    StandardCommands,
    StandardStatus,
    When,
    replace,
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
    geometry=Geometry(sections=10, lights=200, fit_layered=True),
    commands=StandardCommands(kelvin=KelvinRange(2000, 9000)),
    status=StandardStatus(
        segment_group_size=4,
        retained_palette=True,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    music=Music(
        recipe=Recipe.RGBIC,
        rgbic=RgbicMusicOptions(scaled_piano=True, scaled_day_and_night=True),
    ),
    scenes=Scenes("h70c2", scene_formats=frozenset({0, 1})),
    effects={
        **STANDARD_EFFECTS,
        EffectKind.LAYERED: replace(STANDARD_EFFECTS[EffectKind.LAYERED], default_code=402),
    },
    paint=PHYSICAL_IC_PAINT,
    layered_recipe=Recipe.RGBIC,
    controls=frozenset({Control.POWER_ON_BEHAVIOUR, Control.GRADUAL}),
    rules=(
        Rule(
            "music modes",
            cases=(Case((When("1.00.09"),), {"music.modes": (SPRAWL_MUSIC_MODE, GRAFFITI_MUSIC_MODE)}),),
            otherwise={"music.modes": ()},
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
