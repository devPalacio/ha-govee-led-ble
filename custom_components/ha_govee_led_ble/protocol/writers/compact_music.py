"""Writer for counted-palette music with compact mode parameters."""

from collections.abc import Mapping, Sequence

from .. import load_generated_class
from ..converters import Rgb
from ..frame import child, rgb_node, serialize, serialize_frame
from ..transport import COMMAND_PREFIX, fragment_a3
from .effect_bodies import Subtype
from .standard_commands import Cmd

CompactMusic = load_generated_class("compact_music", "CompactMusic")
CompactMusicSelector = load_generated_class("compact_music_selector", "CompactMusicSelector")

_MUSIC_HEAD = 2  # mode and num_palette
_RGB = 3  # RGB channels
_PARAMETER = 1  # each compact tail field
_RESERVED = 1  # trailing reserved byte in some tails
_SELECTOR_PADDING = 14  # bytes after sensitivity and before checksum

_TAILS = {
    CompactMusic.ModeCode.style_a: ("StyleTail", ("style",), True),
    CompactMusic.ModeCode.style_b: ("StyleTail", ("style",), True),
    CompactMusic.ModeCode.gradient_a: ("GradientTail", ("gradient",), True),
    CompactMusic.ModeCode.gradient_b: ("GradientTail", ("gradient",), True),
    CompactMusic.ModeCode.directional_a: ("DirectionalTail", ("gradient", "direction"), True),
    CompactMusic.ModeCode.directional_b: ("DirectionalTail", ("gradient", "direction"), True),
    CompactMusic.ModeCode.companion: ("CompanionTail", ("gradient", "companion"), False),
    CompactMusic.ModeCode.direction: ("DirectionTail", ("direction",), False),
}


def music_body(code: int, palette: Sequence[Rgb], settings: Mapping[str, int | str | Rgb]) -> list[bytes]:
    """Upload a compact music preset without changing the standard music dialect."""
    try:
        mode = CompactMusic.ModeCode(code)
        tail_name, fields, reserved = _TAILS[mode]
    except (KeyError, ValueError) as error:
        raise ValueError(f"unknown compact music mode {code:#x}") from error
    if set(settings) != set(fields):
        raise ValueError(f"compact music mode {code:#x} requires {', '.join(fields)}")
    root = CompactMusic()
    root.mode = mode
    root.num_palette = len(palette)
    root.palette = [rgb_node(root, colour) for colour in palette]
    root.tail = child(getattr(CompactMusic, tail_name), root)
    for name in fields:
        value = settings[name]
        if not isinstance(value, int):
            raise ValueError(f"compact music parameter {name} must be an integer")
        setattr(root.tail, name, value)
    if reserved:
        root.tail.reserved = bytes(_RESERVED)
    root.padding = []
    size = _MUSIC_HEAD + _RGB * len(palette) + _PARAMETER * len(fields) + _RESERVED * int(reserved)
    return fragment_a3(Subtype.music_body, serialize(root, size))


def selector(code: int, sensitivity: int) -> bytes:
    """Start a compact music preset or change its sensitivity."""
    root = CompactMusicSelector()
    root.header = bytes((COMMAND_PREFIX, Cmd.CommandOp.multi, Cmd.MultiSub.music))
    root.mode = CompactMusic.ModeCode(code)
    root.sensitivity = sensitivity
    root.padding = bytes(_SELECTOR_PADDING)
    return serialize_frame(root)
