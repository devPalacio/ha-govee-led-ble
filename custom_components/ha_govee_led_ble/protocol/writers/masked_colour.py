"""The normal masked-RGB command has no numeric Kelvin field."""

from .. import load_generated_class
from ..converters import Rgb, shown_rgb
from ..frame import child, rgb_node, serialize_frame

Colour = load_generated_class("masked_colour", "MaskedColour")
_TAIL = 11


def static_colour(rgb_direct: Rgb, kelvin: int, preview: Rgb, mask: int) -> bytes:
    root = Colour()
    root.header = b"\x33\x05\x0b"
    root.body = child(Colour.Colour, root)
    root.body.rgb = rgb_node(root.body, shown_rgb(rgb_direct, kelvin, preview))
    root.body.mask = mask
    root.body.unknown_tail = bytes(_TAIL)
    return serialize_frame(root)
