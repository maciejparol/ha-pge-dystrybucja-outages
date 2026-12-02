"""Tests for the corpus of real outages and its evaluation, without the network."""

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import datetime
import importlib.util
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.geocoding import (
    GeocodedPlace,
    GeocoderError,
)
from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronNotFoundError,
)

from .conftest import FIXTURES, load_fixture

ROOT = Path(__file__).parents[1]
SEEN = datetime(2026, 12, 1, 21, 0, tzinfo=TIMEZONE)

type Geocode = Callable[[str], Awaitable[list[GeocodedPlace]]]


@pytest.fixture(scope="module")
def corpus() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "corpus", ROOT / "scripts" / "corpus.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def place(
    city: str,
    house: str,
    *,
    street: str | None = None,
    city_id: str = "9000625",
    commune_id: str = "903405",
    commune: str | None = None,
    county: str | None = None,
    voivodeship: str | None = None,
) -> GeocodedPlace:
    return GeocodedPlace(
        city=city,
        city_id=city_id,
        commune_id=commune_id,
        street=street,
        street_id=None,
        house_number=house,
        postal_code=None,
        latitude=None,
        longitude=None,
        voivodeship=voivodeship,
        county=county,
        commune=commune,
    )


def rows(*units: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    return [{"seen": SEEN.isoformat(), "unit": unit} for unit in units]


def answering(answers: dict[str, list[GeocodedPlace]]) -> Geocode:
    async def geocode(query: str) -> list[GeocodedPlace]:
        return answers.get(query, [])

    return geocode


def test_shelf_keeps_what_is_new(corpus: ModuleType, tmp_path: Path) -> None:
    shelf = corpus.Shelf(tmp_path / "pge.jsonl")
    assert shelf.rows() == []
    assert shelf.add([{"id": 1}, {"id": 2}, {"id": 1}], SEEN) == 2
    assert shelf.add([{"id": 2}, {"id": 3}], SEEN) == 1
    assert [row["unit"]["id"] for row in shelf.rows()] == [1, 2, 3]
    assert shelf.rows()[0]["seen"] == "2026-12-01T21:00:00+01:00"


async def test_record(
    corpus: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def gives(_session: object) -> list[Any]:
        return [{"id": 1}]

    async def fails(_session: object) -> list[Any]:
        raise ValueError("no list")

    monkeypatch.setattr(corpus, "RECORDERS", {"pge": gives, "stoen": fails})
    assert await corpus.record(tmp_path) == [
        "pge: 1 read, 1 new",
        "stoen: failed, ValueError: no list",
    ]
    assert await corpus.record(tmp_path) == [
        "pge: 1 read, 0 new",
        "stoen: failed, ValueError: no list",
    ]
    assert not (tmp_path / "stoen.jsonl").exists()


@pytest.mark.parametrize(
    ("text", "named"),
    [
        (
            "Wyrzyki Dolne: Lipowa Od 2 do 20 oraz od 1 do 11, Polna 138.",
            [("Wyrzyki Dolne", "Lipowa", "2"), ("Wyrzyki Dolne", "Polna", "138")],
        ),
        (
            "Brzozowo ul. Krótka 15-19 i 14-18a, ul. Długa 27A, dz. nr 573/1.",
            [("Brzozowo", "Krótka", "15"), ("Brzozowo", "Długa", "27A")],
        ),
        (
            "Kukki, ulica Lipowa okolice numerów 130 i 124, Polna",
            [("Kukki", "Lipowa", "130")],
        ),
        ("Kępa Wielka od nr 27 do 48, 60A", [(None, "Kępa Wielka", "27")]),
        ("Kukki odbiorcy zasilani ze stacji 12", []),
    ],
)
def test_named_addresses(
    corpus: ModuleType, text: str, named: list[tuple[str | None, str, str]]
) -> None:
    found = corpus.named_addresses(text)
    assert [(item.locality, item.name, item.number) for item in found] == named


def test_queries(corpus: ModuleType) -> None:
    assert corpus.queries(corpus.Named("Kukki", "Lipowa", "5")) == (
        "Kukki, Lipowa 5",
        "Lipowa 5",
    )
    assert corpus.queries(corpus.Named(None, "Kępa Wielka", "27")) == (
        "Kępa Wielka 27",
        "Kępa, Wielka 27",
    )


async def test_pge(corpus: ModuleType) -> None:
    entry = load_fixture("pge/power_outage_region_21.json")[0]
    geocode = answering(
        {
            "Pino Guowo 33": [place("Pino Guowo", "33")],
            # Another house than the one named: not this outage's address.
            "Pino-Promki 1": [place("Pino-Promki", "1/3", city_id="9000626")],
        }
    )
    summary = await corpus.Evaluation(geocode, 10, 0).run(
        corpus.PgeSource(), rows(entry, {"id": "not an outage"})
    )
    assert (summary.outages, summary.unreadable) == (1, 1)
    assert [(probe.place.name, probe.proximity) for probe in summary.probes] == [
        ("Pino Guowo 33", Proximity.ADDRESS)
    ]
    assert summary.probes[0].text.startswith("Pino Guowo: 33, 33b")


async def test_tauron(corpus: ModuleType) -> None:
    item = load_fixture("tauron/commune_outages.json")["OutageItems"][0]
    unit = {
        "county": {"county": "tresosz", "voivodeship": "Krukice"},
        "item": {**item, "Message": "Wyrzyki Górne: Kruczka 5, 7."},
    }
    found = place(
        "Wyrzyki Górne",
        "5",
        street="Jana Kruczka",
        county="tresosz",
        voivodeship="krukice",
    )
    elsewhere = replace(found, county="kukkowski")
    asked: list[Location] = []

    async def street_names(location: Location) -> tuple[str, ...]:
        asked.append(location)
        return ("Kruczka", "ul. Jana Kruczka")

    geocode = answering({"Wyrzyki Górne, Kruczka 5": [found, elsewhere]})
    summary = await corpus.Evaluation(geocode, 10, 0).run(
        corpus.TauronSource(street_names), rows(unit)
    )
    assert [probe.proximity for probe in summary.probes] == [Proximity.ADDRESS]
    assert [location.street for location in asked] == ["Jana Kruczka"]


async def test_energa(corpus: ModuleType) -> None:
    shutdown = load_fixture("energa/list.json")["document"]["payload"]["shutdowns"][0]
    source = corpus.EnergaSource()
    found = place("Kukki", "100", street="Chusany", commune="Stemin")
    geocode = answering(
        {
            "Pino Guowo 31": [place("Pino Guowo", "31", commune="Stemin")],
            "Kukki, Chusany 100": [found, replace(found, commune="Mysów")],
        }
    )
    summary = await corpus.Evaluation(geocode, 10, 0).run(source, rows(shutdown))
    assert [(probe.place.name, probe.proximity) for probe in summary.probes] == [
        ("Pino Guowo 31", Proximity.ADDRESS),
        ("Kukki, Chusany 100", Proximity.ADDRESS),
    ]


def test_enea(corpus: ModuleType) -> None:
    page = (FIXTURES / "enea" / "planned.html").read_text(encoding="utf-8")
    blocks = page.split(corpus.ENEA_BLOCK)[1:]
    units = [{"district": 7, "kind": "planned", "block": block} for block in blocks]
    source = corpus.EneaSource()
    outages, unreadable = source.read(rows(*units, units[0]))
    # The last block of the page has no time; the first is kept once.
    assert (len(outages), unreadable) == (3, 1)
    claims = source.claims(outages[0])
    assert [claim.queries for claim in claims] == [
        ("Pino Guowo, Chusany 1", "Chusany 1"),
        ("Pino Guowo, Lipowa 3", "Lipowa 3"),
    ]
    assert claims[0].accepts(place("Pino Guowo", "1", voivodeship="wielkopolskie"))
    assert not claims[0].accepts(place("Pino Guowo", "1", voivodeship="mazowieckie"))


def test_stoen(corpus: ModuleType) -> None:
    planned = load_fixture("stoen/planned.json")
    failures = load_fixture("stoen/failures_lv.json")["items"]
    source = corpus.StoenSource()
    outages, _ = source.read(
        rows(
            *({"list": "planned", "item": item} for item in planned),
            *({"list": "failures", "item": item} for item in failures),
        )
    )
    assert [claim.queries for claim in source.claims(outages[0])] == [
        ("Warszawa, ulica Chusany 12", "Warszawa, Chusany 12"),
        ("Warszawa, ulica Trikuty 64/66", "Warszawa, Trikuty 64/66"),
    ]
    lipowa = next(outage for outage in outages if outage.id == "planned-900102")
    assert [claim.queries for claim in source.claims(lipowa)] == [
        ("Warszawa, al. Aleja Lipowa 10",)
    ]
    assert source.claims(outages[0])[0].accepts(
        place("Warszawa", "12", city_id="0918123")
    )


async def test_geocoder_keeps_answers(corpus: ModuleType, tmp_path: Path) -> None:
    asked: list[str] = []

    async def search(query: str) -> list[GeocodedPlace]:
        asked.append(query)
        if query == "down":
            raise GeocoderError("no answer")
        return [place("Kukki", "5")]

    answers = corpus.Answers(tmp_path / "geocoder.json")
    geocode = corpus.geocoder(SimpleNamespace(async_search=search), answers)
    for _ in range(2):
        assert await geocode("Kukki 5") == [place("Kukki", "5")]
        assert await geocode("down") == []
    assert asked == ["Kukki 5", "down", "down"]
    answers.save()
    assert list(corpus.Answers(tmp_path / "geocoder.json").known) == ["Kukki 5"]


async def test_street_names(corpus: ModuleType, tmp_path: Path) -> None:
    async def get_city(name: str, simc: str) -> str:
        return name

    async def get_street(city: str, name: str, ulic: str) -> SimpleNamespace:
        if ulic == "00002":
            raise TauronNotFoundError("no such street")
        return SimpleNamespace(name="Kruczka", full_name="ul. Jana Kruczka")

    client = SimpleNamespace(async_get_city=get_city, async_get_street=get_street)
    names = corpus.street_names(client, corpus.Answers(tmp_path / "streets.json"))

    def location(street_id: str | None) -> Location:
        return Location("Kukki", "9001181", street="Jana Kruczka", street_id=street_id)

    assert await names(location("00001")) == ("Kruczka", "ul. Jana Kruczka")
    assert await names(location("00002")) == ()
    assert await names(location(None)) == ()


def test_report(corpus: ModuleType) -> None:
    def probe(proximity: Proximity | None, house: str = "5") -> Any:  # noqa: ANN401
        return corpus.Probe("pge", "1", place("Kukki", house), proximity, "Kukki: 5")

    changes = corpus.compare(
        {probe(None).key: "same_locality", probe(None, "7").key: "address"},
        [probe(Proximity.ADDRESS), probe(None, "7"), probe(None, "9")],
    )
    assert [(change.before, change.better) for change in changes] == [
        ("same_locality", True),
        ("address", False),
    ]
    summary = corpus.Summary(
        corpus.PgeSource(), 3, 1, (probe(Proximity.ADDRESS), probe(None, "7"))
    )
    report = corpus.Report([summary], changes, SEEN)
    text = report.render()
    assert text.startswith("# Matching of recorded outages, 2026-12-01 21:00")
    assert "| PGE Dystrybucja | 3 | 1 | 2 | 1 (50%) |" in text
    assert "Since the run before: 1 better, 1 worse." in text
    assert "- **worse**: address → none, Kukki 7" in text
    assert "## PGE Dystrybucja: not as `address`" in text
    assert "- **none**: Kukki 7" in text
    assert (
        corpus.Report([summary])
        .headline()
        .endswith("Nothing changed since the run before.\n")
    )


@pytest.mark.parametrize(
    ("street", "misread"),
    [
        ("3 Maja", False),
        ("ul. 3-go Maja", False),
        ("550-lecia Wyrzyk", False),
        ("1 Pułku Strzelców", False),
        ("7 Dywizjonu", True),
        ("ul. 7 Dywizjonu", True),
        ("Lipowa", False),
    ],
)
def test_misread_number(corpus: ModuleType, street: str, *, misread: bool) -> None:
    assert corpus.misread_number(street) is misread


async def test_streets_named_with_a_number(corpus: ModuleType) -> None:
    item = {
        "id": 1,
        "outageStart": "2026-12-04T08:00",
        "addresses": [
            {"streetName": "ul. 7 Dywizjonu", "houseNumbers": "5"},
            {"streetName": "ul. 3 Maja", "houseNumbers": "2"},
        ],
    }
    summary = await corpus.Evaluation(answering({}), 10, 0).run(
        corpus.StoenSource(), rows({"list": "planned", "item": item})
    )
    assert summary.unknown_numbered == ("7 Dywizjonu",)
    report = corpus.Report([summary], moment=SEEN)
    assert "1 street names start with a number" in report.headline()
    assert "## Street names that start with a number" in report.render()
    assert "- 7 Dywizjonu" in report.render()
