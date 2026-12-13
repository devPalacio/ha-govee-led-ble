import pytest

from custom_components.ha_govee_led_ble.models.h6022 import MODEL
from custom_components.ha_govee_led_ble.protocol.transport import uploads, xor_checksum
from custom_components.ha_govee_led_ble.runtime.intents import Colour, ColourTemp, Scene, frames
from custom_components.ha_govee_led_ble.runtime.status import Reply, decode


@pytest.mark.parametrize(("name", "prefix"), [("sunrise", b"\x58\x5a"), ("breathe", b"\x04")])
def test_native_scene_uses_selected_record(name: str, prefix: bytes) -> None:
    assert MODEL.scenes is not None
    scene = MODEL.scenes.by_name[name]
    sent = frames(MODEL, Scene(name))
    ((_, envelope),) = uploads(sent)
    body = prefix + scene.param[1:]
    assert envelope[2 : 2 + len(body)] == body
    assert sent[-1][:5] == b"\x33\x05\x04" + scene.code.to_bytes(2, "little")


@pytest.mark.parametrize(
    ("intent", "prefix"),
    [(Colour((18, 52, 86)), "33050d123456"), (ColourTemp(2700), "33050d0000000a8cffae54")],
)
def test_whole_colour_write(intent: Colour | ColourTemp, prefix: str) -> None:
    data = bytes.fromhex(prefix).ljust(19, b"\0")
    assert frames(MODEL, intent) == [data + bytes([xor_checksum(data)])]


@pytest.mark.parametrize(
    ("raw", "colour"),
    [(0, (18, 52, 86)), (-1, (18, 52, 86)), (1, 2200), (2400, 2400), (7000, 6500)],
)
def test_whole_colour_reply(raw: int, colour: int | tuple[int, int, int]) -> None:
    data = (bytes.fromhex("aa 05 0d 12 34 56") + raw.to_bytes(2, "big", signed=True)).ljust(19, b"\0")
    reply = decode(MODEL, data + bytes([xor_checksum(data)]))
    assert isinstance(reply, Reply)
    assert reply.fields["colour", 1] == colour
