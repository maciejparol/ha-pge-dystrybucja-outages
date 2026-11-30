"""Binary sensors: is power off at the location right now."""

from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import OutagesConfigEntry
from .entity import (
    OutagesEntity,
    async_remove_stale_entities,
    outage_attributes,
)
from .matching import MatchedOutage
from .models import OutageKind

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class OutagesBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes a binary sensor for outages of one kind, or of any kind."""

    kind: OutageKind | None = None
    # An outage is a problem: on means power is off.
    device_class: BinarySensorDeviceClass | None = BinarySensorDeviceClass.PROBLEM


BINARY_SENSORS: tuple[OutagesBinarySensorEntityDescription, ...] = (
    OutagesBinarySensorEntityDescription(
        key="power_outage", translation_key="power_outage"
    ),
    OutagesBinarySensorEntityDescription(
        key="failure", translation_key="failure", kind=OutageKind.FAILURE
    ),
    OutagesBinarySensorEntityDescription(
        key="planned_outage", translation_key="planned_outage", kind=OutageKind.PLANNED
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OutagesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of a location."""
    coordinator = entry.runtime_data
    kinds = coordinator.preferences.kinds
    wanted = [d for d in BINARY_SENSORS if d.kind is None or d.kind in kinds]
    async_remove_stale_entities(
        hass,
        entry,
        Platform.BINARY_SENSOR,
        (d.key for d in BINARY_SENSORS if d not in wanted),
    )
    async_add_entities(OutagesBinarySensor(coordinator, d) for d in wanted)


class OutagesBinarySensor(OutagesEntity, BinarySensorEntity):
    """On while an outage is in progress at the location."""

    entity_description: OutagesBinarySensorEntityDescription
    _unrecorded_attributes = frozenset({"outage_id", "start", "end", "description"})

    def _active(self) -> list[MatchedOutage]:
        return self.coordinator.data.active(dt_util.now(), self.entity_description.kind)

    @property
    def is_on(self) -> bool:
        """Return whether power is off."""
        return bool(self._active())

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Describe the most specific outage in progress."""
        if active := self._active():
            return outage_attributes(active[0], dt_util.now())
        return None
