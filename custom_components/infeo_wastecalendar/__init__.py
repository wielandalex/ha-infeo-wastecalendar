"""The Infeo Wastecalendar integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import InfeoWastecalendarCoordinator

_PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.CALENDAR]

type InfeoWastecalendarConfigEntry = ConfigEntry[InfeoWastecalendarCoordinator]


async def async_setup_entry(
    hass: HomeAssistant, entry: InfeoWastecalendarConfigEntry
) -> None:
    """Set up Infeo Wastecalendar from a config entry."""

    coordinator = InfeoWastecalendarCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)


async def async_unload_entry(
    hass: HomeAssistant, entry: InfeoWastecalendarConfigEntry
) -> None:
    """Unload a config entry."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, _PLATFORMS)
