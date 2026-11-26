"""Coordinator for the Infeo Wastecalendar integration."""

import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from infeo_wastecalendar import (
    Collection,
    Fraction,
    InfeoWastecalendarAPI,
    InfeoWastecalendarError,
)

from .const import CONF_BASE_URL, CONF_CITY, CONF_HOUSENUMBER, CONF_STREET, DOMAIN

type InfeoWastecalendarConfigEntry = ConfigEntry[InfeoWastecalendarCoordinator]


@dataclass
class InfeoWastecalendarStatus:
    """The status of an Infeo Wastecalendar."""

    fraction: Fraction
    collections: list[Collection]


_LOGGER = logging.getLogger(__name__)


class InfeoWastecalendarCoordinator(
    DataUpdateCoordinator[dict[str, InfeoWastecalendarStatus]]
):
    """Fetch the status for an address from Infeo Wastecalendar."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: InfeoWastecalendarConfigEntry,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(days=1),
        )
        session = async_get_clientsession(hass)
        base_url = config_entry.data[CONF_BASE_URL]
        self._client = InfeoWastecalendarAPI(session, base_url)
        self._city = config_entry.data[CONF_CITY]
        self._street = config_entry.data[CONF_STREET]
        self._housenumber = config_entry.data[CONF_HOUSENUMBER]

    async def _async_update_data(self) -> dict[Fraction, list[Collection]]:
        data: dict[str, InfeoWastecalendarStatus] = {}

        try:
            _LOGGER.debug("Fetch calendars")
            calendars = await self._client.async_get_calendars()

            for calendar in calendars:
                _LOGGER.debug("calendar: %s -> %s", calendar.id, calendar.name)

                _LOGGER.debug("Fetch cities")
                cities = await self._client.async_get_cities(calendar.id)
                city = next(filter(lambda x: x.name == self._city, cities))

                _LOGGER.debug("city: %s -> %s", city.id, city.name)
                _LOGGER.debug("Fetch streets")
                streets = await self._client.async_get_streets(calendar.id, city.id)
                street = next(filter(lambda x: x.name == self._street, streets))

                _LOGGER.debug("street: %s -> %s", street.id, street.name)
                _LOGGER.debug("Fetch fractions")
                fractions = await self._client.async_get_fractions(
                    calendar.id, city.id, street.id, self._housenumber
                )

                for fraction in fractions:
                    _LOGGER.debug(
                        "fraction: %s -> %s, calendar: %s",
                        fraction.id,
                        fraction.name,
                        calendar.id,
                    )

                    _LOGGER.debug("Fetch collections")
                    collections = await self._client.async_get_collections(
                        calendar.id,
                        city.id,
                        street.id,
                        self._housenumber,
                        [fraction.id],
                    )

                    _LOGGER.debug("Got %i collections", len(collections))

                    if fraction.name in data:
                        data[fraction.name].collections = (
                            data[fraction.name].collections + collections
                        )
                    else:
                        data[fraction.name] = InfeoWastecalendarStatus(
                            fraction=fraction, collections=collections
                        )

            for status in data.values():
                status.collections.sort(key=lambda x: x.plannedCollection)

            return data
        except InfeoWastecalendarError as ex:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
            ) from ex
