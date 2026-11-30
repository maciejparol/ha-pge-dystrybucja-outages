"""Tests for the data model of the TAURON Dystrybucja service."""

from datetime import datetime
from typing import Any

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.models import (
    InvalidOutageError,
    OutageKind,
    TimeWindow,
)
from custom_components.poland_power_outages.operators.tauron.models import (
    TauronCity,
    TauronOutageList,
    TauronStreet,
    parse_outages,
    parse_time,
)

from .conftest import load_fixture

FETCHED_AT = datetime(2026, 11, 30, 22, 0, tzinfo=TIMEZONE)
TWO_WINDOWS = "8c2d6f0a-5b7e-4d1c-a3f2-9e4b1c7d2a10"
AT_ADDRESS = "89f41d39-6cdb-4063-a9dc-c0ebcdc4a248"


def local(
    year: int, month: int, day: int, hour: int, minute: int, *rest: int
) -> datetime:
    second, microsecond = (*rest, 0, 0)[:2]
    return datetime(
        year, month, day, hour, minute, second, microsecond, tzinfo=TIMEZONE
    )


@pytest.fixture
def address_answer() -> dict[str, Any]:
    data: dict[str, Any] = load_fixture("tauron/address_outages.json")
    return data


def test_city() -> None:
    city = TauronCity.from_api(load_fixture("tauron/city.json"))
    assert city == TauronCity(
        gaid=90731,
        simc="9000731",
        name="Wyrzyki Dolne",
        commune="Wyrzyki",
        county="tarnicki",
        voivodeship="Mroczne",
        commune_gaid=9017,
        county_gaid=901,
        voivodeship_gaid=90,
    )


def test_codes_are_zero_padded() -> None:
    city = TauronCity.from_api({**load_fixture("tauron/city.json"), "GUS": 940000})
    street = TauronStreet.from_api(
        {**load_fixture("tauron/street.json"), "StreetGUS": 1}
    )
    assert city.simc == "0940000"
    assert street.ulic == "00001"


@pytest.mark.parametrize(
    "change",
    [{"GAID": None}, {"OwnerGAID": "x"}, {"Name": " "}, {"ProvinceGAID": True}],
)
def test_incomplete_city(change: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match=r"GAID|name"):
        TauronCity.from_api({**load_fixture("tauron/city.json"), **change})


def test_street() -> None:
    street = TauronStreet.from_api(load_fixture("tauron/street.json"))
    assert street == TauronStreet(
        gaid=904170,
        ulic="90417",
        name="Kruczka",
        full_name="ul. Jana Kruczka",
        city_gaid=90731,
    )


def test_street_without_full_name() -> None:
    data = {**load_fixture("tauron/street.json"), "FullName": None}
    assert TauronStreet.from_api(data).full_name == "Kruczka"


@pytest.mark.parametrize("change", [{"Name": None}, {"GAID": "x"}, {"OwnerGAID": None}])
def test_incomplete_street(change: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match=r"GAID|name"):
        TauronStreet.from_api({**load_fixture("tauron/street.json"), **change})


def test_address_answer(address_answer: dict[str, Any]) -> None:
    answer = TauronOutageList.from_api(address_answer, FETCHED_AT)

    assert answer.in_service_area
    assert answer.area_ids == {37}
    assert answer.address_point_id == 7001234
    assert answer.skipped == 0
    assert answer.fetched_at == FETCHED_AT
    assert [(o.kind, o.start) for o in answer.outages] == [
        (OutageKind.FAILURE, local(2026, 11, 30, 6, 54, 20, 140000)),
        (OutageKind.PLANNED, local(2026, 12, 1, 7, 0)),
        (OutageKind.PLANNED, local(2026, 12, 3, 8, 0)),
        (OutageKind.PLANNED, local(2026, 12, 4, 7, 0)),
    ]


def test_windows_of_an_outage_are_joined(address_answer: dict[str, Any]) -> None:
    outages = TauronOutageList.from_api(address_answer, FETCHED_AT).outages
    outage = next(o for o in outages if o.id == TWO_WINDOWS)

    assert outage.windows == (
        TimeWindow(local(2026, 12, 1, 7, 0), local(2026, 12, 1, 8, 0)),
        TimeWindow(local(2026, 12, 1, 16, 0), local(2026, 12, 1, 17, 0)),
    )
    assert outage.end == local(2026, 12, 1, 17, 0)
    assert outage.address_point_ids == {7001301, 7001302, 7001303}
    assert outage.updated_at == local(2026, 11, 25, 9, 0, 35, 772000)
    assert outage.message == "Wyrzyki Dolne: Lipowa 1-15, Polna."


