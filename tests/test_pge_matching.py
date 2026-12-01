"""Tests for relating PGE Dystrybucja outages to a location."""

from typing import Any

import pytest

from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.models import Outage
from custom_components.poland_power_outages.operators.pge.districts import DISTRICTS
from custom_components.poland_power_outages.operators.pge.feed import parse_outage
from custom_components.poland_power_outages.operators.pge.matching import (
    classify,
    match_outages,
    normalize_name,
)

STEMIN = "903405"
PINO_GUOWO = "9000625"
PINO_PROMKI = "9000626"
MYSOW = "8631649"
WOEWO = "88968"


def address(
    city: str = "Pino Guowo",
    city_id: str | None = PINO_GUOWO,
    street: str | None = None,
    street_id: str | None = None,
    numbers: str | None = None,
    commune_id: str | None = STEMIN,
) -> dict[str, Any]:
    return {
        "numbers": numbers,
        "teryt": {
            "cityName": city,
            "citySym": city_id,
            "streetName": street,
            "streetSymUl": street_id,
            "communeCode": commune_id,
        },
    }


def outage(*addresses: dict[str, Any], outage_id: int = 1, start: str = "08") -> Outage:
    return parse_outage(
        {
            "id": outage_id,
            "type": 2,
            "regionIdentifier": "21",
            "startAt": f"2026-12-03 {start}:00:00",
            "stopAt": "2026-12-03 20:00:00",
            "addresses": list(addresses),
        }
    )


VILLAGE_HOME = Location("Pino Guowo", PINO_GUOWO, STEMIN, house_number="33")
TOWN_HOME = Location("Mysow", MYSOW, "909601", "Woewo", WOEWO, house_number="20")


@pytest.mark.parametrize(
    ("entry", "location", "expected"),
    [
        (address(numbers="33, 34"), VILLAGE_HOME, Proximity.ADDRESS),
        (address(numbers="1 - 40"), VILLAGE_HOME, Proximity.ADDRESS),
        (address(numbers="34, 35"), VILLAGE_HOME, Proximity.SAME_LOCALITY),
        (address(numbers=None), VILLAGE_HOME, Proximity.LOCALITY),
        (address(numbers="(wieś i kolonia)"), VILLAGE_HOME, Proximity.UNCERTAIN),
        # A street in a village that has none on record.
        (
            address(street="ul. Nowa", street_id="85702", numbers="33"),
            VILLAGE_HOME,
            Proximity.SAME_LOCALITY,
        ),
        (
            address("Pino-Promki", PINO_PROMKI, numbers="33"),
            VILLAGE_HOME,
            Proximity.SAME_COMMUNE,
        ),
        (
            address("Pino-Promki", PINO_PROMKI, commune_id="811035"),
            VILLAGE_HOME,
            None,
        ),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, "1 C, 20, 22"),
            TOWN_HOME,
            Proximity.ADDRESS,
        ),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, None),
            TOWN_HOME,
            Proximity.STREET,
        ),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, "21, 23"),
            TOWN_HOME,
            Proximity.SAME_STREET,
        ),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, "(blok PGE)"),
            TOWN_HOME,
            Proximity.UNCERTAIN,
        ),
        (
            address("Mysow", MYSOW, "ul. Troowo", "90615", "20"),
            TOWN_HOME,
            Proximity.SAME_LOCALITY,
        ),
        (
            address("Mysow", MYSOW, numbers=None),
            TOWN_HOME,
            Proximity.LOCALITY,
        ),
        (
            address("Mysow", MYSOW, numbers="20"),
            TOWN_HOME,
            Proximity.UNCERTAIN,
        ),
        (
            address("Mysow", MYSOW, numbers="21"),
            TOWN_HOME,
            Proximity.SAME_LOCALITY,
        ),
        # The ULIC code names a street name, shared between localities.
        (
            address("Nowa Pymek", "9001227", "ul. Woewo", WOEWO, "20", "909605"),
            TOWN_HOME,
            None,
        ),
    ],
)
def test_classify(
    entry: dict[str, Any], location: Location, expected: Proximity | None
) -> None:
    assert classify(outage(entry), location) is expected


