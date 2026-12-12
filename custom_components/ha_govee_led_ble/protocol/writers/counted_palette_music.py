"""Write counted-palette music bodies and selectors."""

from collections.abc import Mapping, Sequence

from .. import load_generated_class
from ..converters import Rgb
from ..frame import rgb_node, serialize, serialize_frame
from ..transport import COMMAND_PREFIX, fragment_a3
from .effect_bodies import Subtype
from .standard_commands import Cmd

CountedPaletteMusic = load_generated_class("counted_palette_music", "CountedPaletteMusic")
CountedPaletteMusicSelector = load_generated_class("counted_palette_music_selector", "CountedPaletteMusicSelector")

_MUSIC_HEAD_SIZE = 2
_RGB_SIZE = 3
_SELECTOR_PADDING_SIZE = 14
_BYTE_MAX = 0xFF


def music_body(code: int, palette: Sequence[Rgb], settings: Mapping[str, int | Rgb]) -> list[bytes]:
    """Write a counted palette followed by its ordered one-byte parameters."""
    parameters: list[int] = []
    for name, value in settings.items():
        if isinstance(value, tuple):
            if len(value) != _RGB_SIZE:
                raise ValueError(f"counted-palette parameter {name} must be an RGB colour")
            fields: tuple[int, ...] = value
        elif isinstance(value, int):
            fields = (value,)
        else:
            raise ValueError(f"counted-palette parameter {name} must be an RGB colour or integer")
        if any(not 0 <= component <= _BYTE_MAX for component in fields):
            raise ValueError(f"counted-palette parameter {name} must fit in one byte")
        parameters.extend(fields)

    root = CountedPaletteMusic()
    root.mode = code
    root.num_palette = len(palette)
    root.palette = [rgb_node(root, colour) for colour in palette]
    root.parameters = parameters
    size = _MUSIC_HEAD_SIZE + _RGB_SIZE * len(palette) + len(parameters)
    return fragment_a3(Subtype.music_body, serialize(root, size))


def selector(code: int, sensitivity: int) -> bytes:
    """Write a counted-palette music selector with raw mode and sensitivity bytes."""
    root = CountedPaletteMusicSelector()
    root.header = bytes((COMMAND_PREFIX, Cmd.CommandOp.multi, Cmd.MultiSub.music))
    root.mode = code
    root.sensitivity = sensitivity
    root.padding = bytes(_SELECTOR_PADDING_SIZE)
    return serialize_frame(root)
