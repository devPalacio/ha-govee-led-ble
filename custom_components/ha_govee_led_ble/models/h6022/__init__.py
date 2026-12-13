"""H6022 whole-lamp declaration under migration."""

from ..vocab import (
    COLOUR_MODE_1,
    DIY_ROUTE,
    MATRIX_SCENE,
    MUSIC_PALETTE,
    PICKER_WHOLE_COLOUR,
    STATE_READS,
    VERSION_READS,
    Capability,
    Clock,
    ConnectRead,
    EffectKind,
    Geometry,
    KelvinRange,
    Model,
    Music,
    MusicMode,
    MusicPreset,
    PaletteFamily,
    PaletteSpec,
    PaletteSubstyle,
    PolledRead,
    ProtocolId,
    Queries,
    Read,
    Scenes,
    StandardCommands,
    StandardStatus,
    Writers,
    replace,
)


def _preset(slug: str, code: int, **settings: int) -> MusicMode:
    return MusicMode(slug, code, MusicPreset(MUSIC_PALETTE, settings), colour_modes=(), default_colour_mode=None)


MODEL = Model(
    sku="H6022",
    protocol_ids=frozenset({ProtocolId(1, 1), ProtocolId(2, 1), ProtocolId(2, 2)}),
    capabilities=frozenset(
        {
            Capability.POWER,
            Capability.BRIGHTNESS,
            Capability.RGB,
            Capability.COLOUR_TEMP,
            Capability.MUSIC,
            Capability.SCENE,
        }
    ),
    geometry=Geometry(sections=1),
    effects={EffectKind.PALETTE: replace(DIY_ROUTE, destination_range=(1, 240))},
    palette=PaletteSpec(
        families=(
            PaletteFamily(5, "breath", "Breath", (PaletteSubstyle(0, "default", "Default"),), supports_multi=False),
            PaletteFamily(
                0,
                "gradual",
                "Gradual",
                (PaletteSubstyle(0, "default", "Default"),),
                supports_multi=False,
                palette_min=2,
            ),
        )
    ),
    scenes=Scenes("h6022", operations=frozenset({0, 1, 2, 3, 5}), native_upload=MATRIX_SCENE),
    commands=StandardCommands(
        kelvin=KelvinRange(2700, 6500), kelvin_direct_rgb=(0, 0, 0), writers=Writers(static_colour=PICKER_WHOLE_COLOUR)
    ),
    music=Music(
        body_format="compact",
        modes=(
            _preset("energetic", 0x39, style=1),
            _preset("rhythm", 0x38, style=1),
            _preset("spectrum", 0x54, gradient=1),
            _preset("rolling", 0x63, gradient=1, direction=0),
            _preset("separation", 0x55, gradient=1),
            _preset("hopping", 0x33, gradient=0, companion=25),
            _preset("fountain", 0x64, gradient=1, direction=0),
            _preset("meteor", 0x65, direction=0),
        ),
    ),
    status=StandardStatus(
        connect=(*VERSION_READS, *STATE_READS, ConnectRead(Read.GRADUAL, optional=True)),
        polled=(
            PolledRead(Read.POWER, Clock.EVERY_POLL),
            PolledRead(Read.BRIGHTNESS, Clock.STATE),
            PolledRead(Read.COLOUR_MODE, Clock.STATE),
        ),
        mode_colour=True,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    experimental=True,
    confirmation_issue=622,
)
