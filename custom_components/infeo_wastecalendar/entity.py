"""Base entity for the Infeo Wastecalendar integration."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import InfeoWastecalendarCoordinator


class InfeoWastecalendarEntity(CoordinatorEntity[InfeoWastecalendarCoordinator]):
    """Base entity of the Infeo Wastecalendar integration."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: InfeoWastecalendarCoordinator,
        fraction_name: str,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, fraction_name)}, name=fraction_name
        )
