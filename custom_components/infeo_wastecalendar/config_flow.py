"""Config flow for the Infeo Wastecalendar integration."""

import logging
from typing import Any

import probatio
from aiohttp.client_exceptions import InvalidUrlClientError
from homeassistant import data_entry_flow
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from infeo_wastecalendar import (
    InfeoWastecalendarAPI,
    InfeoWastecalendarError,
    WellKnownBaseUrl,
)

from .const import (
    CONF_BASE_URL,
    CONF_BASE_URL_CUSTOM,
    CONF_CITY,
    CONF_CITY_ID,
    CONF_HOUSENUMBER,
    CONF_STREET,
    CONF_STREET_ID,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_BASE_URL_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_BASE_URL): SelectSelector(
            SelectSelectorConfig(
                options=[
                    SelectOptionDict(value=elem.value, label=elem.name)
                    for elem in WellKnownBaseUrl
                ]
                + [SelectOptionDict(value="custom", label="Custom")],
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
        data_entry_flow.Required(
            CONF_BASE_URL_CUSTOM, visible={"field": CONF_BASE_URL, "value": "custom"}
        ): str,
    }
)


class ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Infeo Wastecalendar."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if user_input[CONF_BASE_URL] == "custom":
                self._base_url = user_input[CONF_BASE_URL_CUSTOM]
            else:
                self._base_url = user_input[CONF_BASE_URL]

            session = async_get_clientsession(self.hass)
            self._client = InfeoWastecalendarAPI(session, self._base_url)

            try:
                _LOGGER.debug("Fetch calendars from %s", self._base_url)
                calendars = await self._client.async_get_calendars()
                calendar = calendars[0]
                self._calendar_id = calendar.id

                _LOGGER.debug("Fetch cities for calendar %s", calendar.id)
                cities = await self._client.async_get_cities(calendar.id)
                self._cities = {city.id: city.name for city in cities}

                return await self.async_step_city()
            except InvalidUrlClientError:
                errors["base"] = "invalid_url"
            except InfeoWastecalendarError:
                _LOGGER.exception("Connection error")
                errors["base"] = "api_error"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_BASE_URL_SCHEMA,
            errors=errors,
            last_step=False,
        )

    async def async_step_city(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the city selection step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._city_id = user_input[CONF_CITY_ID]

            try:
                _LOGGER.debug("Fetch streets for city %s", self._city_id)
                streets = await self._client.async_get_streets(
                    self._calendar_id, self._city_id
                )
                self._streets = {street.id: street.name for street in streets}
            except InfeoWastecalendarError:
                errors["base"] = "api_error"
            except Exception:
                errors["base"] = "unknown"

            return await self.async_step_street()

        schema = probatio.Schema(
            {
                probatio.Required(CONF_CITY_ID): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(
                                value=str(city_id), label=self._cities[city_id]
                            )
                            for city_id in self._cities
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )

        return self.async_show_form(
            step_id="city", data_schema=schema, errors=errors, last_step=False
        )

    async def async_step_street(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the street selection step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._street_id = user_input[CONF_STREET_ID]

            try:
                _LOGGER.debug("Fetch housenumbers for street %s", self._street_id)
                self._housenumbers = await self._client.async_get_housenumbers(
                    self._calendar_id, self._street_id
                )
            except InfeoWastecalendarError:
                errors["base"] = "api_error"
            except Exception:
                errors["base"] = "unknown"

            return await self.async_step_housenumber()

        schema = probatio.Schema(
            {
                probatio.Required(CONF_STREET_ID): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(
                                value=str(street_id), label=self._streets[street_id]
                            )
                            for street_id in self._streets
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )

        return self.async_show_form(
            step_id="street", data_schema=schema, errors=errors, last_step=False
        )

    async def async_step_housenumber(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the housenumber selection step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            city = self._cities[int(self._city_id)]
            street = self._streets[int(self._street_id)]
            housenumber = user_input[CONF_HOUSENUMBER]
            title = f"{city}, {street}, {housenumber}"
            data = {
                CONF_BASE_URL: self._base_url,
                CONF_CITY: city,
                CONF_STREET: street,
                CONF_HOUSENUMBER: housenumber,
            }
            return self.async_create_entry(title=title, data=data)

        schema = probatio.Schema(
            {
                probatio.Required(CONF_HOUSENUMBER): SelectSelector(
                    SelectSelectorConfig(
                        options=[housenumber for housenumber in self._housenumbers],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="housenumber", data_schema=schema, errors=errors
        )
