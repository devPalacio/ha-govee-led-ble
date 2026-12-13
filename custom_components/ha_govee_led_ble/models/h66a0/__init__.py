"""H66A0 TV backlight."""

from ..vocab import (
    COLOUR_MODE_1,
    DIY_ROUTE,
    LAYERED_ROUTE,
    MUSIC_PALETTE,
    PHYSICAL_IC_PAINT,
    POWER_ON_QUERY_2,
    SEGMENT_READS,
    STANDARD_MUSIC_MODES,
    STATE_READS,
    VERSION_READS,
    WIFI_VERSION_READS,
    BlankScreenPolicy,
    BlankScreenTimerChoices,
    Capability,
    Case,
    ConnectRead,
    Control,
    DreamView,
    EffectKind,
    Geometry,
    KelvinRange,
    Model,
    Music,
    MusicMode,
    MusicModeOverride,
    MusicParameterSpec,
    MusicPreset,
    PaletteFamily,
    PaletteSpec,
    PaletteSubstyle,
    ProtocolId,
    Queries,
    Read,
    Recipe,
    RgbicMusicOptions,
    Rule,
    Scenes,
    StandardCommands,
    StandardStatus,
    Video,
    VideoLayout,
    VideoMode,
    VideoSetting,
    When,
    palette_families,
    replace,
)

_FIRST = PaletteSubstyle(0, "first", "First")
_SECOND = PaletteSubstyle(1, "second", "Second")
_EDITOR_ROUTE = replace(DIY_ROUTE, destination_range=(1, 240))

MODEL = Model(
    sku="H66A0",
    protocol_ids=frozenset({ProtocolId(1, 1), ProtocolId(2, 1)}),
    capabilities=frozenset(
        {
            Capability.POWER,
            Capability.VIDEO,
            Capability.MUSIC,
            Capability.SCENE,
            Capability.BRIGHTNESS,
            Capability.RGB,
            Capability.COLOUR_TEMP,
            Capability.SEGMENT_RGB,
            Capability.SEGMENT_BRIGHTNESS,
            Capability.SEGMENT_COLOUR_TEMP,
        }
    ),
    geometry=Geometry(sections=14, lights=90),
    layered_recipe=Recipe.GROUPED_METEORS,
    scenes=Scenes("h66a0", scene_formats=frozenset({0, 1})),
    dreamview=DreamView(max_members=None, enabled=True, same_brightness=True, module_addressed=True),
    music=Music(
        companion_sensitivity_only=True,
        modes=(
            *STANDARD_MUSIC_MODES,
            MusicMode("splash", 132, MusicPreset(MUSIC_PALETTE, {}), counted_palette=True),
            MusicMode("spring", 133, MusicPreset(MUSIC_PALETTE, {}), counted_palette=True),
            MusicMode(
                "painting",
                85,
                MusicPreset(MUSIC_PALETTE, {"colour_change": 1}),
                parameters={
                    "colour_change": MusicParameterSpec(
                        "select", "multi", options=("single", "multi"), wire_values=(0, 1)
                    )
                },
                counted_palette=True,
            ),
            MusicMode(
                "beat",
                169,
                MusicPreset(MUSIC_PALETTE, {"prefix": 1, "direction": 0}),
                parameters={
                    "direction": MusicParameterSpec(
                        "select",
                        "clockwise",
                        options=("clockwise", "counterclockwise", "centre"),
                        wire_values=(0, 1, 2),
                    )
                },
                counted_palette=True,
            ),
            MusicMode("windmill", 120, MusicPreset(MUSIC_PALETTE, {}), palette_range=(2, 8), counted_palette=True),
            MusicMode(
                "flowing_light",
                83,
                MusicPreset(MUSIC_PALETTE, {"direction": 1}),
                parameters={
                    "direction": MusicParameterSpec("select", "right", options=("left", "right"), wire_values=(0, 1))
                },
                counted_palette=True,
            ),
        ),
        recipe=Recipe.RGBIC,
        rgbic=RgbicMusicOptions(
            scaled_piano=True, scaled_day_and_night=True, zero_fountain_pieces=True, include_shiny=False
        ),
        mode_overrides={"energetic": MusicModeOverride(colour_modes=("auto", "specified"), default_colour_mode="auto")},
    ),
    paint=PHYSICAL_IC_PAINT,
    palette=PaletteSpec(
        families=(
            *palette_families(include_music=False),
            PaletteFamily(37, "fill", "Fill", (_FIRST,), supports_multi=False),
            PaletteFamily(38, "confrontation", "Confrontation", (_FIRST, _SECOND), supports_multi=False),
            PaletteFamily(39, "stretch", "Stretch", (_FIRST,), supports_multi=False),
            PaletteFamily(40, "halo", "Halo", (_FIRST, _SECOND), supports_multi=False),
        ),
        combined_speed_min=1,
    ),
    effects={
        EffectKind.PALETTE: _EDITOR_ROUTE,
        EffectKind.PALETTE_COMBINED: _EDITOR_ROUTE,
        EffectKind.PAINTED: _EDITOR_ROUTE,
        EffectKind.LAYERED: replace(LAYERED_ROUTE, default_code=None, fixed_code=2002, layered_ack_prefix=True),
    },
    video=Video(
        modes=(VideoMode("movie", 0), VideoMode("game", 1)),
        layout=VideoLayout.FOUR_STYLE,
        brightness_zones=("left", "top", "right", "bottom"),
        preserve_edge_pair=True,
        sound_effects=True,
        blank_screen=BlankScreenPolicy(2, 10, 300),
        blank_screen_timer_choices=BlankScreenTimerChoices(low_brightness=(*range(10, 60), *range(60, 301, 60))),
        registers=frozenset(
            {
                VideoSetting.HDR_CONTRAST,
                VideoSetting.BLACK_BORDER,
                VideoSetting.BLANK_SCREEN,
                VideoSetting.RELATIVE_BRIGHTNESS,
            }
        ),
    ),
    commands=StandardCommands(kelvin=KelvinRange(2700, 6500)),
    status=StandardStatus(
        segment_group_size=4,
        connect=(
            *VERSION_READS,
            *WIFI_VERSION_READS,
            ConnectRead(Read.PHYSICAL_IC_COUNT),
            *STATE_READS,
            *SEGMENT_READS,
        ),
        queries=Queries(colour_mode=COLOUR_MODE_1, power_on_behaviour=POWER_ON_QUERY_2),
    ),
    controls=frozenset({Control.GRADUAL, Control.POWER_ON_BEHAVIOUR}),
    rules=(
        Rule(
            "older white balance calibration",
            cases=(
                Case(
                    (When(wifi_firmware_below="1.00.22", wifi_hardware_one_of=frozenset({"6.01.00"})),),
                    {"calibrate_white_balance": True},
                ),
            ),
            otherwise={"calibrate_white_balance": False},
        ),
        Rule(
            "read white balance calibration status",
            cases=(Case((When(wifi_firmware_at_least="1.01.16"),), {"controls.white_balance_calibrated": True}),),
            otherwise={"controls.white_balance_calibrated": False},
        ),
    ),
)
