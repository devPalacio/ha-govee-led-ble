"""One-shot configuration actions."""

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GoveeConfigEntry
from .coordinator import GoveeCoordinator
from .entity import GoveeEntity
from .models.vocab import any_identity
from .runtime.intents import CalibrateWhiteBalance

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: GoveeConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    if any_identity(coordinator.model).calibrate_white_balance:
        async_add_entities([GoveeWhiteBalanceCalibration(coordinator)])


class GoveeWhiteBalanceCalibration(GoveeEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "calibrate_white_balance"

    def __init__(self, coordinator: GoveeCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self.addr}_calibrate_white_balance"

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.resolved.calibrate_white_balance

    async def async_press(self) -> None:
        await self._submit(CalibrateWhiteBalance())
