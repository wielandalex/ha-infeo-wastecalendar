"""Sensor platform for the Infeo Wastecalendar integration."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_CITY, CONF_HOUSENUMBER, CONF_STREET
from .coordinator import (
    InfeoWastecalendarConfigEntry,
    InfeoWastecalendarCoordinator,
    InfeoWastecalendarStatus,
)
from .entity import InfeoWastecalendarEntity


@dataclass(frozen=True, kw_only=True)
class InfeoWastecalendarSensorEntityDescription(SensorEntityDescription):
    """Describe an Infeo Wastecalendar sensor."""

    value_fn: Callable[InfeoWastecalendarStatus]


SENSORS: tuple[InfeoWastecalendarSensorEntityDescription, ...] = (
    InfeoWastecalendarSensorEntityDescription(
        key="last_change",
        translation_key="last_change",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda status: status.fraction.lastChange,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InfeoWastecalendarConfigEntry,
    async_add_entites: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Infeo Wastecalendar sensors."""
    coordinator: InfeoWastecalendarCoordinator = entry.runtime_data

    async_add_entites(
        [
            InfeoWastecalendarSensor(coordinator, fraction_name, description)
            for description in SENSORS
            for fraction_name in coordinator.data
        ]
    )


class InfeoWastecalendarSensor(InfeoWastecalendarEntity, SensorEntity):
    """A sensor of an Infeo Wastecalendar."""

    def __init__(
        self,
        coordinator: InfeoWastecalendarCoordinator,
        fraction_name: str,
        description: InfeoWastecalendarSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, fraction_name)
        self.entity_description = description
        self._fraction_name = fraction_name
        city = coordinator.config_entry.data[CONF_CITY]
        street = coordinator.config_entry.data[CONF_STREET]
        housenumber = coordinator.config_entry.data[CONF_HOUSENUMBER]
        self._attr_unique_id = (
            f"{city}_{street}_{housenumber}_{fraction_name}_{description.key}"
        )

    @property
    @override
    def native_value(self) -> datetime:
        return self.entity_description.value_fn(
            self.coordinator.data[self._fraction_name]
        )
