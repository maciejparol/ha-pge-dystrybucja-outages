"""Tests for interpreting published house number lists."""

import re
from typing import Any

import pytest

from custom_components.pge_dystrybucja_outages.house_numbers import (
    HouseNumberRange,
    HouseNumbers,
    NumberMatch,
    Parity,
    normalize_house_number,
)

ANY, EVEN, ODD = Parity.ANY, Parity.EVEN, Parity.ODD
WHOLE_SIDE = 1_000_000
DIGITS = re.compile(r"\d+")


@pytest.mark.parametrize(
    ("raw", "numbers", "ranges", "remainder"),
    [
        ("33, 33b, 34, 36", {"33", "33b", "34", "36"}, [], ""),
        ("1 C, 1 E, 20, 22", {"1c", "1e", "20", "22"}, [], ""),
        ("1 3 19-24", {"1", "3"}, [(19, 24, ANY)], ""),
        ("1 - 6", set(), [(1, 6, ANY)], ""),
        ("12a-14", set(), [(12, 14, ANY)], ""),
        ("8 \u2013 4", set(), [(4, 8, ANY)], ""),
        (
            "(posesje od nr 1 do 27 oraz posesja nr 40)",
            {"40"},
            [(1, 27, ANY)],
            "",
        ),
        ("(posesje od nr 1 do 17A)", set(), [(1, 17, ANY)], ""),
        ("(nr parzyste od 2 do 18", set(), [(2, 18, EVEN)], ""),
        ("nieparzyste od 1 do 15", set(), [(1, 15, ODD)], ""),
        ("nr nieparzyste", set(), [(0, WHOLE_SIDE, ODD)], ""),
        (
            "110-140 parzyste 149-199 nieparzyste",
            set(),
            [(110, 140, EVEN), (149, 199, ODD)],
            "",
        ),
        ("202 - 206A(parzyste);", set(), [(202, 206, EVEN)], ""),
        (
            "(nr parzyste od 2 do 18, nr nieparzyste od 3 do 19, działki nr: 92/7)",
            {"92/7"},
            [(2, 18, EVEN), (3, 19, ODD)],
            "działki",
        ),
        ("(posesje nr 1 i 1A)", {"1", "1a"}, [], ""),
        ("(bloki nr: 188", {"188"}, [], ""),
        ("2/4, 10 B", {"2/4", "10b"}, [], ""),
        ("K/520, K/526 B", {"520", "526b"}, [], "k k"),
        ("16/A, 25 /A, 45 /4", {"16a", "25a", "45/4"}, [], ""),
        ("11AA, 11A", {"11aa", "11a"}, [], ""),
        ("DZ.451/", {"451"}, [], "dz"),
        ("uliczka z numerami 2 + ZK 1/2/2/1", {"2", "1/2"}, [], "uliczka z zk 2/1"),
        ("cała", set(), [], ""),
        ("wszystkie numery", set(), [], ""),
        ("(posesja nr 1 - firma KIKIN)", {"1"}, [], "firma kikin"),
        ("1 PGR", {"1"}, [], "pgr"),
        ("(wieś i kolonia)", set(), [], "wieś kolonia"),
        ("(dawna Promki Nowa)", set(), [], "dawna promki nowa"),
        ("", set(), [], ""),
        ("-", set(), [], ""),
    ],
)
def test_parse(
    raw: str,
    numbers: set[str],
    ranges: list[tuple[int, int, Parity]],
    remainder: str,
) -> None:
    parsed = HouseNumbers.parse(raw)
    assert parsed.numbers == numbers
    assert parsed.ranges == tuple(HouseNumberRange(*r) for r in ranges)
    assert parsed.remainder == remainder
    assert parsed.raw == raw


def test_parse_none_is_unrestricted() -> None:
    parsed = HouseNumbers.parse(None)
    assert parsed.is_unrestricted
    assert parsed.match("5") is NumberMatch.ALL


@pytest.mark.parametrize(
    ("raw", "house_number", "expected"),
    [
        ("33, 33b, 34", "33", NumberMatch.LISTED),
        ("33, 33b, 34", "33 B", NumberMatch.LISTED),
        ("33, 33b, 34", "33c", NumberMatch.NOT_LISTED),
        ("33, 33b, 34", "35", NumberMatch.NOT_LISTED),
        ("(nr parzyste od 2 do 18", "4", NumberMatch.LISTED),
        ("(nr parzyste od 2 do 18", "4a", NumberMatch.LISTED),
        ("(nr parzyste od 2 do 18", "5", NumberMatch.NOT_LISTED),
        ("(nr parzyste od 2 do 18", "20", NumberMatch.NOT_LISTED),
        ("2-34 parzyste 1-15 nieparzyste", "16", NumberMatch.LISTED),
        ("2-34 parzyste 1-15 nieparzyste", "17", NumberMatch.NOT_LISTED),
        ("2-34 parzyste 1-15 nieparzyste", "15", NumberMatch.LISTED),
        ("nr nieparzyste", "101", NumberMatch.LISTED),
        ("nr nieparzyste", "100", NumberMatch.NOT_LISTED),
        ("2/4", "2/4", NumberMatch.LISTED),
        ("2/4", "2", NumberMatch.NOT_LISTED),
        ("33, 34", None, NumberMatch.NOT_LISTED),
        ("", "7", NumberMatch.ALL),
        ("", None, NumberMatch.ALL),
        ("(wieś i kolonia)", "7", NumberMatch.UNKNOWN),
        ("33", "bez numeru", NumberMatch.NOT_LISTED),
    ],
)
def test_match(raw: str, house_number: str | None, expected: NumberMatch) -> None:
    assert HouseNumbers.parse(raw).match(house_number) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("12 A", "12a"),
        ("12/A", "12a"),
        (" 2 / 4 ", "2/4"),
        ("7", "7"),
        ("15B", "15b"),
    ],
)
def test_normalize_house_number(value: str, expected: str) -> None:
    assert normalize_house_number(value) == expected


def test_range_rejects_non_integers() -> None:
    assert "5" not in HouseNumberRange(1, 10)


def test_real_feed_loses_no_numbers(full_feed: list[dict[str, Any]]) -> None:
    """Every number written in the feed is understood or kept in the remainder."""
    lists = {
        address["numbers"]
        for entry in full_feed
        for address in entry["addresses"]
        if address["numbers"]
    }
    assert len(lists) > 1000
    leftovers = 0
    for raw in lists:
        parsed = HouseNumbers.parse(raw)
        understood = {int(n) for n in DIGITS.findall(" ".join(parsed.numbers))}
        for bounds in parsed.ranges:
            understood |= {bounds.first, bounds.last}
        kept = {int(n) for n in DIGITS.findall(parsed.remainder)}
        leftovers += bool(kept)
        assert {int(n) for n in DIGITS.findall(raw)} <= understood | kept, raw
    # Unparsed digits are plot numbers and cable joint ids ("ZK 1/2/2/1").
    assert leftovers <= len(lists) // 100