def test_windows_are_joined_in_any_order(address_answer: dict[str, Any]) -> None:
    items = address_answer["OutageItems"]
    forward, _ = parse_outages(items)
    backward, _ = parse_outages(reversed(items))
    assert forward == backward


def test_affected_address_point(address_answer: dict[str, Any]) -> None:
    answer = TauronOutageList.from_api(address_answer, FETCHED_AT)
    affecting = [
        o.id for o in answer.outages if o.affects_address_point(answer.address_point_id)
    ]
    assert affecting == [AT_ADDRESS]
    assert not answer.outages[0].affects_address_point(None)


def test_commune_answer() -> None:
    answer = TauronOutageList.from_api(
        load_fixture("tauron/commune_outages.json"), FETCHED_AT
    )
    assert answer.in_service_area
    assert answer.address_point_id is None
    (failure,) = answer.outages
    assert failure.kind is OutageKind.FAILURE
    assert failure.message == "Wyrzyki Górne"
    assert failure.address_point_ids == frozenset()


@pytest.mark.parametrize(
    "change", [{}, {"IdsWWW": [0]}, {"IdsWWW": []}, {"IdsWWW": None}]
)
def test_outside_the_service_area(change: dict[str, Any]) -> None:
    data = {**load_fixture("tauron/not_served.json"), **change}
    answer = TauronOutageList.from_api(data, FETCHED_AT)
    assert not answer.in_service_area
    assert answer.outages == ()


def test_missing_items_mean_none() -> None:
    data = {**load_fixture("tauron/not_served.json"), "OutageItems": None}
    assert TauronOutageList.from_api(data, FETCHED_AT).outages == ()


def test_items_must_be_a_list() -> None:
    data = {**load_fixture("tauron/not_served.json"), "OutageItems": {"a": 1}}
    with pytest.raises(TypeError, match="dict"):
        TauronOutageList.from_api(data, FETCHED_AT)


@pytest.mark.parametrize(
    ("type_id", "kind"),
    [(1, OutageKind.PLANNED), (2, OutageKind.FAILURE), (3, OutageKind.UNKNOWN)],
)
def test_kinds(address_answer: dict[str, Any], type_id: int, kind: OutageKind) -> None:
    item = {**address_answer["OutageItems"][0], "TypeId": type_id}
    (outages, _) = parse_outages([item])
    assert outages[0].kind is kind
    assert outages[0].type_code == type_id


def test_inactive(address_answer: dict[str, Any]) -> None:
    item = {**address_answer["OutageItems"][0], "IsActive": False}
    (outages, _) = parse_outages([item])
    assert not outages[0].active


@pytest.mark.parametrize(
    "change",
    [
        {"OutageId": None},
        {"OutageId": " "},
        {"StartDate": None},
        {"StartDate": "jutro"},
        {"StartDate": 1764482400},
        {"EndDate": "2026-13-01T00:00:00Z"},
        {"TypeId": []},
    ],
)
def test_malformed_items_are_skipped(
    address_answer: dict[str, Any], change: dict[str, Any]
) -> None:
    items = address_answer["OutageItems"]
    outages, skipped = parse_outages([{**items[0], **change}, items[4], "junk"])
    assert [o.message for o in outages] == ["Brzozowo: Szkolna 3."]
    assert skipped == 2


def test_lists_of_ids_tolerate_junk(address_answer: dict[str, Any]) -> None:
    item = {
        **address_answer["OutageItems"][0],
        "AddressPointIds": [1, "2", None, True, "x", 3.5],
        "IdsWWW": "37",
    }
    (outages, _) = parse_outages([item])
    assert outages[0].address_point_ids == {1, 2}
    assert outages[0].area_ids == frozenset()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-11-30T06:00:00Z", local(2026, 11, 30, 7, 0)),
        ("2026-07-01T06:00:00Z", local(2026, 7, 1, 8, 0)),
        ("2026-11-30T02:54:20.14Z", local(2026, 11, 30, 3, 54, 20, 140000)),
        ("2026-11-30T06:00:00", local(2026, 11, 30, 7, 0)),
        ("2026-11-30T07:00:00+01:00", local(2026, 11, 30, 7, 0)),
        (None, None),
        ("", None),
    ],
)
def test_parse_time(value: str | None, expected: datetime | None) -> None:
    parsed = parse_time(value)
    assert parsed == expected
    if parsed is not None:
        assert parsed.tzinfo is TIMEZONE


@pytest.mark.parametrize("value", ["30.11.2026 06:00", 5])
def test_parse_time_rejects(value: object) -> None:
    with pytest.raises(InvalidOutageError):
        parse_time(value)
