"""Fuzz the reading of outage texts: hand-written ones, and Energa's.

Any text is searched for places taken from it: localities, streets, house
numbers and plots. Searching must not fail. Whatever Energa's reader finds
in a text, a house or a plot, must be found again when it is watched.
"""

import re
import sys

import atheris

from . import FIXTURES, load_fixture, recorded, seed_corpus

with atheris.instrument_imports(include=["custom_components.poland_power_outages"]):
    from custom_components.poland_power_outages.handwritten import classify_message
    from custom_components.poland_power_outages.matching import (
        Location,
        Proximity,
        same_name,
        same_street,
    )
    from custom_components.poland_power_outages.operators.energa.messages import (
        EnergaPlace,
        parse_message,
        relate_places,
    )

_NAME = re.compile(r"[^\W\d_]{2,}(?:[ -][^\W\d_]{2,})?")
_NUMBER = re.compile(r"\d+[^\W\d_]?")
_DESCRIPTION = re.compile(r'<p class="description">(.*?)</p>', re.DOTALL)
NAMES = 3
NUMBERS = 2
CHECKED = 4


def watched(text: str) -> list[Location]:
    """Return places to watch made of the names and numbers in a text."""
    names = [match.group() for match in _NAME.finditer(text)][:NAMES]
    numbers = [match.group() for match in _NUMBER.finditer(text)][:NUMBERS]
    locations: list[Location] = []
    for index, city in enumerate(names):
        for street in (None, *names[index + 1 : index + 2]):
            locations.extend(
                Location(city=city, city_id=None, street=street, house_number=number)
                for number in (None, *numbers)
            )
        locations.extend(
            Location(city=city, city_id=None, plot=number) for number in numbers
        )
    return locations


def check_handwritten(text: str) -> None:
    for location in watched(text):
        streets = (location.street.split()[-1],) if location.street else ()
        found = classify_message(text, location, streets)
        assert found is None or isinstance(found, Proximity)


def places_watched(place: EnergaPlace) -> list[Location]:
    """Return every house and plot a place names, as places to watch."""
    houses = [
        Location(
            city=place.locality,
            city_id=None,
            street=place.street,
            house_number=number,
        )
        for number in sorted(place.numbers.numbers)[:CHECKED]
    ]
    plots = [
        Location(
            city=place.locality,
            city_id=None,
            street=place.street,
            plot=number,
            plot_id=f"000000_0.{precinct}.{number}",
        )
        for precinct, number in sorted(place.plots)[:CHECKED]
    ]
    return houses + plots


def check_energa(text: str) -> None:
    places = parse_message(text)
    for place in places:
        if not same_name(place.locality, place.locality) or (
            place.street is not None and not same_street(place.street, place.street)
        ):
            continue  # Nothing but a prefix such as "ul.": no name to watch.
        for location in places_watched(place):
            found = relate_places(places, location)
            assert found is Proximity.ADDRESS, (text, place, location, found)


def test_one_input(data: bytes) -> None:
    text = data.decode("utf-8", "replace")
    check_handwritten(text)
    check_energa(text)


def seeds() -> list[str]:
    """Return the texts of the fixtures, and of the corpus if there is one."""
    tauron = [
        item["Message"]
        for name in ("address_outages", "commune_outages")
        for item in load_fixture(f"tauron/{name}.json")["OutageItems"]
    ]
    enea = [
        match.group(1)
        for name in ("planned", "failures")
        for match in _DESCRIPTION.finditer(
            (FIXTURES / "enea" / f"{name}.html").read_text(encoding="utf-8")
        )
    ]
    enea += [
        match.group(1)
        for unit in recorded("enea")
        for match in _DESCRIPTION.finditer(unit["block"])
    ]
    energa = [
        shutdown["message"]
        for shutdown in [
            *load_fixture("energa/list.json")["document"]["payload"]["shutdowns"],
            *recorded("energa"),
        ]
    ]
    tauron += [unit["item"].get("Message") or "" for unit in recorded("tauron")]
    return sorted({text for text in (*tauron, *enea, *energa) if text})


def main() -> None:
    atheris.Setup([*sys.argv, seed_corpus(seeds())], test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
