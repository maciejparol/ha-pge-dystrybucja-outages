"""Tests for finding a watched place in the text of TAURON's outages."""

from dataclasses import replace
from datetime import datetime

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.handwritten import classify_message
from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.operators.tauron.models import (
    TauronOutageList,
)
from custom_components.poland_power_outages.operators.tauron.operator import (
    classify_outage,
)

from .conftest import load_fixture

ADDRESS = Proximity.ADDRESS
STREET = Proximity.STREET
LOCALITY = Proximity.LOCALITY
UNCERTAIN = Proximity.UNCERTAIN
SAME_STREET = Proximity.SAME_STREET
SAME_LOCALITY = Proximity.SAME_LOCALITY


def place(city: str, street: str | None = None, house: str | None = None) -> Location:
    return Location(city=city, city_id=None, street=street, house_number=house)


COLON = "Wyrzyki Dolne: Lipowa Od 2 do 20 oraz od 1 do 11, Polna 138."
TWO_LOCALITIES = "Wyrzyki Górne: Polna, Krótka, Brzozowo: Szkolna."
STREET_KEYWORD = "Brzozowo ul. Krótka 15-19 i 14-18a, ul. Długa 27A, dz. nr 573/1."
VILLAGE = "Kępa Wielka od nr 27 do 48, 60A, od nr 62 do 72."
BOTH_SIDES = (
    "Dwory Małe ulica Polna Nr parzyste od 2 do 22A oraz Nr nieparzyste od 3 do 19"
)


@pytest.mark.parametrize(
    ("message", "location", "expected"),
    [
        (COLON, place("Wyrzyki Dolne", "Lipowa", "4"), ADDRESS),
        (COLON, place("Wyrzyki Dolne", "Lipowa", "3"), ADDRESS),
        (COLON, place("Wyrzyki Dolne", "Lipowa", "22"), SAME_STREET),
        (COLON, place("Wyrzyki Dolne", "Polna", "138"), ADDRESS),
        (COLON, place("Wyrzyki Dolne", "Krótka", "1"), SAME_LOCALITY),
        (COLON, place("Wyrzyki Górne", "Lipowa", "4"), None),
        (COLON, place("Wyrzyki Dolne", "Lipowa"), ADDRESS),
        (TWO_LOCALITIES, place("Brzozowo", "Szkolna", "1"), STREET),
        (TWO_LOCALITIES, place("Brzozowo", "Polna", "3"), SAME_LOCALITY),
        (TWO_LOCALITIES, place("Wyrzyki Górne", "Szkolna", "1"), SAME_LOCALITY),
        (TWO_LOCALITIES, place("Wyrzyki Górne", "Polna"), STREET),
        (STREET_KEYWORD, place("Brzozowo", "Krótka", "16"), ADDRESS),
        (STREET_KEYWORD, place("Brzozowo", "Krótka", "21"), SAME_STREET),
        (STREET_KEYWORD, place("Brzozowo", "Długa", "27a"), ADDRESS),
        (STREET_KEYWORD, place("Brzozowo", "Długa", "3"), SAME_STREET),
        (
            "Brzozowo ul. Długa dz. nr 573/1.",
            place("Brzozowo", "Długa", "3"),
            UNCERTAIN,
        ),
        ("Brzozowo ulica Szkolna, Leśna", place("Brzozowo", "Leśna", "5"), STREET),
        (
            "Brzozowo ulica Szkolna, Leśna",
            place("Brzozowo", "Polna", "5"),
            SAME_LOCALITY,
        ),
        (VILLAGE, place("Kępa Wielka", None, "30"), ADDRESS),
        (VILLAGE, place("Kępa Wielka", None, "60a"), ADDRESS),
        (VILLAGE, place("Kępa Wielka", None, "50"), SAME_LOCALITY),
        (VILLAGE, place("Kępa Wielka"), ADDRESS),
        (VILLAGE, place("Kępa Wielka", "Lipowa", "3"), UNCERTAIN),
        ("Rudno", place("Rudno", None, "5"), LOCALITY),
        ("Rudno", place("Rudno", "Polna", "5"), LOCALITY),
        ("Rudno", place("Rudno"), LOCALITY),
        ("Kępa PODLESIE", place("Kępa", None, "12"), UNCERTAIN),
        ("Kępa PODLESIE", place("Kępa"), ADDRESS),
        ("Kępa osiedle Słoneczne", place("Kępa", "Polna", "1"), UNCERTAIN),
        (
            "Rudno - chwilowe przerwy w dostawie energii elektrycznej.",
            place("Rudno", None, "5"),
            UNCERTAIN,
        ),
        ("Zalesie stacja 2861 obwód numer 1.", place("Zalesie", None, "4"), UNCERTAIN),
        ("Zalesie stacja 2861 obwód numer 1.", place("Zalesie", None, "1"), UNCERTAIN),
        (
            "Kępa, odbiorca zasilony ze złącza kablowego nr 23543 w pobliżu Polnej 5",
            place("Kępa", "Lipowa", "3"),
            SAME_LOCALITY,
        ),
        (
            "Kępa, ulice: Polna 1, 3, Leśna od 1 do 8, i okolice",
            place("Kępa", "Lipowa", "3"),
            UNCERTAIN,
        ),
        ("Kępa Wielka 3 kierunek Rudno", place("Rudno", None, "5"), None),
        ("Brzozowo: Szkolna 3", place("Wyrzyki Dolne", "Szkolna", "3"), None),
        (
            "w Nowym Rudnie, ul. Polna nr: 10 oraz od nr 27 do nr 57",
            place("Nowe Rudno", "Polna", "31"),
            ADDRESS,
        ),
        ("w Kępie Zdroju, ul. Polna", place("Kępa-Zdrój", "Polna", "3"), STREET),
        ("Rudno ul. Brzeska 5", place("Brzesko", "Polna", "5"), None),
    ],
)
def test_classify(message: str, location: Location, expected: Proximity | None) -> None:
    assert classify_message(message, location) is expected


