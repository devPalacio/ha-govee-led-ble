"""Module-addressed DreamView commands and queries."""

from typing import Any

from .. import load_generated_class
from ..frame import child, serialize_frame
from ..transport import BODY_SIZE, COMMAND_PREFIX, QUERY_PREFIX
from .dreamview import Dreamview

Module = load_generated_class("dreamview_module", "DreamviewModule")


def _root(header: int, setting: str, body_type: Any) -> Any:
    root = Module()
    root.header = header
    root.module = b"\x60"
    root.body = child(body_type, root)
    root.body.setting = Module.Selector[setting]
    return root


def query(setting: str) -> bytes:
    root = _root(QUERY_PREFIX, setting, Module.Query)
    size = BODY_SIZE - 1
    if setting == "switch":
        root.body.group_id = b"\x01"
        size -= len(root.body.group_id)
    root.body.zeros = [0] * size
    return serialize_frame(root)


def _command(setting: str, body_type: Any, **fields: Any) -> bytes:
    root = _root(COMMAND_PREFIX, setting, Module.Command)
    body = child(body_type, root.body)
    for key, value in fields.items():
        setattr(body, key, value)
    body.unknown_tail = bytes(BODY_SIZE - 1 - len(fields))
    root.body.body = body
    return serialize_frame(root)


def switch(enabled: bool) -> bytes:
    return _command("switch", Module.SwitchWrite, value=int(enabled), group_id=b"\x01")


def member_brightness(position: int, level: int) -> bytes:
    return _command("brightness", Dreamview.MemberLevel, level=level, position=position)


def member_connection(member: int, connected: bool) -> bytes:
    return _command("members", Dreamview.MemberConnection, member=member, connected=int(connected))


def saturation(percent: int) -> bytes:
    return _command("saturation", Dreamview.Flag, value=percent)


def sample(area: str, content: str) -> bytes:
    return _command(
        "sample", Dreamview.Sample, area=Dreamview.SampleArea[area], content=Dreamview.SampleContent[content]
    )


def sound(enabled: bool, softness: int) -> bytes:
    return _command("sound", Dreamview.Sound, is_on=int(enabled), softness=softness)
