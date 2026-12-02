"""Fuzz the parser of PGE's house number lists.

Whatever the text, parsing must not fail, and no number it recognizes may be
lost: every listed number, and every end of a listed range, must match.
"""

import sys

import atheris

from . import feed_snapshot, recorded, seed_corpus

with atheris.instrument_imports(include=["custom_components.poland_power_outages"]):
    from custom_components.poland_power_outages.house_numbers import (
        HouseNumbers,
        NumberMatch,
        normalize_house_number,
    )


def check(text: str) -> None:
    numbers = HouseNumbers.parse(text)
    assert HouseNumbers.parse(text) == numbers

    for number in numbers.numbers:
        assert numbers.match(number) is NumberMatch.LISTED, (text, number)
    for listed in numbers.ranges:
        assert listed.first <= listed.last, (text, listed)
        for end in (listed.first, listed.last):
            if listed.parity.admits(end):
                assert numbers.match(str(end)) is NumberMatch.LISTED, (text, end)

    assert isinstance(numbers.match(None), NumberMatch)
    for probe in text.split(",")[:8]:
        assert isinstance(numbers.match(probe), NumberMatch)
        normalized = normalize_house_number(probe)
        assert normalize_house_number(normalized) == normalized, (probe, normalized)


def test_one_input(data: bytes) -> None:
    check(data.decode("utf-8", "replace"))


def main() -> None:
    lists = {
        address["numbers"]
        for entry in [*feed_snapshot(), *recorded("pge")]
        for address in entry.get("addresses") or ()
        if address.get("numbers")
    }
    atheris.Setup([*sys.argv, seed_corpus(sorted(lists))], test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
