"""Tests for reading the PGE Dystrybucja feed."""

from collections import Counter
from datetime import datetime, timedelta
from typing import Any

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.models import (
    InvalidOutageError,
    OutageKind,
    TimeWindow,
)
from custom_components.poland_power_outages.operators.pge.feed import (
    parse_outage,
    parse_time,
)


def at(text: str) -> datetime:
    """Return a Warsaw time from ``YYYY-MM-DD HH:MM``."""
    parsed = parse_time(f"{text}:00")
    assert parsed is not None
    return parsed


def entry(**overrides: Any) -> dict[str, Any]:  # noqa: ANN401
    base: dict[str, Any] = {
        "id": 1,
        "uuid": "b0dde630-69c0-47a8-b1dd-2e2847af48c2",
        "type": 2,
        "regionIdentifier": "21",
        "regionName": "Trynina-Steno",
        "description": "Pino Guowo",
        "startAt": "2026-12-03 08:00:00",
        "stopAt": "2026-12-03 11:00:00",
        "dateRanges": [],
        "revoked": False,
        "revokedDescription": None,
        "addresses": [],
        "coordinates": [],
        "createdAt": "2026-11-28 10:00:00",
        "updatedAt": None,
    }
    return base | overrides


def test_full_feed_parses(full_feed: list[dict[str, Any]]) -> None:
    outages = [parse_outage(item) for item in full_feed]
    kinds = Counter(outage.kind for outage in outages)
    assert kinds == {OutageKind.PLANNED: 886, OutageKind.FAILURE: 9}
    assert sum(len(outage.windows) > 1 for outage in outages) == 41
    for outage in outages:
        assert outage.start.tzinfo is TIMEZONE
        starts = [window.start for window in outage.windows]
        assert starts == sorted(starts)
        assert outage.addresses


def test_real_entry_fields(region_feed: list[dict[str, Any]]) -> None:
    outage = parse_outage(region_feed[0])
    assert outage.id == "641927"
    assert outage.kind is OutageKind.FAILURE
    assert outage.region_id == "21"
    assert outage.start == parse_time("2026-11-30 07:52:48")
    assert outage.end == at("2026-11-30 09:00")
    address = outage.addresses[0]
    assert (address.city, address.city_id) == ("Pino Guowo", "9000625")
    assert address.street is None
    assert address.commune_id == "903405"
    assert "33b" in address.house_numbers.numbers
    assert outage.area[0] == (11.464, 28.263)


def test_windows_from_date_ranges() -> None:
    outage = parse_outage(
        entry(
            dateRanges=[
                {"startAt": "2026-12-04 08:00:00", "stopAt": "2026-12-04 12:00:00"},
                {"startAt": "2026-12-03 08:00:00", "stopAt": "2026-12-03 12:00:00"},
                {"startAt": None, "stopAt": "2026-12-05 12:00:00"},
            ]
        )
    )
    assert outage.windows == (
        TimeWindow(at("2026-12-03 08:00"), at("2026-12-03 12:00")),
        TimeWindow(at("2026-12-04 08:00"), at("2026-12-04 12:00")),
    )
    assert outage.start == at("2026-12-03 08:00")
    assert outage.end == at("2026-12-04 12:00")


def test_lifecycle_helpers() -> None:
    outage = parse_outage(
        entry(
            dateRanges=[
                {"startAt": "2026-12-03 08:00:00", "stopAt": "2026-12-03 12:00:00"},
                {"startAt": "2026-12-04 08:00:00", "stopAt": "2026-12-04 12:00:00"},
            ]
        )
    )
    before, during, between = (
        at("2026-12-03 07:00"),
        at("2026-12-03 09:00"),
        at("2026-12-03 18:00"),
    )
    after = at("2026-12-04 12:00")
    assert not outage.is_active(before)
    assert outage.is_active(during)
    assert not outage.is_active(between)
    assert not outage.is_active(after)
    assert outage.current_or_next_window(during) == outage.windows[0]
    assert outage.current_or_next_window(between) == outage.windows[1]
    assert outage.current_or_next_window(after) is None
    assert outage.has_ended(after)
    assert not outage.has_ended(between)


def test_revoked_is_never_active() -> None:
    outage = parse_outage(entry(revoked=True, revokedDescription="Odwołane"))
    assert not outage.is_active(at("2026-12-03 09:00"))
    assert outage.revocation_reason == "Odwołane"


def test_open_ended_window() -> None:
    outage = parse_outage(entry(stopAt=None))
    assert outage.end is None
    assert outage.is_active(at("2026-12-03 08:00") + timedelta(days=30))
    assert not outage.has_ended(at("2027-01-01 00:00"))


@pytest.mark.parametrize(
    ("code", "kind"),
    [(1, OutageKind.FAILURE), (2, OutageKind.PLANNED), (7, OutageKind.UNKNOWN)],
)
def test_kind(code: int, kind: OutageKind) -> None:
    outage = parse_outage(entry(type=code))
    assert outage.kind is kind
    assert outage.type_code == code


def test_teryt_codes_are_zero_padded() -> None:
    outage = parse_outage(
        entry(
            addresses=[
                {
                    "numbers": "1",
                    "teryt": {
                        "cityName": "Linewo",
                        "citySym": "912345",
                        "streetName": "ul. Kilark",
                        "streetSymUl": "9876",
                        "communeCode": "81234",
                    },
                }
            ]
        )
    )
    address = outage.addresses[0]
    assert (address.city_id, address.street_id, address.commune_id) == (
        "0912345",
        "09876",
        "081234",
    )


def test_area_skips_broken_points() -> None:
    outage = parse_outage(
        entry(
            coordinates=[
                {"latitude": 51.1, "longitude": 19.1},
                {"latitude": "x", "longitude": 19.2},
                {"longitude": 19.3},
                None,
            ]
        )
    )
    assert outage.area == ((51.1, 19.1),)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"id": None}, "numeric id"),
        ({"id": "abc"}, "numeric id"),
        ({"regionIdentifier": ""}, "region"),
        ({"startAt": None, "dateRanges": []}, "start time"),
        ({"startAt": "03.12.2026 08:00"}, "unrecognized timestamp"),
        ({"addresses": [{"numbers": "1", "teryt": {}}]}, "locality"),
    ],
)
def test_invalid_entries(overrides: dict[str, Any], message: str) -> None:
    with pytest.raises(InvalidOutageError, match=message):
        parse_outage(entry(**overrides))


def test_parse_time() -> None:
    assert parse_time(None) is None
    assert parse_time("") is None
    assert parse_time("2026-07-01 12:00:00") == datetime(
        2026, 7, 1, 12, tzinfo=TIMEZONE
    )
    with pytest.raises(InvalidOutageError, match="expected a timestamp"):
        parse_time(1764489600)