def test_names_are_used_without_identifiers() -> None:
    location = Location("Mysow", None, None, "Woewo", None, "20")
    entry = address("MYSOW", None, "ul.  Woewo", None, "20", None)
    assert classify(outage(entry), location) is Proximity.ADDRESS


def test_name_fallback_respects_commune() -> None:
    location = Location("Nowa Rakno", None, "902501", house_number="5")
    elsewhere = address("Nowa Rakno", None, numbers="5", commune_id="911500")
    here = address("Nowa Rakno", None, numbers="5", commune_id="902501")
    assert classify(outage(elsewhere), location) is None
    assert classify(outage(here), location) is Proximity.ADDRESS


STREET_WATCH = Location("Mysow", MYSOW, None, "Woewo", WOEWO)
VILLAGE_WATCH = Location("Pino Guowo", PINO_GUOWO, STEMIN)


@pytest.mark.parametrize(
    ("entry", "location", "expected"),
    [
        # Some houses of the watched street or village: the place itself.
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, "20"),
            STREET_WATCH,
            Proximity.ADDRESS,
        ),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, "(stacja Kreso)"),
            STREET_WATCH,
            Proximity.ADDRESS,
        ),
        (address(numbers="1, 2, 5, 6, 7a"), VILLAGE_WATCH, Proximity.ADDRESS),
        (address(numbers="(stacja Kreso)"), VILLAGE_WATCH, Proximity.ADDRESS),
        (
            address(street="ul. Kreso", street_id="51370", numbers="3"),
            VILLAGE_WATCH,
            Proximity.ADDRESS,
        ),
        # All of it, or all of a street in it.
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, None),
            STREET_WATCH,
            Proximity.STREET,
        ),
        (address(numbers=None), VILLAGE_WATCH, Proximity.LOCALITY),
        (
            address(street="ul. Kreso", street_id="51370"),
            VILLAGE_WATCH,
            Proximity.STREET,
        ),
        (address("Mysow", MYSOW, numbers=None), STREET_WATCH, Proximity.LOCALITY),
        # Numbers without a street may be on another one.
        (address("Mysow", MYSOW, numbers="20"), STREET_WATCH, Proximity.UNCERTAIN),
        # Another street of the watched street's town.
        (
            address("Mysow", MYSOW, "ul. Kreso", "51370", "20"),
            STREET_WATCH,
            Proximity.SAME_LOCALITY,
        ),
    ],
)
def test_whole_street_or_locality_watched(
    entry: dict[str, Any], location: Location, expected: Proximity
) -> None:
    """Without a house number, any house of the street or locality counts.

    A whole village watched was told nothing of a failure that listed most of
    its houses: they counted as elsewhere in the locality.
    """
    assert classify(outage(entry), location) is expected


def test_most_specific_address_wins() -> None:
    entry = outage(
        address("Pino-Promki", PINO_PROMKI),
        address(numbers="34"),
        address(numbers="33"),
    )
    assert classify(entry, VILLAGE_HOME) is Proximity.ADDRESS


def test_no_addresses() -> None:
    assert classify(outage(), VILLAGE_HOME) is None


def test_match_outages_orders_by_proximity_then_start() -> None:
    nearby_early = outage(address(numbers="34"), outage_id=1, start="06")
    home_late = outage(address(numbers="33"), outage_id=2, start="10")
    home_early = outage(address(numbers=None), outage_id=3, start="07")
    unrelated = outage(address("Gdzieś", "8586366", commune_id="810924"), outage_id=4)
    matched = match_outages(
        [nearby_early, home_late, home_early, unrelated], VILLAGE_HOME
    )
    assert [(m.outage.id, m.proximity) for m in matched] == [
        ("2", Proximity.ADDRESS),
        ("3", Proximity.LOCALITY),
        ("1", Proximity.SAME_LOCALITY),
    ]


def test_affects_location() -> None:
    assert {p for p in Proximity if p.affects_location} == {
        Proximity.ADDRESS,
        Proximity.STREET,
        Proximity.LOCALITY,
        Proximity.UNCERTAIN,
    }
    assert [p.rank for p in Proximity] == list(range(len(Proximity)))


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("ul. Woewo", "woewo"),
        ("Al.  Skuski Churosz II", "skuski churosz ii"),
        ("pl. Wiek", "wiek"),
        ("Ulicowa", "ulicowa"),
    ],
)
def test_normalize_name(name: str, expected: str) -> None:
    assert normalize_name(name) == expected


