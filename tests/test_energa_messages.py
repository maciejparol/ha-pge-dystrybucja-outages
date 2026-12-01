"""Tests for reading where an Energa Operator outage is from its text."""

import pytest

from custom_components.poland_power_outages.matching import (
    Location,
    Proximity,
    same_name,
)
from custom_components.poland_power_outages.operators.energa.messages import (
    parse_message,
    relate_places,
)

ADDRESS = Proximity.ADDRESS


def places(message: str) -> list[tuple[str, str | None, list[str], bool]]:
    return [
        (
            place.locality,
            place.street,
            sorted(place.numbers.numbers),
            place.among_streets,
        )
        for place in parse_message(message)
    ]


def test_localities_and_streets() -> None:
    assert places(
        "Kukki ulica Chusany 11, 14, Pino Guowo 4, od 7 do 10, 10a, "
        "Stemin ulice Lipowa 1, 3 Maja 2, 4, Polna."
    ) == [
        ("Kukki", "Chusany", ["11", "14"], False),
        ("Pino Guowo", None, ["10a", "4"], False),
        ("Stemin", "Lipowa", ["1"], False),
        ("Stemin", "3 Maja", ["2", "4"], True),
        ("Stemin", "Polna", [], True),
    ]
    (village,) = parse_message("Pino Guowo 4, od 7 do 10")
    assert [(r.first, r.last) for r in village.numbers.ranges] == [(7, 10)]


def test_a_number_with_a_letter_apart() -> None:
    assert places("Pino Guowo 26 A, 27.") == [
        ("Pino Guowo", None, ["26a", "27"], False)
    ]


def test_whole_places() -> None:
    (locality, street) = parse_message("Pino Promki, Kukki ulica Chusany.")
    assert locality.numbers.match(None).value == "all"
    assert street.street == "Chusany"
    assert street.numbers.match(None).value == "all"


@pytest.mark.parametrize(
    ("message", "plots"),
    [
        ("Pino Guowo 4, 0008.78/1.", {("0008", "78/1")}),
        (
            "Pino Guowo 0013.277/17 53, 0013.279/35.",
            {("0013", "277/17"), ("0013", "279/35")},
        ),
        ("Pino Guowo 0003.AR_9.592/17.", {("0003", "592/17")}),
    ],
)
def test_plots_with_their_precinct(message: str, plots: set[tuple[str, str]]) -> None:
    (place,) = parse_message(message)
    assert place.plots == plots
    assert {number for _, number in plots} <= place.numbers.plots


@pytest.mark.parametrize(
    "message",
    [
        "Kukki ulice Chusany 1, Pino Guowo-319/8.",
        "Kukki ulice Chusany 1, .-319/8.",
        "Kukki ulice Chusany 1, *-319/8.",
        "Kukki ulica Chusany 1, dz319/8.",
    ],
)
def test_plots_written_otherwise(message: str) -> None:
    *_, last = parse_message(message)
    assert "319/8" in last.numbers.plots or "319/8" in last.numbers.numbers


def test_house_without_number() -> None:
    (place,) = parse_message("Pino Guowo b.d.")
    assert place.locality == "Pino Guowo"
    assert place.numbers.match("5").value == "unknown"


VILLAGE = Location("Pino Guowo", None, house_number="33")
ON_STREET = Location("Kukki", None, street="Józefa Chusany", house_number="100")
WHOLE_STREET = Location("Kukki", None, street="Chusany")


@pytest.mark.parametrize(
    ("message", "location", "expected"),
    [
        ("Pino Guowo 31, 33.", VILLAGE, ADDRESS),
        ("Pino Guowo 31, 32.", VILLAGE, Proximity.SAME_LOCALITY),
        ("Pino Guowo.", VILLAGE, Proximity.LOCALITY),
        ("Pino Promki 33.", VILLAGE, None),
        # The register's street may carry a first name Energa leaves out.
        ("Kukki ulica Chusany 100, 102.", ON_STREET, ADDRESS),
        ("Kukki ulica ul. Chusany 101.", ON_STREET, Proximity.SAME_STREET),
        ("Kukki ulica Polna 100.", ON_STREET, Proximity.SAME_LOCALITY),
        ("Kukki ulica Chusany.", WHOLE_STREET, Proximity.STREET),
        # A name among streets may be the next locality, one without streets.
        ("Kukki ulice Chusany 1, Lipowa 2, Pino Guowo 33.", VILLAGE, ADDRESS),
        ("Kukki ulice Chusany 1, Pino Guowo.", VILLAGE, Proximity.LOCALITY),
    ],
)
def test_relate(message: str, location: Location, expected: Proximity | None) -> None:
    assert relate_places(parse_message(message), location) is expected


ON_PLOT = Location(
    "Pino Guowo",
    None,
    house_number="7",
    plot="78/1",
    plot_id="903405_2.0008.78/1",
)


@pytest.mark.parametrize(
    ("message", "location", "expected"),
    [
        ("Pino Guowo 4, 0008.78/1.", ON_PLOT, ADDRESS),
        # The same number in another precinct is another plot.
        ("Pino Guowo 4, 0009.78/1.", ON_PLOT, Proximity.SAME_LOCALITY),
        ("Pino Guowo dz. 78/1.", ON_PLOT, ADDRESS),
        (
            "Pino Guowo 0008.78/1.",
            Location("Pino Guowo", None, plot="78/1", plot_id="903405_2.0008.78/1"),
            ADDRESS,
        ),
    ],
)
def test_plots(message: str, location: Location, expected: Proximity) -> None:
    assert relate_places(parse_message(message), location) is expected


def test_same_name() -> None:
    assert same_name("Nowe  Kukki", "nowe kukki")
    assert same_name("obręb Kukki", "Kukki")
    assert not same_name("Kukki", "Kukki Małe")
    assert not same_name(None, "Kukki")


def test_numbers_before_any_place_are_left_out() -> None:
    assert places(", 5, , Pino Guowo 4.") == [("Pino Guowo", None, ["4"], False)]
