"""Sensors: when the next outage starts and when power comes back."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .coordinator import OutagesConfigEntry, OutagesData, Preferences
from .entity import (
    OutagesEntity,
    async_remove_stale_entities,
    outage_attributes,
)
from .models import OutageKind

PARALLEL_UPDATES = 0

type ValueFn = Callable[[OutagesData, datetime, Preferences], StateType | datetime]
type AttributesFn = Callable[
    [OutagesData, datetime, Preferences], dict[str, Any] | None
]


def _next_planned(
    data: OutagesData, now: datetime, _preferences: Preferences
) -> datetime | None:
    upcoming = data.upcoming(now)
    return upcoming[0][1] if upcoming else None


def _next_planned_attributes(
    data: OutagesData, now: datetime, _preferences: Preferences
) -> dict[str, Any] | None:
    upcoming = data.upcoming(now)
    return outage_attributes(upcoming[0][0], now) if upcoming else None


def _power_restoration(
    data: OutagesData, now: datetime, _preferences: Preferences
) -> datetime | None:
    ends = []
    for matched in data.active(now):
        window = matched.outage.current_or_next_window(now)
        if window is None or window.end is None:
            return None
        ends.append(window.end)
    return max(ends, default=None)


def _upcoming_count(data: OutagesData, now: datetime, preferences: Preferences) -> int:
    return len(data.upcoming(now, now + preferences.lookahead))


def _active_failures(
    data: OutagesData, now: datetime, _preferences: Preferences
) -> int:
    return len(data.active(now, OutageKind.FAILURE))


def _last_update(
    data: OutagesData, _now: datetime, _preferences: Preferences
) -> datetime:
    return data.fetched_at


def _no_attributes(
    _data: OutagesData, _now: datetime, _preferences: Preferences
) -> None:
    return None


@dataclass(frozen=True, kw_only=True)
class OutagesSensorEntityDescription(SensorEntityDescription):
    """Describes a sensor of a watched location."""

    value_fn: ValueFn
    attributes_fn: AttributesFn = _no_attributes
    kind: OutageKind | None = None


SENSORS: tuple[OutagesSensorEntityDescription, ...] = (
    OutagesSensorEntityDescription(
        key="next_planned_outage",
        translation_key="next_planned_outage",
        device_class=SensorDeviceClass.TIMESTAMP,
        kind=OutageKind.PLANNED,
        value_fn=_next_planned,
        attributes_fn=_next_planned_attributes,
    ),
    OutagesSensorEntityDescription(
        key="power_restoration",
        translation_key="power_restoration",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_power_restoration,
    ),
    OutagesSensorEntityDescription(
        key="upcoming_planned_outages",
        translation_key="upcoming_planned_outages",
        kind=OutageKind.PLANNED,
        value_fn=_upcoming_count,
    ),
    OutagesSensorEntityDescription(
        key="active_failures",
        translation_key="active_failures",
        kind=OutageKind.FAILURE,
        value_fn=_active_failures,
    ),
    OutagesSensorEntityDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_last_update,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OutagesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of a location."""
    coordinator = entry.runtime_data
    kinds = coordinator.preferences.kinds
    wanted = [d for d in SENSORS if d.kind is None or d.kind in kinds]
    async_remove_stale_entities(
        hass, entry, Platform.SENSOR, (d.key for d in SENSORS if d not in wanted)
    )
    async_add_entities(OutagesSensor(coordinator, d) for d in wanted)


class OutagesSensor(OutagesEntity, SensorEntity):
    """A sensor of a watched location."""

    entity_description: OutagesSensorEntityDescription
    _unrecorded_attributes = frozenset({"outage_id", "start", "end", "description"})

    @property
    def native_value(self) -> StateType | datetime:
        """Return the value."""
        return self.entity_description.value_fn(
            self.coordinator.data, dt_util.now(), self.coordinator.preferences
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return details of the outage the value refers to."""
        return self.entity_description.attributes_fn(
            self.coordinator.data, dt_util.now(), self.coordinator.preferences
        )
