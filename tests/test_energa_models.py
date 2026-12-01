"""Tests for reading Energa Operator's list of outages."""

from datetime import UTC, datetime
from typing import Any

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.models import (
    InvalidOutageError,
    OutageKind,
)
from custom_components.poland_power_outages.operators.energa.models import (
    commune_name,
    parse_feed,
    parse_shutdown,
)

from .conftest import load_fixture

NOW = datetime(2026, 12, 4, 6, 0, tzinfo=UTC)


def shutdowns() -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = load_fixture("energa/list.json")["document"][
        "payload"
    ]["shutdowns"]
    return data


def test_feed() -> None:
    feed = parse_feed(load_fixture("energa/list.json"), NOW, "version-1")
    assert len(feed.outages) == 4
    assert feed.skipped == 1
    assert (feed.fetched_at, feed.version) == (NOW, "version-1")
    starts = [outage.windows[0].start for outage in feed.outages]
    assert starts == sorted(starts)


def test_planned_outage() -> None:
    outage = parse_shutdown(shutdowns()[0])
    assert outage.id == "7d1c0a52-3f4e-4b1a-9c6d-2e8f5a7b9c01"
    assert outage.kind is OutageKind.PLANNED
    assert outage.counties == {"9034"}
    assert outage.communes == {"Stemin"}
    assert (outage.region_id, outage.region_name) == ("91", "Kukki")
    (window,) = outage.windows
    assert window.start == datetime(2026, 12, 4, 8, 0, tzinfo=TIMEZONE)
    assert window.end == datetime(2026, 12, 4, 12, 0, tzinfo=TIMEZONE)
    assert [place.locality for place in outage.places] == ["Pino Guowo", "Kukki"]


def test_failure_without_hours() -> None:
    outage = parse_shutdown(shutdowns()[1])
    assert outage.kind is OutageKind.FAILURE
    (window,) = outage.windows
    assert window.start == datetime(2026, 12, 4, 7, 30, tzinfo=TIMEZONE)


def test_windows_are_sorted() -> None:
    outage = parse_shutdown(shutdowns()[2])
    assert [window.start.day for window in outage.windows] == [7, 8]
    assert outage.communes == {"Trynina"}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"guid": None}, "id or text"),
        ({"message": 5}, "id or text"),
        ({"counties": "9034"}, "counties or areas"),
        ({"hours": [], "startDate": None}, "timestamp"),
        ({"hours": [{"fromDate": "soon", "toDate": None}]}, "unrecognized"),
        ({"hours": ["x"], "startDate": None}, "no time"),
    ],
)
def test_invalid(change: dict[str, Any], message: str) -> None:
    with pytest.raises(InvalidOutageError, match=message):
        parse_shutdown({**shutdowns()[0], **change})


def test_unknown_kind_and_local_time() -> None:
    outage = parse_shutdown(
        {
            **shutdowns()[0],
            "shutdownType": 7,
            "hours": [{"fromDate": "2026-12-04T08:00:00", "toDate": None}],
        }
    )
    assert outage.kind is OutageKind.UNKNOWN
    assert outage.windows[0].end is None


@pytest.mark.parametrize(
    "data", ["x", {"document": {}}, {"document": {"payload": {"shutdowns": {}}}}]
)
def test_no_list(data: object) -> None:
    with pytest.raises(InvalidOutageError):
        parse_feed(data, NOW, None)


def test_not_an_object() -> None:
    with pytest.raises(InvalidOutageError, match="expected an object"):
        parse_shutdown("x")


@pytest.mark.parametrize(
    ("area", "name"),
    [
        ("Kukki gmina miejska", "Kukki"),
        ("Pino  Guowo gmina wiejska", "Pino Guowo"),
        ("Stemin obszar wiejski w gminie miejsko-wiejskiej", "Stemin"),
        ("Stemin miasto w gminie miejsko-wiejskiej", "Stemin"),
        ("Nowe Miasto", "Nowe Miasto"),
    ],
)
def test_commune_name(area: str, name: str) -> None:
    assert commune_name(area) == name
