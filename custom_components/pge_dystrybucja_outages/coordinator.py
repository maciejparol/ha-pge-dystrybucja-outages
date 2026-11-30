"""Data update coordinator for PGE Dystrybucja."""

import asyncio
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
import logging
from typing import Any, NotRequired, Self, TypedDict

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .api import (
    OutageFeed,
    PgeDystrybucjaBlockedError,
    PgeDystrybucjaClient,
    PgeDystrybucjaError,
)
from .const import (
    CONF_CITY,
    CONF_CITY_ID,
    CONF_COMMUNE_ID,
    CONF_HOUSE_NUMBER,
    CONF_INCLUDE_UNCERTAIN,
    CONF_LOOKAHEAD_DAYS,
    CONF_OUTAGE_KINDS,
    CONF_REMINDER_HOURS,
    CONF_SCOPE,
    CONF_SHOW_REVOKED,
    CONF_STREET,
    CONF_STREET_ID,
    DEFAULT_OPTIONS,
    DOMAIN,
    EVENT_OUTAGE,
    FEED_CACHE_TTL,
    ISSUE_FEED_BLOCKED,
    ISSUE_REGION_UNKNOWN,
    REGION_CHECK_INTERVAL,
    UNKNOWN_REGION_MAX_UPDATE_INTERVAL,
    UNKNOWN_REGION_UPDATE_INTERVAL,
    UPDATE_INTERVAL,
)
from .matching import (
    Location,
    MatchedOutage,
    Proximity,
    Scope,
    match_outages,
    reported_proximities,
)
from .models import OutageKind
from .regions import detect_region, region_name

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1

type PgeDystrybucjaConfigEntry = ConfigEntry[PgeDystrybucjaCoordinator]

DATA_FEEDS: HassKey[RegionFeedCache] = HassKey(f"{DOMAIN}_feeds")


class OutageEventType(StrEnum):
    """What happened to an outage between two updates."""

    PLANNED_OUTAGE_ANNOUNCED = "planned_outage_announced"
    FAILURE_REPORTED = "failure_reported"
    OUTAGE_RESCHEDULED = "outage_rescheduled"
    OUTAGE_REVOKED = "outage_revoked"
    OUTAGE_CLEARED = "outage_cleared"
    PLANNED_OUTAGE_REMINDER = "planned_outage_reminder"


class KnownOutage(TypedDict):
    """What is remembered about an outage to tell what changed."""

    kind: str
    proximity: str
    description: str
    windows: list[list[str | None]]
    revoked: bool


class StoredState(TypedDict):
    """Persisted between restarts: what was seen, and the learned region."""

    preferences: str
    outages: dict[str, KnownOutage]
    region_id: str | None
    region_name: str | None
    region_checked_at: str | None
    reminded: NotRequired[list[str]]
    """Planned outage windows already reminded of, as ``"<id>@<start>"``."""


@dataclass(frozen=True, slots=True)
class OutageEvent:
    """A change worth telling automations about."""

    type: OutageEventType
    outage_id: int
    current: KnownOutage
    previous: KnownOutage | None = None
    window: tuple[str, str | None] | None = None
    """The one window a reminder is about; others describe the whole outage."""

    @property
    def attributes(self) -> dict[str, Any]:
        """Return the attributes of the event entity."""
        start, end = self.window or (
            self.current["windows"][0][0],
            self.current["windows"][-1][1],
        )
        attributes: dict[str, Any] = {
            "outage_id": self.outage_id,
            "kind": self.current["kind"],
            "proximity": self.current["proximity"],
            "start": start,
            "end": end,
            "description": self.current["description"],
        }
        if (
            self.previous is not None
            and self.type is OutageEventType.OUTAGE_RESCHEDULED
        ):
            attributes["previous_start"] = self.previous["windows"][0][0]
            attributes["previous_end"] = self.previous["windows"][-1][1]
        return attributes