def test_real_feed_address(full_feed_outages: list[Outage]) -> None:
    """A street address listed in the real feed is recognized as affected."""
    target = next(
        (o, a)
        for o in full_feed_outages
        for a in o.addresses
        if a.street_id and "20" in a.house_numbers.numbers
    )
    found, listed = target
    location = Location(
        listed.city, listed.city_id, listed.commune_id, "x", listed.street_id, "20"
    )
    matched = match_outages(full_feed_outages, location)
    assert any(
        m.outage.id == found.id and m.proximity is Proximity.ADDRESS for m in matched
    )


def test_a_city_the_feed_lists_by_districts() -> None:
    """The geocoder gives the whole city, the feed one of its districts."""
    district, other = DISTRICTS[2], DISTRICTS[4]
    city_commune = "106101"
    listed = address(
        district.name,
        district.city_id,
        "ul. Kreso",
        "51370",
        "10, 12",
        district.commune_id,
    )
    house = Location(
        district.city, district.parent_id, city_commune, "Kreso", "51370", "12"
    )
    neighbour = Location(
        district.city, district.parent_id, city_commune, "Kreso", "51370", "14"
    )
    whole_city = Location(district.city, district.parent_id, city_commune)
    watched_district = Location(district.name, district.city_id, district.commune_id)
    assert classify(outage(listed), house) is Proximity.ADDRESS
    assert classify(outage(listed), neighbour) is Proximity.SAME_STREET
    assert classify(outage(listed), whole_city) is Proximity.ADDRESS
    assert classify(outage(listed), watched_district) is Proximity.ADDRESS

    elsewhere = address(
        other.name, other.city_id, "ul. Kreso", "51370", "12", other.commune_id
    )
    assert classify(outage(elsewhere), house) is Proximity.ADDRESS
    assert classify(outage(elsewhere), watched_district) is None


ON_PLOT = Location(
    "Mysow", MYSOW, "909601", "Woewo", WOEWO, house_number="20", plot="24/35"
)


@pytest.mark.parametrize(
    ("entry", "location", "expected"),
    [
        # Plots are named within their precinct, not on a street.
        (address("Mysow", MYSOW, numbers="dz. 24/35"), ON_PLOT, Proximity.ADDRESS),
        (address("Mysow", MYSOW, numbers="dz. 24/35"), TOWN_HOME, Proximity.UNCERTAIN),
        (address("Mysow", MYSOW, numbers="dz. 24/36"), ON_PLOT, Proximity.UNCERTAIN),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, numbers="dz. 24/35"),
            ON_PLOT,
            Proximity.ADDRESS,
        ),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, numbers="2, dz. 24/36"),
            ON_PLOT,
            Proximity.SAME_STREET,
        ),
        # The same number in another street's text is another precinct's.
        (
            address("Mysow", MYSOW, "ul. Nowa", "85702", numbers="dz. 24/35"),
            ON_PLOT,
            Proximity.SAME_LOCALITY,
        ),
    ],
)
def test_plot_under_the_house(
    entry: dict[str, Any], location: Location, expected: Proximity
) -> None:
    assert classify(outage(entry), location) is expected


PLOT_WATCH = Location("Mysow", MYSOW, "909601", plot="24/35")


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (address("Mysow", MYSOW, numbers="dz. 24/35"), Proximity.ADDRESS),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, numbers="1, dz. 24/35"),
            Proximity.ADDRESS,
        ),
        (address("Mysow", MYSOW, numbers=None), Proximity.LOCALITY),
        (address("Mysow", MYSOW, numbers="(wieś i kolonia)"), Proximity.UNCERTAIN),
        (address("Mysow", MYSOW, numbers="5, 7"), Proximity.SAME_LOCALITY),
        # The plot's street is not known: a whole street may be its own.
        (address("Mysow", MYSOW, "ul. Woewo", WOEWO), Proximity.UNCERTAIN),
        (
            address("Mysow", MYSOW, "ul. Woewo", WOEWO, numbers="1, 3"),
            Proximity.SAME_LOCALITY,
        ),
    ],
)
def test_watched_plot(entry: dict[str, Any], expected: Proximity) -> None:
    assert classify(outage(entry), PLOT_WATCH) is expected
