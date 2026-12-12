"""Writer for counted-palette music with compact mode parameters."""

from collections.abc import Mapping, Sequence

from .. import load_generated_class
from ..converters import Rgb
from ..frame import child, rgb_node, serialize, serialize_frame
from ..transport import fragment_a3

CompactMusic = load_generated_class("compact_music", "CompactMusic")
CompactMusicSelector = load_generated_class("compact_music_selector", "CompactMusicSelector")

_TAILS = {
    0x39: ("StyleTail", ("style",), True),
    0x38: ("StyleTail", ("style",), True),
    0x54: ("GradientTail", ("gradient",), True),
    0x55: ("GradientTail", ("gradient",), True),
    0x63: ("DirectionalTail", ("gradient", "direction"), True),
    0x64: ("DirectionalTail", ("gradient", "direction"), True),
    0x33: ("CompanionTail", ("gradient", "companion"), False),
    0x65: ("DirectionTail", ("direction",), False),
}


def music_body(code: int, palette: Sequence[Rgb], settings: Mapping[str, int | str | Rgb]) -> list[bytes]:
    """Upload a compact music preset without changing the standard music dialect."""
    try:
        tail_name, fields, reserved = _TAILS[code]
    except KeyError as error:
        raise ValueError(f"unknown compact music mode {code:#x}") from error
    if set(settings) != set(fields):
        raise ValueError(f"compact music mode {code:#x} requires {', '.join(fields)}")
    root = CompactMusic()
    root.mode = CompactMusic.ModeCode(code)
    root.num_palette = len(palette)
    root.palette = [rgb_node(root, colour) for colour in palette]
    root.tail = child(getattr(CompactMusic, tail_name), root)
    for name in fields:
        value = settings[name]
        if not isinstance(value, int):
            raise ValueError(f"compact music parameter {name} must be an integer")
        setattr(root.tail, name, value)
    if reserved:
        root.tail.reserved = b"\0"
    root.padding = []
    size = 2 + 3 * len(palette) + len(fields) + int(reserved)
    return fragment_a3(0x41, serialize(root, size))


def selector(code: int, sensitivity: int) -> bytes:
    """Start a compact music preset or change its sensitivity."""
    root = CompactMusicSelector()
    root.header = bytes((0x33, 0x05, 0x13))
    root.mode = CompactMusic.ModeCode(code)
    root.sensitivity = sensitivity
    root.padding = bytes(14)
    return serialize_frame(root)
