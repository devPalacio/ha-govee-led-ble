"""Whole-device music carries RGB only in Spectrum and Rolling."""

from .. import load_generated_class
from ..converters import Rgb
from ..frame import child, rgb_node, serialize_frame

Music = load_generated_class("plain_music", "PlainMusic")


def music_selector(mode_id: int, sensitivity: int, *, calm: bool = False, colour: Rgb | None = None) -> bytes:
    root = Music()
    root.header = b"\x33\x05\x01"
    body = root.body = child(Music.MusicSelector, root)
    body.mode_id = mode_id
    body.sensitivity = sensitivity
    if mode_id in (1, 2):
        body.rgb = rgb_node(body, colour or (255, 0, 0))
    body.unknown_tail = bytes(11 if mode_id in (1, 2) else 14)
    return serialize_frame(root)
