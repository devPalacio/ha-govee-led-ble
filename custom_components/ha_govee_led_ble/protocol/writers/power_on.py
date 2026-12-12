"""Power-on setting writers for the three-state and memory dialects."""

from .. import load_generated_class
from ..frame import child, serialize_frame

PowerOn = load_generated_class("power_on", "PowerOn")
_TAIL = 15


def setting(value: int) -> bytes:
    root = PowerOn()
    root.header, root.opcode = b"\x33", b"\x41"
    root.body = child(PowerOn.Setting, root)
    root.body.selector = b"\x02"
    root.body.state = PowerOn.PowerOnState(value)
    root.body.unknown_tail = bytes(_TAIL)
    return serialize_frame(root)


def boolean_setting(value: int) -> bytes:
    root = PowerOn.BooleanWrite()
    root.header, root.opcode = b"\x33", b"\x41"
    root.body = child(PowerOn.BooleanSetting, root)
    root.body.enabled = value
    root.body.unknown_tail = bytes(_TAIL + 1)
    return serialize_frame(root)
