"""H60B2 three-head floor lamp."""

from ..vocab import (
    COLOUR_MODE_1,
    DIY_ROUTE,
    MUSIC_PALETTE,
    NATIVE_BODY_SUBTYPE,
    NO_COLOUR,
    PART_COMMANDS,
    Capability,
    ConnectRead,
    Control,
    EffectKind,
    Geometry,
    KelvinRange,
    Model,
    Music,
    MusicMode,
    MusicParameterSpec,
    MusicPreset,
    NativeFamily,
    Part,
    PartDialect,
    ProtocolId,
    Queries,
    Read,
    Scenes,
    SizedPaletteVariant,
    StandardCommands,
    StandardStatus,
    Transfer,
    Writers,
    replace,
)

_PALETTE = MusicPreset(MUSIC_PALETTE, {})
_HEAD = frozenset({Capability.RGB, Capability.COLOUR_TEMP, Capability.SEGMENT_BRIGHTNESS})
_STYLE = MusicPreset(MUSIC_PALETTE, {"style": 0})
_STYLE_PARAMETERS = {"style": MusicParameterSpec("select", "dynamic", options=("dynamic", "soft"), wire_values=(0, 1))}

MODEL = Model(
    sku="H60B2",
    protocol_ids=frozenset({ProtocolId(1, 1)}),
    capabilities=frozenset(
        {
            Capability.POWER,
            Capability.BRIGHTNESS,
            Capability.RGB,
            Capability.COLOUR_TEMP,
            Capability.SEGMENT_RGB,
            Capability.SEGMENT_BRIGHTNESS,
            Capability.SEGMENT_COLOUR_TEMP,
            Capability.MUSIC,
            Capability.SCENE,
        }
    ),
    geometry=Geometry(sections=3),
    parts=(Part("bottom", (1,), 0, _HEAD), Part("middle", (2,), 1, _HEAD), Part("top", (3,), 2, _HEAD)),
    commands=StandardCommands(
        kelvin=KelvinRange(2700, 6500), writers=Writers(part_enable=PART_COMMANDS.indexed_enable)
    ),
    status=StandardStatus(
        connect=(
            ConnectRead(Read.FIRMWARE),
            ConnectRead(Read.HARDWARE, reply_interval=6),
            ConnectRead(Read.POWER),
            ConnectRead(Read.BRIGHTNESS),
            ConnectRead(Read.COLOUR_MODE),
            ConnectRead(Read.PARTS, optional=True),
            ConnectRead(Read.SEGMENTS),
        ),
        segment_group_size=3,
        part_dialect=PartDialect.INDEXED,
        queries=Queries(colour_mode=COLOUR_MODE_1),
    ),
    scenes=Scenes("h60b2", operations=frozenset({0, 1, 2, 3})),
    controls=frozenset({Control.POWER_ON_BEHAVIOUR}),
    music=Music(
        body_format="counted_palette",
        modes=(
            MusicMode("stippling", 0x83, _PALETTE),
            MusicMode("rhythm", 0x4B, _STYLE, parameters=_STYLE_PARAMETERS),
            MusicMode(
                "hopping",
                0x48,
                MusicPreset(MUSIC_PALETTE, {"base_colour": NO_COLOUR, "relative_brightness": 25}),
                parameters={
                    "base_colour": MusicParameterSpec("colour", NO_COLOUR),
                    "relative_brightness": MusicParameterSpec("number", 25, minimum=1, maximum=100),
                },
            ),
            MusicMode("colourful", 0x63, _PALETTE, palette_range=(2, 8)),
            MusicMode("luminous", 0x51, _PALETTE, palette_range=(4, 8)),
            MusicMode("rolling", 0x49, _PALETTE),
            MusicMode("bloom", 0x43, _STYLE, parameters=_STYLE_PARAMETERS, palette_range=(2, 8)),
        ),
    ),
    effects={EffectKind.SIZED_PALETTE: replace(DIY_ROUTE, fixed_code=254)},
    native_families={
        0: NativeFamily(
            EffectKind.SIZED_PALETTE,
            Transfer.A3,
            NATIVE_BODY_SUBTYPE,
            (
                SizedPaletteVariant(0, "Gradient", 2),
                SizedPaletteVariant(1, "Breathe", 1),
                SizedPaletteVariant(2, "Jumping", 2),
                SizedPaletteVariant(3, "Twinkle", 1),
                SizedPaletteVariant(4, "Marquee", 2),
                SizedPaletteVariant(5, "Gleam", 2),
                SizedPaletteVariant(6, "Bloom", 2),
                SizedPaletteVariant(7, "Rainbow", 2),
                SizedPaletteVariant(8, "Graffiti", 2),
                SizedPaletteVariant(9, "Dripping", 1),
            ),
        )
    },
)
