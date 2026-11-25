"""Calendar platform for the Infeo Wastecalendar Integration."""

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import CONF_CITY, CONF_HOUSENUMBER, CONF_STREET
from .coordinator import InfeoWastecalendarConfigEntry, InfeoWastecalendarCoordinator
from .entity import InfeoWastecalendarEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: InfeoWastecalendarConfigEntry,
    async_add_entites: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Infeo Wastecalendar calendars."""
    coordinator: InfeoWastecalendarCoordinator = entry.runtime_data

    async_add_entites(
        [
            InfeoWastecalendarCalendar(coordinator, fraction_name)
            for fraction_name in coordinator.data
        ]
    )


class InfeoWastecalendarCalendar(InfeoWastecalendarEntity, CalendarEntity):
    """A calendar of Infeo Wastecalendar."""

    def __init__(
        self,
        coordinator: InfeoWastecalendarCoordinator,
        fraction_name: str,
    ) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator, fraction_name)
        self._fraction_name = fraction_name
        city = coordinator.config_entry.data[CONF_CITY]
        street = coordinator.config_entry.data[CONF_STREET]
        housenumber = coordinator.config_entry.data[CONF_HOUSENUMBER]
        self._attr_unique_id = f"{city}_{street}_{housenumber}_{fraction_name}_calendar"
        self._attr_initial_color = coordinator.data[fraction_name].fraction.colorHex

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next event."""
        events = self.coordinator.data[self._fraction_name].collections
        event = next(
            filter(
                lambda x: x.plannedCollection.date() >= dt_util.now().date(),
                events,
            )
        )

        if not event:
            return None

        return CalendarEvent(
            start=event.plannedCollection.date(),
            end=event.plannedCollection.date(),
            summary=self._fraction_name,
        )

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime.datetime,
        end_date: datetime.datetime,
    ) -> list[CalendarEvent]:
        """Return a list of events in the specified range."""
        fraction_events = self.coordinator.data[self._fraction_name].collections
        events = filter(
            lambda x: (
                x.plannedCollection >= start_date and x.plannedCollection <= end_date
            ),
            fraction_events,
        )
        return [
            CalendarEvent(
                start=event.plannedCollection.date(),
                end=event.plannedCollection.date(),
                summary=self._fraction_name,
            )
            for event in events
        ]
