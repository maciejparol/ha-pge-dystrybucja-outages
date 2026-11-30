"""Calendar of outages at a watched location."""

from collections.abc import Iterator
from datetime import datetime, timedelta

from homeassistant.components.calendar import (
    CalendarEntity,
    CalendarEntityDescription,
    CalendarEvent,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import translation
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import PgeDystrybucjaConfigEntry, PgeDystrybucjaCoordinator
from .entity import PgeDystrybucjaEntity, describe_outage

PARALLEL_UPDATES = 0

# A failure without an expected end is shown as lasting at least this long.
OPEN_ENDED = timedelta(hours=1)

FALLBACK_LABELS = {
    "planned": "Planned power outage",
    "failure": "Power failure",
    "unknown": "Power outage",
    "revoked": "Cancelled: planned power outage",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PgeDystrybucjaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the calendar of a location."""
    async_add_entities([PgeOutageCalendar(entry.runtime_data)])


class PgeOutageCalendar(PgeDystrybucjaEntity, CalendarEntity):
    """Every window of every reported outage as a calendar event."""

    def __init__(self, coordinator: PgeDystrybucjaCoordinator) -> None:
        """Initialize the calendar."""
        super().__init__(
            coordinator,
            CalendarEntityDescription(key="outages", translation_key="outages"),
        )
        self._labels = dict(FALLBACK_LABELS)

    async def async_added_to_hass(self) -> None:
        """Load event titles in the configured language."""
        await super().async_added_to_hass()
        strings = await translation.async_get_translations(
            self.hass, self.hass.config.language, "entity", {DOMAIN}
        )
        prefix = f"component.{DOMAIN}.entity.calendar.outages.state_attributes.kind"
        for key in self._labels:
            if label := strings.get(f"{prefix}.state.{key}"):
                self._labels[key] = label

    @property
    def event(self) -> CalendarEvent | None:
        """Return the outage in progress, or the next one."""
        now = dt_util.now()
        return min(
            (event for event in self._events(now, revoked=False) if event.end > now),
            key=lambda event: event.start,
            default=None,
        )

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the outages overlapping a period."""
        revoked = self.coordinator.preferences.show_revoked
        return [
            event
            for event in self._events(dt_util.now(), revoked=revoked)
            if event.start < end_date and event.end > start_date
        ]

    def _events(self, now: datetime, *, revoked: bool) -> Iterator[CalendarEvent]:
        for matched in self.coordinator.data.outages:
            outage = matched.outage
            if outage.revoked and not revoked:
                continue
            summary = self._labels["revoked" if outage.revoked else outage.kind.value]
            description = describe_outage(matched)
            for index, window in enumerate(outage.windows):
                yield CalendarEvent(
                    start=window.start,
                    end=window.end or max(window.start, now) + OPEN_ENDED,
                    summary=summary,
                    description=description,
                    uid=f"{outage.id}-{index}",
                )