@dataclass(frozen=True, slots=True)
class Preferences:
    """What the user wants to hear about, from the options of the entry."""

    scope: Scope
    include_uncertain: bool
    kinds: frozenset[OutageKind]
    lookahead: timedelta
    show_revoked: bool
    reminder: timedelta
    """How long before a planned outage to remind of it; zero for never."""

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> Self:
        """Read the options, falling back to the defaults."""
        merged = {**DEFAULT_OPTIONS, **options}
        return cls(
            scope=Scope(merged[CONF_SCOPE]),
            include_uncertain=bool(merged[CONF_INCLUDE_UNCERTAIN]),
            kinds=frozenset(OutageKind(kind) for kind in merged[CONF_OUTAGE_KINDS]),
            lookahead=timedelta(days=int(merged[CONF_LOOKAHEAD_DAYS])),
            show_revoked=bool(merged[CONF_SHOW_REVOKED]),
            reminder=timedelta(hours=int(merged[CONF_REMINDER_HOURS])),
        )

    @property
    def proximities(self) -> frozenset[Proximity]:
        """Return the proximities that are reported."""
        return reported_proximities(
            self.scope, include_uncertain=self.include_uncertain
        )

    @property
    def key(self) -> str:
        """Identify the filter: events are only comparable under the same one."""
        kinds = ",".join(sorted(self.kinds))
        return f"{self.scope}|{self.include_uncertain}|{kinds}"

    def reports(self, matched: MatchedOutage) -> bool:
        """Return whether an outage passes the filter."""
        kind = matched.outage.kind
        return matched.proximity in self.proximities and (
            kind in self.kinds or kind is OutageKind.UNKNOWN
        )


@dataclass(frozen=True, slots=True)
class PgeDystrybucjaData:
    """Outages relevant to one location, as of one download of the feed."""

    outages: tuple[MatchedOutage, ...]
    """Reported outages that have not ended, by start, revoked ones included."""

    fetched_at: datetime = field(compare=False)
    skipped: int = field(compare=False)
    region_outages: int = field(compare=False)

    def active(
        self, now: datetime, kind: OutageKind | None = None
    ) -> list[MatchedOutage]:
        """Return outages in progress, most specific first."""
        active = [
            item
            for item in self.outages
            if item.outage.is_active(now) and (kind is None or item.outage.kind is kind)
        ]
        return sorted(active, key=lambda item: item.proximity.rank)

    def upcoming(
        self, now: datetime, until: datetime | None = None
    ) -> list[tuple[MatchedOutage, datetime]]:
        """Return planned outages with a window starting after ``now``.

        Each outage comes with the start of its next window, earliest first.
        """
        upcoming: list[tuple[MatchedOutage, datetime]] = []
        for item in self.outages:
            if item.outage.revoked or item.outage.kind is OutageKind.FAILURE:
                continue
            starts = [w.start for w in item.outage.windows if w.start > now]
            if starts and (until is None or starts[0] <= until):
                upcoming.append((item, starts[0]))
        return sorted(upcoming, key=lambda pair: pair[1])

    def next_transition(self, now: datetime) -> datetime | None:
        """Return the next moment an outage starts or ends."""
        moments = [
            moment
            for item in self.outages
            if not item.outage.revoked
            for window in item.outage.windows
            for moment in (window.start, window.end)
            if moment is not None and moment > now
        ]
        return min(moments, default=None)


def remember(matched: MatchedOutage) -> KnownOutage:
    """Describe an outage as far as change detection needs it."""
    outage = matched.outage
    return {
        "kind": outage.kind.value,
        "proximity": matched.proximity.value,
        "description": outage.description,
        "windows": [
            [
                window.start.isoformat(),
                window.end.isoformat() if window.end else None,
            ]
            for window in outage.windows
        ],
        "revoked": outage.revoked,
    }


def detect_events(
    known: Mapping[str, KnownOutage],
    current: Iterable[MatchedOutage],
    now: datetime,
) -> tuple[list[OutageEvent], dict[str, KnownOutage]]:
    """Compare the outages with those seen before.

    Returns the events and the new state to remember.
    """
    events: list[OutageEvent] = []
    seen: dict[str, KnownOutage] = {}
    for matched in current:
        key = str(matched.outage.id)
        state = seen[key] = remember(matched)
        before = known.get(key)
        if before is None:
            if not matched.outage.revoked:
                events.append(
                    OutageEvent(
                        OutageEventType.FAILURE_REPORTED
                        if matched.outage.kind is OutageKind.FAILURE
                        else OutageEventType.PLANNED_OUTAGE_ANNOUNCED,
                        matched.outage.id,
                        state,
                    )
                )
        elif state["revoked"] and not before["revoked"]:
            events.append(
                OutageEvent(OutageEventType.OUTAGE_REVOKED, matched.outage.id, state)
            )
        elif state["windows"] != before["windows"]:
            events.append(
                OutageEvent(
                    OutageEventType.OUTAGE_RESCHEDULED,
                    matched.outage.id,
                    state,
                    before,
                )
            )
    for key, before in known.items():
        if key in seen or before["revoked"]:
            continue
        end = before["windows"][-1][1]
        # Gone before its end: fixed early, or taken off the feed.
        if end is None or dt_util.parse_datetime(end, raise_on_error=True) > now:
            events.append(OutageEvent(OutageEventType.OUTAGE_CLEARED, int(key), before))
    return events, seen


