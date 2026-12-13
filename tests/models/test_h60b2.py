import asyncio

import pytest

from custom_components.ha_govee_led_ble.models.h60b2 import MODEL
from custom_components.ha_govee_led_ble.protocol.transport import xor_checksum
from custom_components.ha_govee_led_ble.runtime.device import Device
from custom_components.ha_govee_led_ble.runtime.status import Reply, decode
from tests.fake_lamp import ADDRESS, Domain, Speaks


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("14 01 0c 80", ("static", 3200)),
        ("15 00 ff ff", ("static", 0)),
        ("16 34 12 58", ("music", 0x1234)),
        ("13 34 12 58", None),
    ],
)
def test_colour_mode_readback(body: str, expected: tuple[str, int] | None) -> None:
    payload = bytes.fromhex("aa 05 " + body).ljust(19, b"\x00")
    reply = decode(MODEL, payload + bytes([xor_checksum(payload)]))
    if expected is None:
        assert reply is None
    else:
        assert isinstance(reply, Reply)
        assert reply.fields["mode"] == expected


@pytest.mark.parametrize("lamp", [Speaks(MODEL, "synthetic", b"1.00.00", b"1.00.00", "segments", 3)], indirect=True)
async def test_hardware_read_blocks_on_silence_not_on_empty(hass, lamp) -> None:
    device = Device(hass, ADDRESS, MODEL)
    lamp.mode = bytes.fromhex("14 01 0c 80")
    lamp.drop[Domain.hardware] = 1
    for payload, expected in ((b"\0", None), (b"\x02 1.02.03\0tail", "1.02.03"), (b"\x03\0", "1.02.03")):
        lamp.versions[Domain.hardware] = payload
        async with asyncio.timeout(12):
            await device.refresh()
        assert device.identity.hardware == expected
        assert device.state.value("power") is not None
        await device.release()
    assert [packet[:3] for packet in lamp.written[:4]] == [
        b"\xaa\x06\0",
        b"\xaa\x07\x03",
        b"\xaa\x07\x03",
        b"\xaa\x01\0",
    ]
