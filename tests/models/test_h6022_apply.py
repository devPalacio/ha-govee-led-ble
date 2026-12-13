"""Ordinary editor Apply through the registered model, including confirmed activation."""

from custom_components.ha_govee_led_ble.protocol.transport import uploads
from tests.studio_client import saved, ws

LAMP_SKU = "H6022"


async def test_apply_breath_to_selected_destination(hass, setup_entry, lamp, hass_ws_client) -> None:
    entry = await setup_entry(LAMP_SKU)
    client = await hass_ws_client(hass)
    content = {"kind": "palette", "family": 5, "variant": 0, "speed": 50, "palette": [[255, 0, 0]]}
    item = await saved(client, "Red breath", content)
    mark = len(lamp.written)
    result = await ws(
        client,
        "apply",
        config_entry_id=entry.entry_id,
        item_id=item["id"],
        expected_version=item["version"],
        updated_at=item["updated_at"],
        diy_destination_consent={
            "config_entry_id": entry.entry_id,
            "minimum": 1,
            "maximum": 240,
            "destination": 37,
            "overwrite_confirmed": True,
        },
    )
    assert result["success"], result
    deployment = result["result"]["deployment"]
    assert (deployment["phase"], deployment["diy_code"]) == ("confirmed", 37)
    sent = lamp.written[mark:]
    ((end, envelope),) = uploads(sent)
    assert envelope[2:] == bytes.fromhex("04 05 00 32 03 ff 00 00").ljust(len(envelope) - 2, b"\0")
    assert sent[end + 1].startswith(bytes.fromhex("33 05 0a 25 00"))
    assert lamp.mode == bytes.fromhex("0a 25 00")
