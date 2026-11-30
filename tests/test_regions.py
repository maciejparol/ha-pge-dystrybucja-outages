"""Tests for learning distribution regions from the feed."""

from custom_components.pge_dystrybucja.matching import Location
from custom_components.pge_dystrybucja.models import Outage
from custom_components.pge_dystrybucja.regions import available_regions, detect_region


def test_available_regions(full_feed_outages: list[Outage]) -> None:
    regions = available_regions(full_feed_outages)
    assert len(regions) == 48
    assert regions["21"] == "Trynina-Steno"
    names = list(regions.values())
    assert names == sorted(names, key=str.casefold)


def test_detect_by_locality(full_feed_outages: list[Outage]) -> None:
    location = Location("Pino Guowo", "9000625", "903405", house_number="33")
    assert detect_region(full_feed_outages, location) == "21"


def test_detect_by_commune(full_feed_outages: list[Outage]) -> None:
    # Stemin itself has no outage today, its commune does.
    location = Location("Stemin", "9000627", "903405")
    assert detect_region(full_feed_outages, location) == "21"


def test_detect_by_county(full_feed_outages: list[Outage]) -> None:
    # A made-up commune of the tresosz county (9034).
    location = Location("Gdzieś", "9999999", "903499")
    assert detect_region(full_feed_outages, location) == "21"


def test_detect_nothing_nearby(full_feed_outages: list[Outage]) -> None:
    # Danany is served by another operator.
    danany = Location("Danany", "8743352", "876708")
    assert detect_region(full_feed_outages, danany) is None
    assert detect_region(full_feed_outages, Location("X", "9999999")) is None
