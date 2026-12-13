"""The two single-effect palette bodies carried under native upload subtype 0x58."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .. import load_generated_class
from ..converters import Rgb
from ..frame import child, rgb_node, serialize

Direct = load_generated_class("direct_palette_diy", "DirectPaletteDiy")
Sized = load_generated_class("sized_palette_diy", "SizedPaletteDiy")

_PALETTE_HEADER = 3
_LENGTH_BYTES = 2
_RGB_BYTES = 3


@dataclass(frozen=True)
class Retrace:
    quantity: int


@dataclass(frozen=True)
class Spray:
    style: int
    injections: int
    interval: int


@dataclass(frozen=True)
class Streamer:
    direction: int
    reverse: bool


@dataclass(frozen=True)
class Glimmer:
    density: int


@dataclass(frozen=True)
class StarFlash:
    density: int
    background: Rgb


@dataclass(frozen=True)
class PileUp:
    direction: int
    return_flag: bool


type DirectParameters = Retrace | Spray | Streamer | Glimmer | StarFlash | PileUp
type SizedVariant = Literal[0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
type SizedDirection = Literal[0x0D, 0x0E]

SIZED_DIRECTIONS: tuple[SizedDirection, ...] = (0x0D, 0x0E)
SIZED_VARIANT_MAX = 9
SIZED_SPEED_MIN = 1
SIZED_SPEED_MAX = 100
SIZED_SPEED_DEFAULT = 50
SIZED_PALETTE_MAX = 8


def sized_directions(variant: SizedVariant) -> tuple[SizedDirection, ...]:
    return SIZED_DIRECTIONS if variant in (4, 6, 7) else ()


def direct_body(speed: int, palette: Sequence[Rgb], parameters: DirectParameters) -> bytes:
    root = Direct()
    root.speed = speed
    match parameters:
        case Retrace(quantity):
            root.variant = Direct.Effect.retrace
            node = child(Direct.Retrace, root)
            node.quantity = quantity
            size = 1
        case Spray(style, injections, interval):
            root.variant = Direct.Effect.spray
            node = child(Direct.Spray, root)
            node.style, node.injections, node.interval = style, injections, interval
            size = 3
        case Streamer(direction, reverse):
            root.variant = Direct.Effect.streamer
            node = child(Direct.Streamer, root)
            node.direction, node.reverse = direction, int(reverse)
            size = 2
        case Glimmer(density):
            root.variant = Direct.Effect.glimmer
            node = child(Direct.Glimmer, root)
            node.density = density
            size = 1
        case StarFlash(density, background):
            root.variant = Direct.Effect.star_flash
            node = child(Direct.StarFlash, root)
            node.density, node.background = density, rgb_node(node, background)
            size = 1 + _RGB_BYTES
        case PileUp(direction, return_flag):
            root.variant = Direct.Effect.pile_up
            node = child(Direct.PileUp, root)
            node.direction, node.return_flag = direction, int(return_flag)
            size = 2
    root.parameters = node
    return serialize(root, _PALETTE_HEADER + size + _palette(root, palette))


def sized_body(
    variant: SizedVariant, speed: int, palette: Sequence[Rgb], *, direction: SizedDirection | None = None
) -> bytes:
    root = Sized()
    root.variant, root.speed = variant, speed
    if root.has_direction != (direction is not None):
        raise ValueError("this effect must supply direction only when its body includes it")
    root.direction = direction
    root.len_body = _PALETTE_HEADER + int(root.has_direction) + _palette(root, palette)
    return serialize(root, _LENGTH_BYTES + root.len_body)


def _palette(root: Any, palette: Sequence[Rgb]) -> int:
    root.num_colours = len(palette)
    root.colours = [rgb_node(root, rgb) for rgb in palette]
    return _RGB_BYTES * len(palette)
