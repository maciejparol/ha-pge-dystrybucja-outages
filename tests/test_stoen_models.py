"""Tests for reading Stoen Operator's outages."""

from datetime import datetime

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.models import (
    InvalidOutageError,
    OutageKind,
)
from custom_components.poland_power_outages.operators.stoen.models import (
    parse_failure,
    parse_lists,
    parse_planned,
)

from .conftest import load_fixture

NOW = datetime(2026, 12, 4, 9, 0, tzinfo=TIMEZONE)


def failures() -> list[object]:
    return [
        *load_fixture("stoen/failures_lv.json")["items"],
        *load_fixture("stoen/failures_hv.json")["items"],
        *load_fixture("stoen/extensive.json")["items"],
    ]


def test_planned() -> None:
    outage = parse_planned(load_fixture("stoen/planned.json")[0])
    assert outage.id == "planned-900101"
    assert outage.kind is OutageKind.PLANNED
    (window,) = outage.windows
    assert window.start == datetime(2026, 12, 4, 8, 0, 35, tzinfo=TIMEZONE)
    assert [street.name for street in outage.streets] == ["Chusany", "Trikuty"]
    assert outage.streets[0].numbers.match("6C").value == "listed"
    assert outage.description == "Wymiana złącza kablowego"
    assert outage.outline == ()


def test_failure_with_its_houses_and_outline() -> None:
    failure = parse_failure(failures()[0], NOW)
    assert failure is not None
    assert failure.id == "failure-7001"
    assert failure.kind is OutageKind.FAILURE
    (window,) = failure.windows
    assert window.start == datetime(2026, 12, 4, 7, 30, tzinfo=TIMEZONE)
    assert window.end == datetime(2026, 12, 4, 12, 0, tzinfo=TIMEZONE)
    assert [(s.name, sorted(s.numbers.numbers)) for s in failure.streets] == [
        ("ul. Chusany", ["20", "22"]),
        ("Polna", ["1"]),
    ]
    assert len(failure.outline) == 4
    assert failure.description == "Awaria kabla nN"


def test_failure_without_its_start_or_end() -> None:
    failure = parse_failure(failures()[2], NOW)
    assert failure is not None
    (window,) = failure.windows
    assert (window.start, window.end) == (NOW, None)
    assert failure.outline == ((12.0, 24.0),)


def test_planned_outages_among_failures_are_left_out() -> None:
    assert parse_failure(failures()[1], NOW) is None


def test_lists() -> None:
    found = parse_lists(load_fixture("stoen/planned.json"), failures(), NOW)
    assert [outage.id for outage in found.outages] == [
        "failure-7004",
        "failure-7001",
        "planned-900101",
        "failure-7003",
        "planned-900102",
    ]
    assert found.skipped == 2
    extensive = found.outages[0]
    assert extensive.windows[0].end is None


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ("x", "expected an object"),
        ({"id": 1, "outageStart": 5}, "expected a time"),
        ({"id": 1, "outageStart": "soon"}, "unrecognized time"),
        ({"outageStart": "2026-12-04T08:00:00"}, "without its id"),
    ],
)
def test_invalid(data: object, message: str) -> None:
    with pytest.raises(InvalidOutageError, match=message):
        parse_planned(data)


def test_failure_not_an_object() -> None:
    with pytest.raises(InvalidOutageError, match="expected an object"):
        parse_failure(["x"], NOW)


def test_aware_times() -> None:
    outage = parse_planned(
        {"id": 1, "outageStart": "2026-12-04T07:00:00Z", "outageEnd": ""}
    )
    assert outage.windows[0].start == datetime(2026, 12, 4, 8, 0, tzinfo=TIMEZONE)
    assert outage.windows[0].end is None


def test_failure_with_odd_parts() -> None:
    failure = parse_failure(
        {
            "id": 1,
            "type": "FAILURE",
            "area": "x",
            "addressList": ["x", {"streetName": "", "residenceNumber": "4"}],
        },
        NOW,
    )
    assert failure is not None
    assert (failure.outline, failure.streets) == ((), ())


def test_addresses_not_a_list() -> None:
    planned = parse_planned(
        {"id": 1, "outageStart": "2026-12-04T08:00", "addresses": 4}
    )
    failure = parse_failure({"id": 2, "type": "FAILURE", "addressList": 4.5}, NOW)
    assert failure is not None
    assert planned.streets == failure.streets == ()
