"""Districts of a city that the feed lists as localities of their own."""

import pytest

from custom_components.poland_power_outages.operators.pge.districts import (
    DISTRICTS,
    locality_ids,
    split_district,
)

DISTRICT = DISTRICTS[2]
EN_DASH = "\u2013"


def ascii_only(text: str) -> str:
    return text.translate(str.maketrans("ŁłóźśćńąężŻŚ", "LlozscnaezZS"))


@pytest.mark.parametrize(
    "query",
    [
        DISTRICT.name,
        DISTRICT.name.replace("-", " "),
        DISTRICT.name.upper(),
        ascii_only(DISTRICT.name).lower(),
        f"  {DISTRICT.name.replace('-', f' {EN_DASH} ')}  ",
    ],
)
def test_district_alone(query: str) -> None:
    assert split_district(query) == (DISTRICT, "")


def test_district_with_a_street() -> None:
    assert split_district(f"{DISTRICT.name}, Kreso 5") == (DISTRICT, "Kreso 5")


@pytest.mark.parametrize(
    "query", [DISTRICT.city, f"{DISTRICT.city}, Kreso 5", "Pino Guowo", ""]
)
def test_not_a_district(query: str) -> None:
    assert split_district(query) is None


def test_a_city_covers_its_districts() -> None:
    assert locality_ids(DISTRICT.parent_id) == {
        DISTRICT.parent_id,
        *(district.city_id for district in DISTRICTS),
    }
    assert locality_ids(DISTRICT.city_id) == {DISTRICT.city_id}
