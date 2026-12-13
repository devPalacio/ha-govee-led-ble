"""Segment colour with an RGB/Kelvin companion and big-endian mask."""

from .. import load_generated_class
from ..converters import Rgb, shown_rgb
from ..frame import child, rgb_node, serialize_frame

Colour = load_generated_class("legacy_segment_colour", "LegacySegmentColour")


def static_colour(rgb_direct: Rgb, kelvin: int, preview: Rgb, mask: int) -> bytes:
    root = Colour()
    root.header = b"\x33\x05\x14"
    root.body = child(Colour.Colour, root)
    root.body.rgb_direct = rgb_node(root.body, shown_rgb(rgb_direct, kelvin, preview))
    root.body.kelvin = kelvin
    root.body.rgb_preview = rgb_node(root.body, preview)
    root.body.mask = mask
    root.body.unknown_tail = bytes(6)
    return serialize_frame(root)