@pytest.mark.parametrize(
    ("message", "location", "expected"),
    [
        (
            "MIEJSCOWOŚCI KĘPA ULICE LEŚNA, POLNA",
            place("Kępa", "Leśna", "4"),
            STREET,
        ),
        (
            "MIEJSCOWOŚCI KĘPA ULICE LEŚNA, POLNA",
            place("Kępa", "Lipowa", "1"),
            SAME_LOCALITY,
        ),
        ("Kępa-Zdrój: Zródlana 4", place("Kępa Zdrój", "Źródlana", "4"), ADDRESS),
        (
            "Wyrzyki Dolne: Lipowa 21 C, 21, 21 B, 21 A\n, Polna 7 N, 7 M\n.",
            place("Wyrzyki Dolne", "Polna", "7m"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne: Lipowa 21 C, 21, 21 B, 21 A\n, Polna 7 N, 7 M\n.",
            place("Wyrzyki Dolne", "Lipowa", "21 a"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne: Lipowa Od 32 do końca.",
            place("Wyrzyki Dolne", "Lipowa", "170"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 11 Listopada 4",
            place("Wyrzyki Dolne", "11 Listopada", "4"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 11 Listopada 4",
            place("Wyrzyki Dolne", "Lipowa", "11"),
            SAME_STREET,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa, ul. 11 Listopada 4",
            place("Wyrzyki Dolne", "Lipowa", "11"),
            STREET,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74\nBrzozowo ul. Polna 5",
            place("Wyrzyki Dolne", "Lipowa", "74"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74 Brzozowo ul. Polna 5",
            place("Wyrzyki Dolne", "Lipowa", "74"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne: Lipowa 2, 1 Pułku Strzelców 5",
            place("Wyrzyki Dolne", "Lipowa", "1"),
            SAME_STREET,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 3-go Maja 5, 550-lecia 4",
            place("Wyrzyki Dolne", "Lipowa", "3"),
            SAME_STREET,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 3-go Maja 5, 550-lecia 4",
            place("Wyrzyki Dolne", "3-go Maja", "5"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne: Krótka, Lipowa, 40 Lecia Wyrzyk, Polna",
            place("Wyrzyki Dolne", "Lipowa", "5"),
            STREET,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa, ul. 7 Dywizjonu 5",
            place("Wyrzyki Dolne", "Lipowa", "7"),
            STREET,
        ),
        # A house, or a street named "7 Dywizjonu": either may be meant.
        (
            "Wyrzyki Dolne: Lipowa, 7 Dywizjonu 5",
            place("Wyrzyki Dolne", "Lipowa", "3"),
            UNCERTAIN,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74 Kukki 12",
            place("Wyrzyki Dolne", "Lipowa", "74"),
            UNCERTAIN,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74 Kukki 12",
            place("Wyrzyki Dolne", "Lipowa", "2"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74 Kukki 12",
            place("Wyrzyki Dolne", "Lipowa", "5"),
            SAME_STREET,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74 Kukki: Polna 12",
            place("Wyrzyki Dolne", "Lipowa", "74"),
            ADDRESS,
        ),
        (
            "Wyrzyki Dolne ul. Lipowa 2, 74 Kukki, ulica Polna 12",
            place("Wyrzyki Dolne", "Lipowa", "74"),
            ADDRESS,
        ),
        (
            "Kukki 3 Maja 5",
            place("Kukki", "Lipowa", "3"),
            SAME_LOCALITY,
        ),
        (
            BOTH_SIDES,
            place("Dwory Małe", "Polna", "21"),
            SAME_STREET,
        ),
        (
            BOTH_SIDES,
            place("Dwory Małe", "Polna", "17"),
            ADDRESS,
        ),
        (
            "Zalesie: Polna 3, Wyrzyki Dolne: Polna 5",
            place("Wyrzyki Dolne", "Polna", "3"),
            SAME_STREET,
        ),
        (
            "Kukki: Lipowa 1, Kępa dz. 610/85, Wyrzyki Dolne, ulica Lipowa",
            place("Kukki", "Lipowa", "7"),
            SAME_STREET,
        ),
        (
            "Kukki: Lipowa 1, Kępa dz. 610/85, Wyrzyki Dolne, ulica Lipowa",
            place("Wyrzyki Dolne", "Lipowa", "7"),
            STREET,
        ),
        (
            "Kukki: Lipowa Brzozowo ul. Polna 5",
            place("Kukki", "Lipowa", "7"),
            STREET,
        ),
        (
            "Kukki: Lipowa 5c Brzozowo ul. Polna",
            place("Kukki", "Polna", "3"),
            SAME_LOCALITY,
        ),
        ("Kępa os. Leśne ul. Lipowa 5", place("Kępa", "Lipowa", "5"), ADDRESS),
        (
            "Wyrzyki Dolne: Krótka, ul. Lipowa 5",
            place("Wyrzyki Dolne", "Lipowa", "5"),
            ADDRESS,
        ),
        (
            "Kępa, ul. Słoneczna nr 50 oraz odbiorcy ze złącz nr: 24388, 25099",
            place("Kępa", "Słoneczna", "50"),
            ADDRESS,
        ),
    ],
)
def test_classify_phrasings(
    message: str, location: Location, expected: Proximity | None
) -> None:
    assert classify_message(message, location) is expected


@pytest.mark.parametrize(
    ("message", "street", "street_names"),
    [
        ("Wyrzyki Dolne: Stefana Kruczka 6, 6 A, 6 B, 6 C.", "Stefana Kruczka", ()),
        ("Wyrzyki Dolne: Kruczka 6, 6 A, 6 B, 6 C.", "Stefana Kruczka", ()),
        ("Wyrzyki Dolne: Kruczka 6 B", "Jana Kruczka", ("Kruczka",)),
        ("Wyrzyki Dolne ul. S. Kruczka 6 B", "ul. Stefana Kruczka", ()),
    ],
)
def test_street_names(message: str, street: str, street_names: tuple[str, ...]) -> None:
    location = place("Wyrzyki Dolne", street, "6 B")
    assert classify_message(message, location, street_names) is ADDRESS


def test_full_name_before_surname() -> None:
    """A full name found is not second-guessed by another street's surname."""
    message = "Wyrzyki Dolne: Stefana Kruczka 6, Jana Kruczka 8"
    location = place("Wyrzyki Dolne", "Jana Kruczka", "6")
    assert classify_message(message, location) is SAME_STREET


def test_unnamed_locality() -> None:
    assert classify_message("Lipowa 4", place(" ", "Lipowa", "4")) is None


def test_classify_outage() -> None:
    answer = TauronOutageList.from_api(
        load_fixture("tauron/address_outages.json"), datetime.now(TIMEZONE)
    )
    by_message = {outage.message: outage for outage in answer.outages}
    location = place("Wyrzyki Dolne", "Kruczka", "2")

    at_address = next(
        o for o in answer.outages if o.message.startswith("Wyrzyki Dolne: K")
    )
    hidden = replace(at_address, message="Wyrzyki Dolne")
    assert classify_outage(hidden, location, address_point_id=7001234) is ADDRESS
    assert classify_outage(at_address, location) is ADDRESS
    assert classify_outage(by_message["Brzozowo: Szkolna 3."], location) is None
    lipowa = by_message["Wyrzyki Dolne: Lipowa 1-15, Polna."]
    assert classify_outage(lipowa, location, address_point_id=7001234) is SAME_LOCALITY


KRUCZKA_ON_PLOT = Location(
    city="Wyrzyki Dolne",
    city_id=None,
    street="Jana Kruczka",
    house_number="2",
    plot="24/35",
)


@pytest.mark.parametrize(
    ("message", "location", "expected"),
    [
        ("Wyrzyki Dolne dz. 24/35", KRUCZKA_ON_PLOT, ADDRESS),
        ("Wyrzyki Dolne dz. nr 24/35, 24/36", KRUCZKA_ON_PLOT, ADDRESS),
        (
            "Wyrzyki Dolne dz. 24/35",
            place("Wyrzyki Dolne", "Jana Kruczka", "2"),
            UNCERTAIN,
        ),
        ("Wyrzyki Dolne dz. 24/36", KRUCZKA_ON_PLOT, UNCERTAIN),
        ("Wyrzyki Dolne ul. Jana Kruczka dz. 24/35", KRUCZKA_ON_PLOT, ADDRESS),
        (
            "Wyrzyki Dolne dz. 83",
            Location(city="Wyrzyki Dolne", city_id=None, house_number="7", plot="83"),
            ADDRESS,
        ),
    ],
)
def test_plot_under_the_house(
    message: str, location: Location, expected: Proximity
) -> None:
    assert classify_message(message, location) is expected


PLOT_WATCH = Location(city="Wyrzyki Dolne", city_id=None, plot="24/35")


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Wyrzyki Dolne dz. 24/35", ADDRESS),
        ("Wyrzyki Dolne ul. Polna 4, dz. 24/35", ADDRESS),
        ("Wyrzyki Dolne", Proximity.LOCALITY),
        ("Wyrzyki Dolne ul. Polna 5, 7", Proximity.SAME_LOCALITY),
        ("Wyrzyki Dolne dz. 24/36", Proximity.SAME_LOCALITY),
        # The plot's street is not known: a whole street may be its own.
        ("Wyrzyki Dolne ul. Polna", UNCERTAIN),
        ("Wyrzyki Dolne okolice dz. 24/36", UNCERTAIN),
    ],
)
def test_watched_plot(message: str, expected: Proximity) -> None:
    assert classify_message(message, PLOT_WATCH) is expected
