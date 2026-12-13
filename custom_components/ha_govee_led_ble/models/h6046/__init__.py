"""H6046 TV light bars."""

from ..vocab import (
    BLUE,
    COMBINED_PARTS,
    DIY_ROUTE,
    GREEN,
    MUSIC_PALETTE,
    PAIRED_MUSIC,
    RED,
    SEGMENT_READS,
    STATE_READS,
    SWAP_PARTS,
    VERSION_READS,
    Capability,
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
    Part,
    ProtocolId,
    Read,
    Scenes,
    StandardCommands,
    StandardStatus,
    Writers,
    replace,
)

_LEFT = (1, 2, 3, 4, 5)
_RIGHT = (6, 7, 8, 9, 10)
_PART_CAPABILITIES = frozenset({Capability.RGB, Capability.COLOUR_TEMP, Capability.SEGMENT_BRIGHTNESS})
_TARGETS = {"left_bar": 0x01, "right_bar": 0x10}
_DEFAULT = (PaletteSubstyle(0, "default", "Default"),)

MODEL = Model(
    sku="H6046",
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
    geometry=Geometry(sections=10),
    commands=StandardCommands(
        kelvin=KelvinRange(2000, 9000),
        writers=Writers(music_selector=PAIRED_MUSIC, part_mask=COMBINED_PARTS, swap_parts=SWAP_PARTS),
    ),
    status=StandardStatus(
        segment_group_size=4,
        connect=(*VERSION_READS, *STATE_READS, ConnectRead(Read.PARTS), *SEGMENT_READS),
        retained_palette=True,
        kelvin_bars=(_LEFT, _RIGHT),
    ),
    parts=(Part("left_bar", _LEFT, 0, _PART_CAPABILITIES), Part("right_bar", _RIGHT, 4, _PART_CAPABILITIES)),
    scenes=Scenes("h6046", scene_formats=frozenset({0, 1})),
    music=Music(
        modes=(
            MusicMode("energetic", 0x05, colour_targets=_TARGETS),
            MusicMode("rhythm", 0x03, supports_calm=True, colour_targets=_TARGETS),
            MusicMode("impact", 0x08, colour_targets=_TARGETS),
            MusicMode("spray", 0x09, colour_targets=_TARGETS),
            MusicMode("beat", 0x49, MusicPreset((RED, GREEN, BLUE), {}), palette_range=(2, 8)),
            MusicMode("torch", 0x50, MusicPreset(MUSIC_PALETTE, {})),
            MusicMode("rainbow_ring", 0x51, MusicPreset(MUSIC_PALETTE, {}), palette_range=(6, 8)),
            MusicMode("glitter", 0x52, MusicPreset(MUSIC_PALETTE, {})),
        )
    ),
    effects={
        EffectKind.PALETTE: replace(DIY_ROUTE, default_code=254),
        EffectKind.PALETTE_COMBINED: replace(DIY_ROUTE, default_code=254),
    },
    palette=PaletteSpec(
        families=(
            PaletteFamily(0, "fade", "Fade", _DEFAULT),
            PaletteFamily(1, "jumping", "Jumping", _DEFAULT),
            PaletteFamily(5, "breathe", "Breathe", _DEFAULT),
            PaletteFamily(2, "blinking", "Blinking", _DEFAULT),
            PaletteFamily(13, "aurora", "Aurora", _DEFAULT),
            PaletteFamily(11, "snow", "Snow", _DEFAULT),
            PaletteFamily(8, "stream", "Stream", _DEFAULT),
            PaletteFamily(10, "chase", "Chase", _DEFAULT),
            PaletteFamily(9, "flow", "Flow", _DEFAULT),
        ),
        combined_speed_min=1,
    ),
)
