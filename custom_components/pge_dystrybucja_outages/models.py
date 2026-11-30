"""Data model of the PGE Dystrybucja outage feed."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Self

from .const import PGE_TIMEZONE
from .house_numbers import HouseNumbers

_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


class InvalidOutageError(ValueError):
    """An entry of the feed lacks data needed to interpret it."""


class OutageKind(StrEnum):
    """What caused an outage."""

    PLANNED = "planned"
    FAILURE = "failure"
    UNKNOWN = "unknown"

    @classmethod
    def from_code(cls, code: object) -> Self:
        """Map the numeric ``type`` of the feed."""
        return cls(_KIND_BY_CODE.get(code, cls.UNKNOWN))


_KIND_BY_CODE: dict[object, OutageKind] = {
    1: OutageKind.FAILURE,
    2: OutageKind.PLANNED,
}


def parse_time(value: object) -> datetime | None:
    """Parse a naive local timestamp of the feed into an aware datetime."""
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise InvalidOutageError(f"expected a timestamp, got {value!r}")
    try:
        return datetime.strptime(value, _TIME_FORMAT).replace(tzinfo=PGE_TIMEZONE)
    except ValueError as err:
        raise InvalidOutageError(f"unrecognized timestamp {value!r}") from err


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _code(value: object, width: int) -> str | None:
    """Normalize a TERYT code, which may come zero-padded or not."""
    text = _text(value)
    return text.zfill(width) if text and text.isdigit() else text


@dataclass(frozen=True, slots=True)
class TimeWindow:
    """One continuous period without power."""

    start: datetime
    end: datetime | None
    """Expected end; for failures an estimate that may move."""

    def contains(self, moment: datetime) -> bool:
        """Return whether ``moment`` falls into this window."""
        return self.start <= moment and (self.end is None or moment < self.end)

    def has_ended(self, moment: datetime) -> bool:
        """Return whether the window is over at ``moment``."""
        return self.end is not None and self.end <= moment


@dataclass(frozen=True, slots=True)
class OutageAddress:
    """A street, or a whole locality, affected by an outage."""

    city: str
    city_id: str | None
    """TERYT SIMC identifier of the locality."""

    street: str | None
    street_id: str | None
    """TERYT ULIC identifier; it names a street *name*, so it is only unique
    together with :attr:`city_id`."""

    commune: str | None
    commune_id: str | None
    county: str | None
    voivodeship: str | None
    house_numbers: HouseNumbers

    @classmethod
    def from_api(cls, data: Mapping[str, Any]) -> Self:
        """Build from one element of an entry's ``addresses``."""
        teryt = data.get("teryt") or {}
        city = _text(teryt.get("cityName"))
        if city is None:
            raise InvalidOutageError("address without a locality")
        return cls(
            city=city,
            city_id=_code(teryt.get("citySym"), 7),
            street=_text(teryt.get("streetName")),
            street_id=_code(teryt.get("streetSymUl"), 5),
            commune=_text(teryt.get("communeName")),
            commune_id=_code(teryt.get("communeCode"), 6),
            county=_text(teryt.get("countyName")),
            voivodeship=_text(teryt.get("voivodeshipName")),
            house_numbers=HouseNumbers.parse(data.get("numbers")),
        )


@dataclass(frozen=True, slots=True)
class Outage:
    """One published outage, planned or a failure."""

    id: int
    uuid: str | None
    kind: OutageKind
    type_code: object
    region_id: str
    region_name: str | None
    description: str
    windows: tuple[TimeWindow, ...]
    """Non-empty and sorted by start."""

    revoked: bool
    revocation_reason: str | None
    addresses: tuple[OutageAddress, ...]
    area: tuple[tuple[float, float], ...]
    """Rough outline as ``(latitude, longitude)`` pairs; not reliable enough
    to decide whether an address is affected."""

    created_at: datetime | None
    updated_at: datetime | None

    @property
    def start(self) -> datetime:
        """Start of the first window."""
        return self.windows[0].start

    @property
    def end(self) -> datetime | None:
        """End of the last window, if known."""
        return self.windows[-1].end

    def is_active(self, moment: datetime) -> bool:
        """Return whether power is off at ``moment`` because of this outage."""
        return not self.revoked and any(w.contains(moment) for w in self.windows)

    def has_ended(self, moment: datetime) -> bool:
        """Return whether all windows are over at ``moment``."""
        return all(window.has_ended(moment) for window in self.windows)

    def current_or_next_window(self, moment: datetime) -> TimeWindow | None:
        """Return the window in progress at ``moment``, else the next one."""
        return next((w for w in self.windows if not w.has_ended(moment)), None)

    @classmethod
    def from_api(cls, data: Mapping[str, Any]) -> Self:
        """Build from one entry of the feed."""
        try:
            outage_id = int(data["id"])
        except (KeyError, TypeError, ValueError) as err:
            raise InvalidOutageError("entry without a numeric id") from err
        region_id = _text(data.get("regionIdentifier"))
        if region_id is None:
            raise InvalidOutageError(f"entry {outage_id} without a region")

        windows = _parse_windows(data)
        if not windows:
            raise InvalidOutageError(f"entry {outage_id} without a start time")

        return cls(
            id=outage_id,
            uuid=_text(data.get("uuid")),
            kind=OutageKind.from_code(data.get("type")),
            type_code=data.get("type"),
            region_id=region_id,
            region_name=_text(data.get("regionName")),
            description=_text(data.get("description")) or "",
            windows=windows,
            revoked=bool(data.get("revoked")),
            revocation_reason=_text(data.get("revokedDescription")),
            addresses=tuple(
                OutageAddress.from_api(address)
                for address in data.get("addresses") or ()
            ),
            area=tuple(_parse_area(data.get("coordinates"))),
            created_at=parse_time(data.get("createdAt")),
            updated_at=parse_time(data.get("updatedAt")),
        )


def _parse_windows(data: Mapping[str, Any]) -> tuple[TimeWindow, ...]:
    ranges = data.get("dateRanges") or [
        {"startAt": data.get("startAt"), "stopAt": data.get("stopAt")}
    ]
    windows: list[TimeWindow] = []
    for item in ranges:
        start = parse_time(item.get("startAt"))
        if start is not None:
            windows.append(TimeWindow(start, parse_time(item.get("stopAt"))))
    return tuple(sorted(windows, key=lambda window: window.start))


def _parse_area(points: object) -> list[tuple[float, float]]:
    if not isinstance(points, list):
        return []
    area: list[tuple[float, float]] = []
    for point in points:
        try:
            area.append((float(point["latitude"]), float(point["longitude"])))
        except KeyError, TypeError, ValueError:
            continue
    return area
