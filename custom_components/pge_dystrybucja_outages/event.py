"""Event entity: news about outages, for automations and notifications."""

from homeassistant.components.event import EventEntity, EventEntityDescription
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import (
    OutageEventType,
    PgeDystrybucjaConfigEntry,
    PgeDystrybucjaCoordinator,
)
from .entity import PgeDystrybucjaEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PgeDystrybucjaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the event entity of a location."""
    async_add_entities([PgeOutageEvents(entry.runtime_data)])


class PgeOutageEvents(PgeDystrybucjaEntity, EventEntity):
    """Fires when an outage is announced, rescheduled, revoked or cleared."""

    def __init__(self, coordinator: PgeDystrybucjaCoordinator) -> None:
        """Initialize the event entity."""
        super().__init__(
            coordinator,
            EventEntityDescription(
                key="outage_updates", translation_key="outage_updates"
            ),
        )
        self._attr_event_types = [event_type.value for event_type in OutageEventType]

    @callback
    def _handle_coordinator_update(self) -> None:
        for event in self.coordinator.events:
            self._trigger_event(event.type.value, event.attributes)
            self.async_write_ha_state()
        super()._handle_coordinator_update()
