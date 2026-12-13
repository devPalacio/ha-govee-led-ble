"""Shared model data for paint and palette authoring."""

from dataclasses import dataclass, field, replace
from typing import Literal

from .music import MUSIC_PALETTE, Rgb

_FAMILY_CODE_MAX = 0xFF
_PALETTE_WIRE_MAX = {"standard": 255 // 3, "strike": 24 // 3}  # RGB bytes in each layout's palette field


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
    supports_multi: bool | None = True
    layout: Literal["standard", "strike"] = "standard"
    tail: tuple[int, ...] = ()
    palette_min: int = 1
    _multi_gated: bool = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_multi_gated", self.supports_multi is None)


class _GatedPaletteFamily(PaletteFamily):
    # dataclasses.replace preserves this type and its original gated policy.
    def __post_init__(self) -> None:
        object.__setattr__(self, "_multi_gated", True)


def palette_families(
    *,
    whole_label: str = "Whole strip",
    include_music: bool = True,
    chase_max: int = 3,
) -> tuple[PaletteFamily, ...]:
    whole = PaletteSubstyle(0, "whole", whole_label)
    cycle = PaletteSubstyle(2, "cycle", "Cycle")
    section_styles = (whole, PaletteSubstyle(1, "sections", "Sections"), cycle)
    direction_styles = (
        PaletteSubstyle(9, "clockwise", "Clockwise"),
        PaletteSubstyle(10, "counter_clockwise", "Counterclockwise"),
    )
    return (
        PaletteFamily(
            0,
            "fade",
            "Fade",
            section_styles,
        ),
        PaletteFamily(
            1,
            "jumping",
            "Jumping",
            (whole, cycle),
        ),
        PaletteFamily(
            2,
            "blinking",
            "Blinking",
            section_styles,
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
            direction_styles,
        ),
        PaletteFamily(
            9,
            "flow",
            "Flow",
            direction_styles,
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
    multi_families: frozenset[int] | None = None

    def colour_bounds(self, pairs: tuple[tuple[int, int], ...]) -> tuple[int, int]:
        by_code = {family.code: family for family in self.families}
        if not pairs or any(
            type(code) is not int
            or type(variant) is not int
            or code not in by_code
            or all(style.code != variant for style in by_code[code].substyles)
            for code, variant in pairs
        ):
            raise ValueError("palette needs known effect families and variants")
        selected = [by_code[code] for code, _ in pairs]
        return max(f.palette_min for f in selected), min(f.palette_max for f in selected)


def resolve_palette(palette: PaletteSpec) -> PaletteSpec:
    families = palette.families
    if not families or any(
        not isinstance(family, PaletteFamily)
        or not isinstance(family.code, int)
        or isinstance(family.code, bool)
        or not 0 <= family.code <= _FAMILY_CODE_MAX
        or not isinstance(family.key, str)
        or not family.key
        or not isinstance(family.label, str)
        or not family.label
        or type(family.palette_min) is not int
        or type(family.palette_max) is not int
        or not 1 <= family.palette_min <= family.palette_max <= _PALETTE_WIRE_MAX.get(family.layout, 0)
        or (family.supports_multi is not None and not isinstance(family.supports_multi, bool))
        for family in families
    ):
        raise ValueError("palette families need valid records and byte codes")
    by_code = {family.code: family for family in families}
    if len(by_code) != len(families):
        raise ValueError("palette family codes must be unique")
    admitted = palette.multi_families
    if admitted is None:
        if any(family._multi_gated for family in families):
            raise ValueError("gated palette families need multi_families")
        return palette
    if not isinstance(admitted, frozenset) or any(
        not isinstance(code, int) or isinstance(code, bool) or not 0 <= code <= _FAMILY_CODE_MAX for code in admitted
    ):
        raise ValueError("palette multi_families must contain integer byte codes")
    unknown = admitted - by_code.keys()
    if unknown:
        raise ValueError(f"palette multi_families targets absent family {min(unknown)}")
    if any(by_code[code].supports_multi is False and not by_code[code]._multi_gated for code in admitted):
        raise ValueError("palette multi_families cannot admit fixed false families")
    resolved = tuple(
        _GatedPaletteFamily(
            family.code,
            family.key,
            family.label,
            family.substyles,
            family.palette_max,
            family.code in admitted,
            family.layout,
            family.tail,
            family.palette_min,
        )
        if family._multi_gated
        else family
        for family in families
    )
    return palette if resolved == families else replace(palette, families=resolved)


STANDARD_PALETTE = PaletteSpec()
WHOLE_LIGHT_PALETTE = PaletteSpec(
    families=(
        PaletteFamily(0, "fade", "Fade", (PaletteSubstyle(0, "whole", "Whole light"),)),
        PaletteFamily(1, "jumping", "Jumping", (PaletteSubstyle(0, "whole", "Whole light"),)),
        PaletteFamily(2, "blinking", "Blinking", (PaletteSubstyle(0, "whole", "Whole light"),)),
        PaletteFamily(5, "breathe", "Breathe", (PaletteSubstyle(0, "whole", "Whole light"),)),
    ),
    basic_speed_min=0,
)
