"""H6179 RGB TV Backlight."""

from ..vocab import (
    COLOUR_MODE_1,
    EARLY_COMMANDS,
    STATE_READS,
    VERSION_READS,
    WHOLE_COLOUR,
    WHOLE_LIGHT_PALETTE,
    WHOLE_MUSIC,
    BrightnessRegister,
    Capability,
    Clock,
    Control,
    EffectKind,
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
    Scenes,
    StandardCommands,
    StandardStatus,
    Start,
    Transfer,
    WholeColourLayout,
    Writers,
)

_BRIGHTNESS = BrightnessRegister(20, 254)
_PALETTE_ROUTE = EffectRoute(Transfer.A1, Start.DIY, fixed_code=0)

MODEL = Model(
    sku="H6179",
    protocol_ids=frozenset({ProtocolId(1, 1)}),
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
    commands=StandardCommands(
        brightness=_BRIGHTNESS.to_wire,
        brightness_reply=_BRIGHTNESS.from_wire,
        kelvin=KelvinRange(2000, 9000),
        writers=Writers(
            brightness=EARLY_COMMANDS.brightness,
            static_colour=WHOLE_COLOUR,
            music_selector=WHOLE_MUSIC,
        ),
    ),
    status=StandardStatus(
        connect=(*VERSION_READS, *STATE_READS),
        polled=(
            PolledRead(Read.POWER, Clock.EVERY_POLL),
            PolledRead(Read.BRIGHTNESS, Clock.STATE),
            PolledRead(Read.COLOUR_MODE, Clock.STATE),
        ),
        mode_colour=True,
        mode_colour_layout=WholeColourLayout.SIGNED_KELVIN,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    music=Music(modes=(MusicMode("dynamic", 0), MusicMode("soft", 1))),
    scenes=Scenes("h6179", uploads=False, selector_codes=frozenset({4, 5, 7, 8, 9, 10, 16})),
    effects={EffectKind.PALETTE: _PALETTE_ROUTE, EffectKind.PALETTE_COMBINED: _PALETTE_ROUTE},
    palette=PaletteSpec(
        families=WHOLE_LIGHT_PALETTE.families[:3],
        basic_speed_min=0,
        combined_speed_min=0,
    ),
    controls=frozenset({Control.CURRENT_LIMIT}),
    experimental=True,
    confirmation_issue=448,
)
