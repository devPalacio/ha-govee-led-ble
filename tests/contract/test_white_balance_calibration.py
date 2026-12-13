"""A calibration action and its read-only diagnostic are independent HA surfaces."""

from dataclasses import replace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.ha_govee_led_ble import button, sensor
from custom_components.ha_govee_led_ble.models.vocab import Control
from custom_components.ha_govee_led_ble.runtime.commands import CalibrationUncertainError
from custom_components.ha_govee_led_ble.runtime.intents import CalibrateWhiteBalance
from tests.fake_lamp import ADDRESS
from tests.lamps import HRGBIC


async def test_calibration_entities_keep_unknown_and_do_not_infer_completion(hass) -> None:
    model = replace(
        HRGBIC, rules=(), controls=frozenset({Control.WHITE_BALANCE_CALIBRATED}), calibrate_white_balance=True
    )
    coordinator = Mock(model=model, resolved=model, address=ADDRESS, available=True, last_update_success=True)
    coordinator.submit = AsyncMock(side_effect=CalibrationUncertainError())
    entry = Mock(runtime_data=coordinator)
    entities = []
    await button.async_setup_entry(hass, entry, entities.extend)
    await sensor.async_setup_entry(hass, entry, entities.extend)
    action, diagnostic = entities
    with pytest.raises(HomeAssistantError) as error:
        await action.async_press()
    assert error.value.translation_key == "calibration_uncertain"
    coordinator.submit.assert_awaited_once_with(CalibrateWhiteBalance())
    for observed, value in [(None, None), (False, "not_calibrated"), (True, "calibrated")]:
        coordinator.device.state.field.return_value.observed = observed
        assert diagnostic.native_value == value
    coordinator.resolved = replace(model, calibrate_white_balance=False)
    assert diagnostic.available and not action.available
    coordinator.resolved = replace(model, controls=frozenset())
    assert action.available and not diagnostic.available