class RegionFeedCache:
    """Share downloads of the feed between locations in the same region."""

    def __init__(self, client: PgeDystrybucjaClient) -> None:
        """Initialize an empty cache."""
        self.client = client
        self._feeds: dict[str | None, OutageFeed] = {}
        self._locks: defaultdict[str | None, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def async_get(self, region_id: str | None) -> OutageFeed:
        """Return a region's feed, or the national one for ``None``.

        A cached copy younger than the server-side cache is reused.
        """
        async with self._locks[region_id]:
            feed = self._feeds.get(region_id)
            if feed is None or dt_util.utcnow() - feed.fetched_at >= FEED_CACHE_TTL:
                feed = await self.client.async_get_outages(region_id)
                self._feeds[region_id] = feed
            return feed


def location_from_data(data: Mapping[str, Any]) -> Location:
    """Build the watched location from the data of a config entry."""
    return Location(
        city=data[CONF_CITY],
        city_id=data.get(CONF_CITY_ID),
        commune_id=data.get(CONF_COMMUNE_ID),
        street=data.get(CONF_STREET),
        street_id=data.get(CONF_STREET_ID),
        house_number=data.get(CONF_HOUSE_NUMBER),
    )


class PgeDystrybucjaCoordinator(DataUpdateCoordinator[PgeDystrybucjaData]):
    """Fetch the region's outages and keep those relevant to one location."""

    config_entry: PgeDystrybucjaConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PgeDystrybucjaConfigEntry,
        feeds: RegionFeedCache,
    ) -> None:
        """Initialize the coordinator of one watched location."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )
        self.location = location_from_data(entry.data)
        self.region_id: str | None = None
        self.region_name: str | None = None
        self.preferences = Preferences.from_options(entry.options)
        self.events: list[OutageEvent] = []
        self._feeds = feeds
        self._store: Store[StoredState] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._known: dict[str, KnownOutage] | None = None
        self._region_checked_at: datetime | None = None
        self._unknown_region_interval = UNKNOWN_REGION_UPDATE_INTERVAL
        self._reminded: set[str] = set()
        self._unsub_reminder: CALLBACK_TYPE | None = None
        self._saved: StoredState | None = None

    @property
    def region_issue_id(self) -> str:
        """Return the id of the repair issue about an unknown region."""
        return f"{ISSUE_REGION_UNKNOWN}_{self.config_entry.entry_id}"

    async def _async_setup(self) -> None:
        stored = await self._store.async_load()
        if not stored:
            return
        if stored["preferences"] == self.preferences.key:
            self._known = stored["outages"]
        self.region_id = stored.get("region_id")
        self.region_name = stored.get("region_name")
        if checked_at := stored.get("region_checked_at"):
            self._region_checked_at = dt_util.parse_datetime(checked_at)
        self._reminded = set(stored.get("reminded", []))

    async def _async_update_data(self) -> PgeDystrybucjaData:
        self.events = []
        try:
            feed = await self._async_fetch()
        except PgeDystrybucjaBlockedError as err:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_FEED_BLOCKED,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_FEED_BLOCKED,
            )
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="feed_blocked"
            ) from err
        except PgeDystrybucjaError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="feed_unavailable",
                translation_placeholders={"error": str(err)},
            ) from err
        ir.async_delete_issue(self.hass, DOMAIN, ISSUE_FEED_BLOCKED)

        now = dt_util.now()
        data = self.build_data(feed, now)
        events, known = detect_events(self._known or {}, data.outages, now)
        due, upcoming = self._reminders(data, now)
        if self._known is not None:
            # Without history the first download is a baseline, not news. An
            # outage announced this close to its start needs no reminder too.
            announced = {
                event.outage_id
                for event in events
                if event.type is OutageEventType.PLANNED_OUTAGE_ANNOUNCED
            }
            self.events = [
                *events,
                *(event for _, event in due if event.outage_id not in announced),
            ]
        self._known = known
        current = {str(matched.outage.id) for matched in data.outages}
        self._reminded = {
            key for key in self._reminded if key.partition("@")[0] in current
        } | {key for key, _ in due}
        await self._async_save()
        self._fire_on_bus(self.events)
        self._schedule_reminder(upcoming)
        return data

    def _reminders(
        self, data: PgeDystrybucjaData, now: datetime
    ) -> tuple[list[tuple[str, OutageEvent]], datetime | None]:
        """Return the reminders due now, and when the next one is due."""
        lead = self.preferences.reminder
        due: list[tuple[str, OutageEvent]] = []
        upcoming: datetime | None = None
        if not lead:
            return due, upcoming
        for matched in data.outages:
            outage = matched.outage
            if outage.kind is not OutageKind.PLANNED or outage.revoked:
                continue
            for window in outage.windows:
                key = f"{outage.id}@{window.start.isoformat()}"
                if window.start <= now or key in self._reminded:
                    continue
                if (remind_at := window.start - lead) > now:
                    upcoming = min(upcoming or remind_at, remind_at)
                    continue
                end = window.end.isoformat() if window.end else None
                due.append(
                    (
                        key,
                        OutageEvent(
                            OutageEventType.PLANNED_OUTAGE_REMINDER,
                            outage.id,
                            remember(matched),
                            window=(window.start.isoformat(), end),
                        ),
                    )
                )
        return due, upcoming

    @callback
    def _schedule_reminder(self, when: datetime | None) -> None:
        if self._unsub_reminder is not None:
            self._unsub_reminder()
            self._unsub_reminder = None
        if when is not None:
            self._unsub_reminder = async_track_point_in_time(
                self.hass, self._async_remind, when
            )

    async def _async_remind(self, _now: datetime) -> None:
        """Fire the reminders that are due, between two downloads."""
        self._unsub_reminder = None
        due, upcoming = self._reminders(self.data, dt_util.now())
        if due:
            self._reminded |= {key for key, _ in due}
            self.events = [event for _, event in due]
            await self._async_save()
            self.async_update_listeners()
            self._fire_on_bus(self.events)
        self._schedule_reminder(upcoming)

    @callback
    def _fire_on_bus(self, events: list[OutageEvent]) -> None:
        """Repeat the events on the bus, where one automation sees every address."""
        if not events:
            return
        entry = self.config_entry
        device = dr.async_get(self.hass).async_get_device_by_identifier(
            (DOMAIN, entry.entry_id), entry.entry_id
        )
        location = (device.name_by_user or device.name) if device else None
        for event in events:
            self.hass.bus.async_fire(
                EVENT_OUTAGE,
                {
                    "event_type": event.type.value,
                    "device_id": device.id if device else None,
                    "entry_id": entry.entry_id,
                    "location": location or entry.title,
                    **event.attributes,
                },
            )

    async def async_shutdown(self) -> None:
        """Stop the reminders, then the coordinator."""
        self._schedule_reminder(None)
        await super().async_shutdown()

    async def _async_fetch(self) -> OutageFeed:
        """Fetch the region's feed, learning or verifying the region first."""
        now = dt_util.utcnow()
        if (
            self.region_id is not None
            and self._region_checked_at is not None
            and now - self._region_checked_at < REGION_CHECK_INTERVAL
        ):
            return await self._feeds.async_get(self.region_id)

        feed = await self._feeds.async_get(None)
        self._region_checked_at = now
        if (region_id := detect_region(feed.outages, self.location)) is not None:
            self.region_id = region_id
            self.region_name = region_name(feed.outages, region_id) or region_id
            self.update_interval = UPDATE_INTERVAL
            self._unknown_region_interval = UNKNOWN_REGION_UPDATE_INTERVAL
            ir.async_delete_issue(self.hass, DOMAIN, self.region_issue_id)
        elif self.region_id is None:
            # Nothing published anywhere near: possibly outside PGE's area.
            # Each check downloads the whole country, so back off.
            self.update_interval = self._unknown_region_interval
            self._unknown_region_interval = min(
                self._unknown_region_interval * 2, UNKNOWN_REGION_MAX_UPDATE_INTERVAL
            )
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self.region_issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_REGION_UNKNOWN,
                translation_placeholders={"location": self.config_entry.title},
            )
        return feed

    async def _async_save(self) -> None:
        state: StoredState = {
            "preferences": self.preferences.key,
            "outages": self._known or {},
            "region_id": self.region_id,
            "region_name": self.region_name,
            "region_checked_at": (
                self._region_checked_at.isoformat() if self._region_checked_at else None
            ),
            "reminded": sorted(self._reminded),
        }
        if state != self._saved:
            self._saved = state
            await self._store.async_save(state)

    def build_data(self, feed: OutageFeed, now: datetime) -> PgeDystrybucjaData:
        """Keep the outages the preferences ask for."""
        reported = [
            matched
            for matched in match_outages(feed.outages, self.location)
            if self.preferences.reports(matched) and not matched.outage.has_ended(now)
        ]
        reported.sort(key=lambda matched: (matched.outage.start, matched.outage.id))
        return PgeDystrybucjaData(
            outages=tuple(reported),
            fetched_at=feed.fetched_at,
            skipped=feed.skipped,
            region_outages=len(feed.outages),
        )


async def async_remove_store(hass: HomeAssistant, entry_id: str) -> None:
    """Forget what was seen at a location whose entry is being removed."""
    store: Store[StoredState] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
    await store.async_remove()
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_REGION_UNKNOWN}_{entry_id}")
