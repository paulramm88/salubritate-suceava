"""Read-only, all-day household calendar."""
from datetime import timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent

from .entity import SalubritateEntity, bin_label

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([HouseholdCalendar(entry, "calendar", "Colectare la poartă")])


class HouseholdCalendar(SalubritateEntity, CalendarEntity):
    def events(self):
        for day, scope, bins in self.coordinator.data["rows"]:
            if scope == "door":
                summary = " / ".join(bin_label(b, scope) for b in bins)
                if day in self.coordinator.data.get("projected", ()):
                    summary += " (estimare)"
                yield CalendarEvent(
                    start=day, end=day + timedelta(days=1), location=self.village,
                    summary=summary,
                    uid=f"{self.slug}-{day}-{'-'.join(bins)}",
                )

    @property
    def event(self):
        today = self.today
        return next((event for event in self.events() if event.start >= today), None)

    async def async_get_events(self, hass, start_date, end_date):
        return [event for event in self.events()
                if event.end_datetime_local > start_date and event.start_datetime_local < end_date]
