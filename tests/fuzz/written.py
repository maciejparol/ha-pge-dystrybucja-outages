"""Fuzz the reading of outage texts written the way operators write them.

Texts are put together from localities, streets, house numbers and plots, in
the forms TAURON's and Enea's dispatchers write by hand and in Energa's. Each
house a text lists must then be found at its address, and a street or
locality named without numbers as a whole, whatever else the text names: a
missed outage is worse than a false alarm.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
import re
import sys

import atheris

with atheris.instrument_imports(include=["custom_components.poland_power_outages"]):
    from custom_components.poland_power_outages.handwritten import classify_message
    from custom_components.poland_power_outages.matching import Location, Proximity
    from custom_components.poland_power_outages.operators.energa.messages import (
        parse_message,
        relate_places,
    )

LOCALITIES = (
    "Wyrzyki Dolne",
    "Wyrzyki Górne",
    "Brzozowo",
    "Kępa Wielka",
    "Pino Guowo",
    "Kukki",
    "Mysów",
)
STREETS = (
    "Lipowa",
    "Polna",
    "Krótka",
    "Długa",
    "Szkolna",
    "Leśna",
    "Ogrodowa",
    "3 Maja",
    "11 Listopada",
    "Jana Pawła II",
    "Księdza Jana Kruczka",
)
SUFFIXES = ("", "", "", "A", "B", "c", "d")
MAX_NUMBER = 300
MAX_ITEMS = 4
MAX_PLACES = 4

_LAST_NUMBER = re.compile(r"[,;:]\s*(\d+)$")

ADDRESS = frozenset({Proximity.ADDRESS})
STREET = frozenset({Proximity.ADDRESS, Proximity.STREET})
LOCALITY = frozenset({Proximity.ADDRESS, Proximity.STREET, Proximity.LOCALITY})


@dataclass
class Written:
    """What a text being written must be found to say."""

    expected: dict[Location, frozenset[Proximity]] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    """How each street is written: one dispatcher writes it one way."""

    def expect(self, location: Location, proximities: frozenset[Proximity]) -> None:
        # A place written twice, say a whole street and a house on it, may be
        # found either way.
        known = self.expected.get(location)
        self.expected[location] = proximities if known is None else known | proximities

    def unsure(self, city: str, number: str) -> None:
        """Let a house be uncertain: its number may begin the name after it."""
        for location in list(self.expected):
            if location.city == city and location.house_number == number:
                self.expect(location, frozenset({Proximity.UNCERTAIN}))


def pick[T](provider: atheris.FuzzedDataProvider, values: Sequence[T]) -> T:
    index: int = provider.ConsumeIntInRange(0, len(values) - 1)
    return values[index]


def sample[T](
    provider: atheris.FuzzedDataProvider, values: Sequence[T], most: int
) -> list[T]:
    """Pick up to ``most`` different values, at least one."""
    left = list(values)
    return [
        left.pop(provider.ConsumeIntInRange(0, len(left) - 1))
        for _ in range(provider.ConsumeIntInRange(1, min(most, len(left))))
    ]


def house(provider: atheris.FuzzedDataProvider) -> str:
    return f"{provider.ConsumeIntInRange(1, MAX_NUMBER)}{pick(provider, SUFFIXES)}"


def numbers(
    provider: atheris.FuzzedDataProvider,
    forms: Sequence[Callable[[int, int], str]],
    joiners: Sequence[str],
    *,
    numbered: bool = False,
) -> tuple[str, list[str]]:
    """Write house numbers and ranges; return the text and the houses listed.

    ``numbered`` lets the first be written as ``nr 5``.
    """
    items: list[str] = []
    listed: list[str] = []
    for _ in range(provider.ConsumeIntInRange(1, MAX_ITEMS)):
        if provider.ConsumeBool():
            number = house(provider)
            prefix = "nr " if numbered and not items and provider.ConsumeBool() else ""
            items.append(prefix + number)
            listed.append(number)
        else:
            first = provider.ConsumeIntInRange(1, MAX_NUMBER - 1)
            last = provider.ConsumeIntInRange(first + 1, MAX_NUMBER)
            items.append(pick(provider, forms)(first, last))
            listed += [str(first), str(last)]
    text = items[0]
    for item in items[1:]:
        text += pick(provider, joiners) + item
    return text, listed


def street_name(
    provider: atheris.FuzzedDataProvider, written: Written, street: str
) -> str:
    """Write a street's name, or its surname alone, as dispatchers often do."""
    if street not in written.names:
        words = street.split()
        surname = len(words) > 2 and len(words[-1]) >= 4
        written.names[street] = (
            words[-1] if surname and provider.ConsumeBool() else street
        )
    return written.names[street]


HANDWRITTEN_RANGES: Sequence[Callable[[int, int], str]] = (
    lambda first, last: f"od {first} do {last}",
    lambda first, last: f"od nr {first} do {last}",
    lambda first, last: f"{first}-{last}",
)


def handwritten_streets(
    provider: atheris.FuzzedDataProvider, written: Written, city: str
) -> list[str]:
    """Write streets of a locality, each with its houses or as a whole."""
    items = []
    for street in sample(provider, STREETS, MAX_PLACES):
        name = street_name(provider, written, street)
        if provider.ConsumeIntInRange(0, 4) == 0:
            items.append(name)
            written.expect(
                Location(city, None, street=street, house_number=house(provider)),
                STREET,
            )
            continue
        text, listed = numbers(
            provider, HANDWRITTEN_RANGES, (", ", " i ", " oraz "), numbered=True
        )
        items.append(f"{name} {text}")
        for number in listed:
            written.expect(
                Location(city, None, street=street, house_number=number), ADDRESS
            )
    return items


