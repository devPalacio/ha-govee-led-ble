"""Shared model data for paint and palette authoring."""

from dataclasses import dataclass
from typing import Literal

from .music import MUSIC_PALETTE, Rgb


@dataclass(frozen=True)
class PaintStyle:
    code: int
    key: str
    label: str


STANDARD_PAINT_STYLES = (
    PaintStyle(2, "cycle", "Cycle"),
    PaintStyle(9, "clockwise", "Clockwise"),
    PaintStyle(10, "counter_clockwise", "Counterclockwise"),
    PaintStyle(15, "twinkle", "Twinkle"),
    PaintStyle(19, "gradient", "Gradient"),
    PaintStyle(20, "breathe", "Breathe"),
)


@dataclass(frozen=True)
class PaintSpec:
    addressing: Literal["segments", "lights"] = "segments"
    background: Rgb = (0, 0, 0)
    styles: tuple[PaintStyle, ...] = STANDARD_PAINT_STYLES
    default_style: str = "clockwise"
    default_speed: int = 50
    default_brightness: int = 100


STANDARD_PAINT = PaintSpec()
PHYSICAL_IC_PAINT = PaintSpec(addressing="lights", background=(255, 255, 255))


@dataclass(frozen=True)
class PaletteSubstyle:
    code: int
    key: str
    label: str


@dataclass(frozen=True)
class PaletteFamily:
    code: int
    key: str
    label: str
    substyles: tuple[PaletteSubstyle, ...] = ()
    palette_max: int = 8
    supports_multi: bool = True
    layout: Literal["standard", "strike"] = "standard"
    tail: tuple[int, ...] = ()


def palette_families(
    *,
    whole_label: str = "Whole strip",
    include_music: bool = True,
    chase_max: int = 3,
) -> tuple[PaletteFamily, ...]:
    return (
        PaletteFamily(
            0,
            "fade",
            "Fade",
            (
                PaletteSubstyle(0, "whole", whole_label),
                PaletteSubstyle(1, "sections", "Sections"),
                PaletteSubstyle(2, "cycle", "Cycle"),
            ),
        ),
        PaletteFamily(
            1,
            "jumping",
            "Jumping",
            (
                PaletteSubstyle(0, "whole", whole_label),
                PaletteSubstyle(2, "cycle", "Cycle"),
            ),
        ),
        PaletteFamily(
            2,
            "blinking",
            "Blinking",
            (
                PaletteSubstyle(0, "whole", whole_label),
                PaletteSubstyle(1, "sections", "Sections"),
                PaletteSubstyle(2, "cycle", "Cycle"),
            ),
        ),
        PaletteFamily(
            3,
            "marquee",
            "Marquee",
            (
                PaletteSubstyle(3, "all", "Together"),
                PaletteSubstyle(4, "gathered", "Gather"),
                PaletteSubstyle(5, "dispersive", "Disperse"),
            ),
        ),
        *(
            (
                PaletteFamily(
                    4,
                    "music",
                    "Music",
                    (
                        PaletteSubstyle(8, "rhythm", "Rhythm"),
                        PaletteSubstyle(6, "spectrum", "Spectrum"),
                        PaletteSubstyle(7, "rolling", "Rolling"),
                    ),
                    supports_multi=False,
                ),
            )
            if include_music
            else ()
        ),
        PaletteFamily(
            8,
            "stream",
            "Stream",
            (
                PaletteSubstyle(9, "clockwise", "Clockwise"),
                PaletteSubstyle(10, "counter_clockwise", "Counterclockwise"),
            ),
        ),
        PaletteFamily(
            9,
            "flow",
            "Flow",
            (
                PaletteSubstyle(9, "clockwise", "Clockwise"),
                PaletteSubstyle(10, "counter_clockwise", "Counterclockwise"),
            ),
        ),
        PaletteFamily(
            10,
            "chase",
            "Chase",
            (PaletteSubstyle(0, "default", "Default"),),
            palette_max=chase_max,
            supports_multi=False,
        ),
    )


STANDARD_PALETTE_FAMILIES = palette_families()


@dataclass(frozen=True)
class PaletteSpec:
    families: tuple[PaletteFamily, ...] = STANDARD_PALETTE_FAMILIES
    basic_speed_min: int = 1
    combined_speed_min: int = 0
    default_colours: tuple[Rgb, ...] = MUSIC_PALETTE


STANDARD_PALETTE = PaletteSpec()
WHOLE_LIGHT_PALETTE = PaletteSpec(
    families=(
        PaletteFamily(0, "fade", "Fade", (PaletteSubstyle(0, "whole", "Whole light"),)),
        PaletteFamily(1, "jumping", "Jumping", (PaletteSubstyle(0, "whole", "Whole light"),)),
        PaletteFamily(2, "blinking", "Blinking", (PaletteSubstyle(0, "whole", "Whole light"),)),
        PaletteFamily(5, "breathe", "Breathe", (PaletteSubstyle(0, "whole", "Whole light"),)),
    ),
    basic_speed_min=0,
    combined_speed_min=0,
)
