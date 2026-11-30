"""Base entity for PGE Dystrybucja."""

from collections.abc import Iterable
from datetime import datetime
from typing import Any

from homeassistant.const import Platform
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, OUTAGES_PAGE_URL
from .coordinator import PgeDystrybucjaConfigEntry, PgeDystrybucjaCoordinator
from .matching import MatchedOutage

MAX_LISTED_ADDRESSES = 10


class PgeDystrybucjaEntity(CoordinatorEntity[PgeDystrybucjaCoordinator]):
    """An entity of one watched location.

    Outage windows start and end between polls of the feed, so every entity
    also refreshes its state at the next window boundary.
    """

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PgeDystrybucjaCoordinator, description: EntityDescription
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="PGE Dystrybucja",
            model=coordinator.region_name,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=OUTAGES_PAGE_URL,
        )
        self._cancel_transition: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Schedule the first refresh at a window boundary."""
        await super().async_added_to_hass()
        self.async_on_remove(self._cancel_scheduled_transition)
        self._schedule_transition()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._schedule_transition()
        super()._handle_coordinator_update()

    @callback
    def _schedule_transition(self) -> None:
        self._cancel_scheduled_transition()
        moment = self.coordinator.data.next_transition(dt_util.now())
        if moment is not None:
            self._cancel_transition = async_track_point_in_time(
                self.hass, self._handle_transition, moment
            )

    @callback
    def _cancel_scheduled_transition(self) -> None:
        if self._cancel_transition is not None:
            self._cancel_transition()
            self._cancel_transition = None

    @callback
    def _handle_transition(self, _now: datetime) -> None:
        self._cancel_transition = None
        self._schedule_transition()
        self.async_write_ha_state()


def outage_attributes(matched: MatchedOutage, now: datetime) -> dict[str, Any]:
    """Describe an outage, focusing on its current or next window."""
    outage = matched.outage
    window = outage.current_or_next_window(now) or outage.windows[-1]
    return {
        "outage_id": outage.id,
        "kind": outage.kind.value,
        "proximity": matched.proximity.value,
        "start": window.start,
        "end": window.end,
        "description": outage.description,
    }


def describe_outage(matched: MatchedOutage) -> str:
    """Return a multi-line description of the affected area."""
    outage = matched.outage
    lines = [outage.description] if outage.description else []
    for address in outage.addresses[:MAX_LISTED_ADDRESSES]:
        place = ", ".join(filter(None, (address.city, address.street)))
        numbers = address.house_numbers.raw
        lines.append(f"{place}: {numbers}" if numbers else place)
    if len(outage.addresses) > MAX_LISTED_ADDRESSES:
        lines.append("…")
    if outage.revocation_reason:
        lines.append(outage.revocation_reason)
    return "\n".join(lines)


@callback
def async_remove_stale_entities(
    hass: HomeAssistant,
    entry: PgeDystrybucjaConfigEntry,
    platform: Platform,
    stale_keys: Iterable[str],
) -> None:
    """Remove entities that the current options no longer provide."""
    registry = er.async_get(hass)
    for key in stale_keys:
        unique_id = f"{entry.entry_id}_{key}"
        if entity_id := registry.async_get_entity_id(platform, DOMAIN, unique_id):
            registry.async_remove(entity_id)
