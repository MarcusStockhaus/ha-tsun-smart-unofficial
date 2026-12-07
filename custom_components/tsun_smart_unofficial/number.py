"""Settings for a single bounded Turbo test run."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import TsunConfigEntry
from .entity import TsunEntity


@dataclass(frozen=True, kw_only=True)
class TurboNumberDescription(NumberEntityDescription):
    default: int


SETTINGS = (
    TurboNumberDescription(
        key="turbo_duration",
        translation_key="turbo_duration",
        default=10,
        native_min_value=1,
        native_max_value=1440,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=NumberDeviceClass.DURATION,
        mode=NumberMode.BOX,
    ),
    TurboNumberDescription(
        key="turbo_restart_delay",
        translation_key="turbo_restart_delay",
        default=0,
        native_min_value=0,
        native_max_value=60,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=NumberDeviceClass.DURATION,
        mode=NumberMode.BOX,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: TsunConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        TsunTurboNumber(coordinator, station_id, description)
        for station_id in coordinator.data
        for description in SETTINGS
    )


class TsunTurboNumber(TsunEntity, NumberEntity):
    entity_description: TurboNumberDescription

    @property
    def native_value(self) -> int:
        description = self.entity_description
        return self.coordinator.turbo_option(self._station_id, description.key, description.default)

    async def async_set_native_value(self, value: float) -> None:
        description = self.entity_description
        if not description.native_min_value <= value <= description.native_max_value or int(value) != value:
            raise HomeAssistantError("Turbo settings require a whole number within the displayed range")
        self.coordinator.async_set_turbo_option(self._station_id, description.key, int(value))
        self.async_write_ha_state()
