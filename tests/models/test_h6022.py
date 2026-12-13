import pytest

from custom_components.ha_govee_led_ble.models.h6022 import MODEL
from custom_components.ha_govee_led_ble.protocol.transport import xor_checksum
from custom_components.ha_govee_led_ble.runtime.intents import Colour, ColourTemp, frames
from custom_components.ha_govee_led_ble.runtime.status import Reply, decode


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