def handwritten_locality(
    provider: atheris.FuzzedDataProvider, written: Written, city: str
) -> str:
    """Write a locality the way TAURON's or Enea's dispatchers do."""
    match provider.ConsumeIntInRange(0, 4):
        case 0:  # Wyrzyki Dolne: Lipowa Od 2 do 20, Polna 138
            return f"{city}: " + ", ".join(handwritten_streets(provider, written, city))
        case 1:  # Wyrzyki Dolne ul. Krótka 15-19, ul. Długa 27A
            streets = handwritten_streets(provider, written, city)
            return f"{city} " + ", ".join(f"ul. {street}" for street in streets)
        case 2:  # Frydrychowice, ulica Słoneczna, Wiśniowa 11
            return f"{city}, ulica " + ", ".join(
                handwritten_streets(provider, written, city)
            )
        case 3:  # Kępa Wielka od nr 27 do 48, 60A
            text, listed = numbers(
                provider, HANDWRITTEN_RANGES, (", ", " i "), numbered=True
            )
            for number in listed:
                written.expect(Location(city, None, house_number=number), ADDRESS)
            return f"{city} {text}"
        case _:  # Brzozowo dz. nr 573/1
            plot = f"{provider.ConsumeIntInRange(1, 999)}"
            if provider.ConsumeBool():
                plot += f"/{provider.ConsumeIntInRange(1, 99)}"
            written.expect(Location(city, None, plot=plot), ADDRESS)
            word = pick(provider, ("dz.", "dz. nr", "działka", "działka nr"))
            return f"{city} {word} {plot}"


def check_handwritten(provider: atheris.FuzzedDataProvider) -> None:
    written = Written()
    text = previous = ""
    for city in sample(provider, LOCALITIES, MAX_PLACES):
        part = handwritten_locality(provider, written, city)
        if not text:
            text, previous = part, city
            continue
        # A place may follow the one before after a mere space, but not as
        # "Locality:": the street before would run into its name.
        spaced = (" ",) if not part.startswith(f"{city}:") else ()
        joiner = pick(provider, (", ", "; ", ". ", "\n", *spaced))
        # "Lipowa 2, 74 Kukki 12": house 74, or a street "74 Kukki".
        named = part.startswith((f"{city} ul.", f"{city}, ulica"))
        if joiner == " " and not named and (last := _LAST_NUMBER.search(text)):
            written.unsure(previous, last[1])
        text += joiner + part
        previous = city
    if provider.ConsumeIntInRange(0, 4) == 0:
        text = text.upper()
    for location, expected in written.expected.items():
        found = classify_message(text, location)
        assert found in expected, (text, location, found)


ENERGA_RANGES: Sequence[Callable[[int, int], str]] = (
    lambda first, last: f"od {first} do {last}",
)


def energa_numbers(
    provider: atheris.FuzzedDataProvider,
    written: Written,
    city: str,
    street: str | None,
) -> str:
    """Write the houses of a place, perhaps with plots in their precincts."""
    text, listed = numbers(provider, ENERGA_RANGES, (", ",))
    for number in listed:
        written.expect(
            Location(city, None, street=street, house_number=number), ADDRESS
        )
    if provider.ConsumeIntInRange(0, 3) == 0:
        precinct = f"{provider.ConsumeIntInRange(1, 9999):04d}"
        plot = (
            f"{provider.ConsumeIntInRange(1, 999)}/{provider.ConsumeIntInRange(1, 9)}"
        )
        text += f", {precinct}.{plot}"
        written.expect(
            Location(
                city,
                None,
                street=street,
                plot=plot,
                plot_id=f"000000_0.{precinct}.{plot}",
            ),
            ADDRESS,
        )
    return text


def energa_place(
    provider: atheris.FuzzedDataProvider, written: Written, city: str
) -> str:
    """Write a locality the way Energa's records do."""
    match provider.ConsumeIntInRange(0, 3):
        case 0:  # Gałązki Wielkie 4, od 7 do 10
            return f"{city} {energa_numbers(provider, written, city, None)}"
        case 1:  # Gałązki Wielkie: the whole locality
            written.expect(Location(city, None, house_number=house(provider)), LOCALITY)
            return city
        case _:  # Droszew ulica Kościelna 11, 14 / ulice Lipowa, Polna 2, 4
            items = []
            for street in sample(provider, STREETS, MAX_PLACES):
                if provider.ConsumeIntInRange(0, 3) == 0:
                    items.append(street)
                    written.expect(
                        Location(
                            city, None, street=street, house_number=house(provider)
                        ),
                        STREET,
                    )
                else:
                    items.append(
                        f"{street} {energa_numbers(provider, written, city, street)}"
                    )
            keyword = "ulica" if len(items) == 1 else "ulice"
            return f"{city} {keyword} " + ", ".join(items)


def check_energa(provider: atheris.FuzzedDataProvider) -> None:
    written = Written()
    places = [
        energa_place(provider, written, city)
        for city in sample(provider, LOCALITIES, MAX_PLACES)
    ]
    text = ", ".join(places) + pick(provider, ("", "."))
    read = parse_message(text)
    for location, expected in written.expected.items():
        found = relate_places(read, location)
        assert found in expected, (text, location, found)


def test_one_input(data: bytes) -> None:
    provider = atheris.FuzzedDataProvider(data)
    if provider.ConsumeBool():
        check_handwritten(provider)
    else:
        check_energa(provider)


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
