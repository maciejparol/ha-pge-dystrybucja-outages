"""Keep real outages of every operator, and measure how well they are matched.

Usage:
    corpus.py record
        Add what every operator publishes now to .corpus/.
    corpus.py evaluate [--per-operator N] [--operator KEY] [--seed N]
        Check that the addresses the outages kept name are matched.

The corpus holds real place names, so it stays on the machine that records
it, in .corpus/, which git ignores. Recording adds only what is new: the
corpus grows with every run, and the fuzzers start from it where it exists.

Evaluating takes a sample of the outages and the addresses each names: those
the operator lists, or those picked out of its text. Each address is looked
up with GUGiK's geocoder, as setting the integration up would, and the
outage is related to it, as an update would. An address an outage names
should come out as ``address``; whatever does not is listed in
.corpus/report.md with the outage's text. The geocoder's answers are kept
too, so a run asks only about new addresses, and each run is compared with
the one before.
"""

from abc import ABC, abstractmethod
import argparse
import asyncio
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from functools import partial
import hashlib
import json
from pathlib import Path
import random
import re
import sys
from typing import Any, ClassVar, Final, override

from aiohttp import ClientSession, TCPConnector
from homeassistant.util.ssl import client_context

from custom_components.poland_power_outages.const import TIMEZONE, USER_AGENT
from custom_components.poland_power_outages.geocoding import (
    GeocodedPlace,
    GeocoderError,
    GugikGeocoder,
)
from custom_components.poland_power_outages.handwritten import (
    _name_starts,
    classify_message,
)
from custom_components.poland_power_outages.house_numbers import (
    HouseNumbers,
    normalize_house_number,
)
from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.models import (
    InvalidOutageError,
    Outage,
    OutageKind,
)
from custom_components.poland_power_outages.operators import OperatorError
from custom_components.poland_power_outages.operators.enea.api import EneaClient
from custom_components.poland_power_outages.operators.enea.const import (
    DISTRICTS,
    PRINT_URL,
)
from custom_components.poland_power_outages.operators.enea.models import (
    EneaOutage,
    parse_block,
)
from custom_components.poland_power_outages.operators.energa.api import EnergaClient
from custom_components.poland_power_outages.operators.energa.const import LIST_URL
from custom_components.poland_power_outages.operators.energa.models import (
    EnergaOutage,
    parse_shutdown,
)
from custom_components.poland_power_outages.operators.energa.operator import (
    classify_outage as classify_energa,
    in_commune,
)
from custom_components.poland_power_outages.operators.pge.api import (
    PgeDystrybucjaClient,
)
from custom_components.poland_power_outages.operators.pge.districts import (
    locality_ids,
)
from custom_components.poland_power_outages.operators.pge.feed import parse_entry
from custom_components.poland_power_outages.operators.pge.matching import (
    classify as classify_pge,
)
from custom_components.poland_power_outages.operators.stoen.api import (
    StoenClient,
    _items,
)
from custom_components.poland_power_outages.operators.stoen.const import (
    EXTENSIVE_FAILURES_URL,
    FAILURES_URLS,
    WARSAW_ID,
)
from custom_components.poland_power_outages.operators.stoen.models import (
    StoenOutage,
    parse_failure,
    parse_planned,
)
from custom_components.poland_power_outages.operators.stoen.operator import (
    classify_outage as classify_stoen,
)
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronClient,
    TauronNotFoundError,
    _timestamp,
)
from custom_components.poland_power_outages.operators.tauron.models import (
    TauronOutage,
    parse_item,
    parse_outages,
)
from custom_components.poland_power_outages.operators.tauron.operator import (
    SEARCH_AHEAD,
    SEARCH_BEHIND,
    classify_outage as classify_tauron,
)

ROOT = Path(__file__).parents[1]
CORPUS = ROOT / ".corpus"
TIMEOUT = 300.0

# TAURON lists outages by county, not for its whole area: a locality in each
# of these counties stands for its county.
TAURON_COUNTIES: Final = (
    ("Katowice", "0937474"),
    ("Gliwice", "0940000"),
    ("Pszczyna", "0942222"),
    ("Żywiec", "0927642"),
    ("Cieszyn", "0924158"),
    ("Lubliniec", "0931945"),
    ("Zawiercie", "0945491"),
    ("Racibórz", "0942469"),
    ("Kraków", "0950463"),
    ("Wadowice", "0926921"),
    ("Myślenice", "0951617"),
    ("Limanowa", "0960510"),
    ("Nowy Targ", "0961538"),
    ("Bochnia", "0981682"),
    ("Olkusz", "0941777"),
    ("Tarnów", "0981570"),
    ("Opole", "0965016"),
    ("Nysa", "0965789"),
    ("Kluczbork", "0965619"),
    ("Prudnik", "0965878"),
    ("Wrocław", "0986283"),
    ("Kłodzko", "0984077"),
    ("Bolesławiec", "0935989"),
    ("Jelenia Góra", "0935802"),
    ("Świdnica", "0984657"),
    ("Oleśnica", "0987213"),
    ("Zgorzelec", "0936546"),
)
_STREET_KIND: Final = re.compile(
    r"(?:ul|al|pl|os|ulica|aleja|aleje|plac|osiedle|rondo|skwer|bulwar)\b",
    re.IGNORECASE,
)
ENEA_BLOCK: Final = '<div class="unpl block info">'
ENEA_VOIVODESHIPS: Final = frozenset(
    {
        "wielkopolskie",
        "zachodniopomorskie",
        "lubuskie",
        "kujawsko-pomorskie",
        "dolnośląskie",
    }
)

CLAIMS_PER_OUTAGE = 2
QUERIES_PER_ADDRESS = 12
"""How many geocoder queries an operator may spend on each address checked."""

type Unit = Any
"""What an operator publishes about one outage, as it publishes it."""

type Row = dict[str, Any]


def _digest(unit: Unit) -> str:
    text = json.dumps(unit, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class Shelf:
    """One operator's outages in the corpus: a JSON line each, as first seen."""

    path: Path

    def rows(self) -> list[Row]:
        """Return everything kept, oldest first."""
        if not self.path.is_file():
            return []
        with self.path.open(encoding="utf-8") as file:
            return [json.loads(line) for line in file if line.strip()]

    def add(self, units: Iterable[Unit], seen: datetime) -> int:
        """Keep the units not kept yet; return how many there were."""
        known = {_digest(row["unit"]) for row in self.rows()}
        new = []
        for unit in units:
            if (digest := _digest(unit)) not in known:
                known.add(digest)
                new.append(unit)
        if new:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as file:
                for unit in new:
                    row = {"seen": seen.isoformat(timespec="seconds"), "unit": unit}
                    file.write(json.dumps(row, ensure_ascii=False) + "\n")
        return len(new)


async def record_pge(session: ClientSession) -> list[Unit]:
    """Read PGE Dystrybucja's national feed."""
    client = PgeDystrybucjaClient(session, user_agent=USER_AGENT)
    entries = await client._async_get_json(None)
    if not isinstance(entries, list):
        raise OperatorError("the feed is not a list")
    return entries


async def record_tauron(session: ClientSession) -> list[Unit]:
    """Read TAURON Dystrybucja's outages in the counties sampled."""
    client = TauronClient(session, user_agent=USER_AGENT)
    now = datetime.now(UTC)
    units: list[Unit] = []
    for name, simc in TAURON_COUNTIES:
        city = await client.async_get_city(name, simc)
        answer = await client._async_get_json(
            "outages/area",
            {
                "provinceGAID": str(city.voivodeship_gaid),
                "districtGAID": str(city.county_gaid),
                "fromDate": _timestamp(now - SEARCH_BEHIND),
                "toDate": _timestamp(now + SEARCH_AHEAD),
            },
        )
        county = {"county": city.county, "voivodeship": city.voivodeship}
        units += [
            {"county": county, "item": item} for item in answer.get("OutageItems") or []
        ]
    return units


async def record_energa(session: ClientSession) -> list[Unit]:
    """Read Energa Operator's list."""
    client = EnergaClient(session, user_agent=USER_AGENT)
    version = await client.async_get_version()
    document = json.loads(await client._async_get(version or LIST_URL))
    return list(document["document"]["payload"]["shutdowns"])


async def record_enea(session: ClientSession) -> list[Unit]:
    """Read Enea Operator's planned outages and failures in every district."""
    client = EneaClient(session, user_agent=USER_AGENT)
    units: list[Unit] = []
    for district in DISTRICTS:
        for kind, page in (
            (OutageKind.PLANNED, {}),
            (OutageKind.FAILURE, {"page": "awarie"}),
        ):
            body = await client._async_get(PRINT_URL, {"rejon": str(district), **page})
            units += [
                {"district": district, "kind": kind.value, "block": block}
                for block in body.decode(errors="replace").split(ENEA_BLOCK)[1:]
            ]
    return units


async def record_stoen(session: ClientSession) -> list[Unit]:
    """Read Stoen Operator's planned outages and failures."""
    client = StoenClient(session, user_agent=USER_AGENT)
    units: list[Unit] = [
        {"list": "planned", "item": item} for item in await client._async_get_planned()
    ]
    for url in (*FAILURES_URLS, EXTENSIVE_FAILURES_URL):
        units += [
            {"list": "failures", "item": item}
            for item in _items(await client._async_request("get", url))
        ]
    return units


RECORDERS: Final[dict[str, Callable[[ClientSession], Awaitable[list[Unit]]]]] = {
    "pge": record_pge,
    "tauron": record_tauron,
    "energa": record_energa,
    "enea": record_enea,
    "stoen": record_stoen,
}


async def record(directory: Path) -> list[str]:
    """Keep what every operator publishes now; describe what each gave."""
    seen = datetime.now(TIMEZONE)
    lines = []
    async with ClientSession(connector=TCPConnector(ssl=client_context())) as session:
        for key, fetch in RECORDERS.items():
            try:
                async with asyncio.timeout(TIMEOUT):
                    units = await fetch(session)
            except Exception as err:  # noqa: BLE001
                lines.append(f"{key}: failed, {type(err).__name__}: {err}")
                continue
            added = Shelf(directory / f"{key}.jsonl").add(units, seen)
            lines.append(f"{key}: {len(units)} read, {added} new")
    return lines


# Picking addresses out of hand-written texts. The geocoder decides which
# guesses are addresses, so a guess may be generous.

_TOKEN: Final = re.compile(
    r"(?P<number>\d+(?:[A-Za-z](?![^\W\d_]))?)|(?P<word>[^\W\d_]+)|(?P<mark>[:;,.\n])"
)
_NOT_A_NAME: Final = frozenset(
    {"od", "do", "nr", "oraz", "i", "ul", "ulica", "ulice", "dz", "w", "z"}
)
_BEFORE_STREETS: Final = frozenset({"ul", "ulica", "ulice", "al", "pl"})
_BEFORE_NUMBER: Final = frozenset(
    {
        "od",
        "nr",
        "numer",
        "numeru",
        "numery",
        "numerów",
        "okolice",
        "okolic",
        "okolicy",
        "posesja",
        "posesji",
        "budynek",
        "budynku",
    }
)
_MAX_NAME_WORDS = 4


@dataclass(frozen=True, slots=True)
class Named:
    """An address a text seems to name."""

    locality: str | None
    """The locality written before it, if any."""

    name: str
    """A street, a locality without streets, or both run together."""

    number: str


def named_addresses(text: str) -> list[Named]:
    """Pick out of a hand-written text the names followed by a house number."""
    found: list[Named] = []
    tokens = list(_TOKEN.finditer(text))
    locality: str | None = None
    run: list[str] = []
    owner: str | None = None
    for index, token in enumerate(tokens):
        word, number, mark = token["word"], token["number"], token["mark"]
        if word and word[:1].isupper() and word.casefold() not in _NOT_A_NAME:
            run.append(word)
            continue
        if run:
            name, run = " ".join(run), []
            following = tokens[index + 1]["word"] if index + 1 < len(tokens) else None
            heads = (
                mark == ":"
                or (word or "").casefold() in _BEFORE_STREETS
                or (mark == "," and (following or "").casefold() in _BEFORE_STREETS)
            )
            locality, owner = (name, None) if heads else (locality, name)
        if number and owner and len(owner.split()) <= _MAX_NAME_WORDS:
            found.append(Named(locality, owner, number))
            owner = None
        elif word and word.casefold() not in _BEFORE_NUMBER:
            owner = None
    return found


def queries(named: Named) -> tuple[str, ...]:
    """Return what to ask the geocoder for, most likely first."""
    asked = [f"{named.locality}, {named.name} {named.number}"] if named.locality else []
    asked.append(f"{named.name} {named.number}")
    words = named.name.split()
    if named.locality is None:
        asked += [
            f"{' '.join(words[:cut])}, {' '.join(words[cut:])} {named.number}"
            for cut in range(1, len(words))
        ]
    return tuple(asked)


@dataclass(frozen=True, slots=True)
class Claim:
    """An address an outage names."""

    number: str
    queries: tuple[str, ...]
    """What to ask the geocoder for, in turn, until it finds the address."""

    accepts: Callable[[GeocodedPlace], bool]
    """Whether a place found is in the outage's area."""


@dataclass(frozen=True, slots=True)
class Probe:
    """An address an outage names, and how the integration relates them."""

    operator: str
    outage: str
    place: GeocodedPlace
    proximity: Proximity | None
    text: str

    @property
    def key(self) -> str:
        """Identify the probe across runs: the outage, and the address's codes."""
        place = self.place
        address = f"{place.city_id}|{place.street_id or ''}|{place.house_number}"
        return f"{self.operator}|{self.outage}|{address}"

    @property
    def result(self) -> str:
        """Return the proximity, or ``none`` for an outage not related at all."""
        return self.proximity.value if self.proximity is not None else "none"


class Source[T](ABC):
    """An operator's outages in the corpus, read as the integration reads them."""

    key: ClassVar[str]
    name: ClassVar[str]

    @abstractmethod
    def read(self, rows: list[Row]) -> tuple[list[T], int]:
        """Return the outages, each once as last seen, and how many were unreadable."""

    @abstractmethod
    def identify(self, outage: T) -> str:
        """Return the operator's id of an outage."""

    @abstractmethod
    def text(self, outage: T) -> str:
        """Return where an outage is, as the operator writes it."""

    @abstractmethod
    def claims(self, outage: T) -> list[Claim]:
        """Return the addresses an outage names."""

    @abstractmethod
    async def relate(self, outage: T, location: Location) -> Proximity | None:
        """Relate an outage to a location, as an update would."""

    def streets(self, outage: T) -> list[str]:
        """Return the streets an outage names, where the operator lists them."""
        return []


def _address(locality: str, street: str | None, number: str) -> str:
    """Write an address as the geocoder takes it: ``"Łódź, Piotrkowska 104"``."""
    return f"{', '.join(filter(None, (locality, street)))} {number}"


def _houses(numbers: HouseNumbers) -> list[str]:
    """Return a house a list names: its first number, else a range's first."""
    if numbers.numbers:
        return sorted(numbers.numbers)[:1]
    return [
        str(listed.first)
        for listed in numbers.ranges[:1]
        if listed.first > 0 and listed.parity.admits(listed.first)
    ]


def _latest[T](outages: Iterable[T], identify: Callable[[T], str]) -> list[T]:
    return list({identify(outage): outage for outage in outages}.values())


def _read_each[T](
    rows: Iterable[Row], parse: Callable[[Row], T | None]
) -> tuple[list[T], int]:
    outages: list[T] = []
    unreadable = 0
    for row in rows:
        try:
            outage = parse(row)
        except InvalidOutageError:
            unreadable += 1
            continue
        if outage is not None:
            outages.append(outage)
    return outages, unreadable


def _in_locality(city_id: str | None, place: GeocodedPlace) -> bool:
    return city_id is None or city_id in locality_ids(place.city_id)


class PgeSource(Source[Outage]):
    """PGE Dystrybucja: addresses listed with their TERYT codes."""

    key = "pge"
    name = "PGE Dystrybucja"

    @override
    def read(self, rows: list[Row]) -> tuple[list[Outage], int]:
        outages, unreadable = _read_each(rows, lambda row: parse_entry(row["unit"]))
        return _latest(outages, self.identify), unreadable

    @override
    def identify(self, outage: Outage) -> str:
        return outage.id

    @override
    def text(self, outage: Outage) -> str:
        return "; ".join(
            ", ".join(filter(None, (address.city, address.street)))
            + f": {address.house_numbers.raw}"
            for address in outage.addresses
        )

    @override
    def claims(self, outage: Outage) -> list[Claim]:
        return [
            Claim(
                number,
                (_address(address.city, address.street, number),),
                partial(_in_locality, address.city_id),
            )
            for address in outage.addresses
            for number in _houses(address.house_numbers)
        ]

    @override
    async def relate(self, outage: Outage, location: Location) -> Proximity | None:
        return classify_pge(outage, location)

    @override
    def streets(self, outage: Outage) -> list[str]:
        return [address.street for address in outage.addresses if address.street]


class TauronSource(Source[TauronOutage]):
    """TAURON Dystrybucja: texts written by hand, related by the text alone.

    Many outages also list TAURON's ids of the houses they affect, which
    match a house wherever TAURON knows it; the text is what matches the rest.
    """

    key = "tauron"
    name = "TAURON Dystrybucja"

    def __init__(
        self, street_names: Callable[[Location], Awaitable[tuple[str, ...]]]
    ) -> None:
        """Look up TAURON's names of a street with ``street_names``."""
        self._street_names = street_names
        self._counties: dict[str, dict[str, str]] = {}

    @override
    def read(self, rows: list[Row]) -> tuple[list[TauronOutage], int]:
        items = [row["unit"]["item"] for row in rows]
        for row in rows:
            try:
                outage_id = parse_item(row["unit"]["item"]).id
            except InvalidOutageError:
                continue
            self._counties[outage_id] = row["unit"]["county"]
        outages, unreadable = parse_outages(items)
        return list(outages), unreadable

    @override
    def identify(self, outage: TauronOutage) -> str:
        return outage.id

    @override
    def text(self, outage: TauronOutage) -> str:
        return outage.message

    @override
    def claims(self, outage: TauronOutage) -> list[Claim]:
        county = self._counties.get(outage.id, {})
        accepts = partial(_in_county, county.get("county"), county.get("voivodeship"))
        return [
            Claim(named.number, queries(named), accepts)
            for named in named_addresses(outage.message)
        ]

    @override
    async def relate(
        self, outage: TauronOutage, location: Location
    ) -> Proximity | None:
        names = await self._street_names(location)
        return classify_tauron(outage, location, street_names=names)


def _in_county(
    county: str | None, voivodeship: str | None, place: GeocodedPlace
) -> bool:
    return (
        county is not None
        and (place.county or "").casefold() == county.casefold()
        and (place.voivodeship or "").casefold() == (voivodeship or "").casefold()
    )


class EnergaSource(Source[EnergaOutage]):
    """Energa Operator: places read out of its texts, in its counties."""

    key = "energa"
    name = "Energa Operator"

    @override
    def read(self, rows: list[Row]) -> tuple[list[EnergaOutage], int]:
        outages, unreadable = _read_each(rows, lambda row: parse_shutdown(row["unit"]))
        return _latest(outages, self.identify), unreadable

    @override
    def identify(self, outage: EnergaOutage) -> str:
        return outage.id

    @override
    def text(self, outage: EnergaOutage) -> str:
        return outage.message

    @override
    def claims(self, outage: EnergaOutage) -> list[Claim]:
        accepts = partial(_in_communes, outage)
        return [
            Claim(number, (_address(place.locality, place.street, number),), accepts)
            for place in outage.places
            for number in _houses(place.numbers)
        ]

    @override
    async def relate(
        self, outage: EnergaOutage, location: Location
    ) -> Proximity | None:
        return classify_energa(outage, location)

    @override
    def streets(self, outage: EnergaOutage) -> list[str]:
        return [place.street for place in outage.places if place.street]


def _in_communes(outage: EnergaOutage, place: GeocodedPlace) -> bool:
    return in_commune(outage, place.to_location())


class EneaSource(Source[EneaOutage]):
    """Enea Operator: texts written by hand, in its voivodeships."""

    key = "enea"
    name = "Enea Operator"

    @override
    def read(self, rows: list[Row]) -> tuple[list[EneaOutage], int]:
        outages, unreadable = _read_each(
            rows,
            lambda row: parse_block(
                row["unit"]["block"], OutageKind(row["unit"]["kind"])
            ),
        )
        return _latest(outages, self.identify), unreadable

    @override
    def identify(self, outage: EneaOutage) -> str:
        return outage.id

    @override
    def text(self, outage: EneaOutage) -> str:
        return f"{outage.area}: {outage.message}" if outage.area else outage.message

    @override
    def claims(self, outage: EneaOutage) -> list[Claim]:
        return [
            Claim(named.number, queries(named), _in_enea)
            for named in named_addresses(outage.message)
        ]

    @override
    async def relate(self, outage: EneaOutage, location: Location) -> Proximity | None:
        return classify_message(outage.message, location)


def _in_enea(place: GeocodedPlace) -> bool:
    return (place.voivodeship or "").casefold() in ENEA_VOIVODESHIPS


class StoenSource(Source[StoenOutage]):
    """Stoen Operator: streets and houses listed, in Warsaw."""

    key = "stoen"
    name = "Stoen Operator"

    @override
    def read(self, rows: list[Row]) -> tuple[list[StoenOutage], int]:
        def parse(row: Row) -> StoenOutage | None:
            unit = row["unit"]
            if unit["list"] == "planned":
                return parse_planned(unit["item"])
            return parse_failure(unit["item"], datetime.fromisoformat(row["seen"]))

        outages, unreadable = _read_each(rows, parse)
        return _latest(outages, self.identify), unreadable

    @override
    def identify(self, outage: StoenOutage) -> str:
        return outage.id

    @override
    def text(self, outage: StoenOutage) -> str:
        return "; ".join(
            f"{street.name}: {street.numbers.raw}" for street in outage.streets
        )

    @override
    def claims(self, outage: StoenOutage) -> list[Claim]:
        return [
            Claim(number, _warsaw_queries(street.name, number), _in_warsaw)
            for street in outage.streets
            for number in _houses(street.numbers)
        ]

    @override
    async def relate(self, outage: StoenOutage, location: Location) -> Proximity | None:
        return classify_stoen(outage, location)

    @override
    def streets(self, outage: StoenOutage) -> list[str]:
        return [street.name for street in outage.streets]


def _in_warsaw(place: GeocodedPlace) -> bool:
    return place.city_id == WARSAW_ID


def _warsaw_queries(street: str, number: str) -> tuple[str, ...]:
    """Ask for a street with its kind: the register names Warsaw's that way."""
    asked = (f"Warszawa, {street} {number}",)
    return (
        asked
        if _STREET_KIND.match(street)
        else (f"Warszawa, ulica {street} {number}", *asked)
    )


@dataclass(frozen=True, slots=True)
class Summary:
    """What evaluating one operator found."""

    source: Source[Any]
    outages: int
    unreadable: int
    probes: tuple[Probe, ...]
    unknown_numbered: tuple[str, ...] = ()
    """Streets named with a number first that hand-written texts would misread."""


@dataclass
class Evaluation:
    """Check that the addresses outages name are matched."""

    geocode: Callable[[str], Awaitable[list[GeocodedPlace]]]
    per_operator: int
    seed: int

    async def run[T](self, source: Source[T], rows: list[Row]) -> Summary:
        """Check a sample of an operator's outages."""
        outages, unreadable = source.read(rows)
        random.Random(f"{self.seed}:{source.key}").shuffle(outages)  # noqa: S311
        claims = (
            (outage, claim)
            for outage in outages
            for claim in source.claims(outage)[:CLAIMS_PER_OUTAGE]
        )
        probes: list[Probe] = []
        budget = self.per_operator * QUERIES_PER_ADDRESS
        for outage, claim in claims:
            if len(probes) >= self.per_operator or budget <= 0:
                break
            budget -= len(claim.queries)
            if (found := await self._find(claim)) is None:
                continue
            probes.append(
                Probe(
                    source.key,
                    source.identify(outage),
                    found,
                    await source.relate(outage, found.to_location()),
                    source.text(outage),
                )
            )
        unknown = {
            street
            for outage in outages
            for street in source.streets(outage)
            if misread_number(street)
        }
        return Summary(
            source, len(outages), unreadable, tuple(probes), tuple(sorted(unknown))
        )

    async def _find(self, claim: Claim) -> GeocodedPlace | None:
        """Return the address claimed, if the geocoder finds it, and it alone."""
        number = normalize_house_number(claim.number)
        for query in claim.queries:
            places = {
                (place.city_id, place.street_id, place.house_number): place
                for place in await self.geocode(query)
                if place.exact
                and normalize_house_number(place.house_number or "") == number
                and claim.accepts(place)
            }
            if len(places) == 1:
                return next(iter(places.values()))
        return None


class Answers:
    """Answers of a slow service, kept in a JSON file between runs."""

    def __init__(self, path: Path) -> None:
        """Load what was kept."""
        self.path = path
        self.known: dict[str, Any] = (
            json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        )

    def save(self) -> None:
        """Keep the answers for the next run."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(self.known, ensure_ascii=False, sort_keys=True, indent=1)
        self.path.write_text(text, encoding="utf-8")


def geocoder(
    geocoder: GugikGeocoder, answers: Answers
) -> Callable[[str], Awaitable[list[GeocodedPlace]]]:
    """Ask the geocoder only what it was not asked yet."""

    async def geocode(query: str) -> list[GeocodedPlace]:
        if query not in answers.known:
            try:
                places = await geocoder.async_search(query)
            except GeocoderError:
                return []
            answers.known[query] = [asdict(place) for place in places]
        return [GeocodedPlace(**place) for place in answers.known[query]]

    return geocode


def street_names(
    client: TauronClient, answers: Answers
) -> Callable[[Location], Awaitable[tuple[str, ...]]]:
    """Ask TAURON's register for its names of a street, as a watch does."""

    async def names(location: Location) -> tuple[str, ...]:
        if not (location.city_id and location.street and location.street_id):
            return ()
        key = f"{location.city_id}|{location.street_id}"
        if key not in answers.known:
            try:
                city = await client.async_get_city(location.city, location.city_id)
                street = await client.async_get_street(
                    city, location.street, location.street_id
                )
            except TauronNotFoundError:
                answers.known[key] = []
            except OperatorError:
                return ()
            else:
                answers.known[key] = [street.name, street.full_name]
        return tuple(answers.known[key])

    return names


RANKED: Final = (*(proximity.value for proximity in Proximity), "none")
MISSED: Final = frozenset({"same_street", "same_locality", "same_commune", "none"})


@dataclass(frozen=True, slots=True)
class Change:
    """A probe related differently than in the run before."""

    probe: Probe
    before: str

    @property
    def better(self) -> bool:
        """Return whether the outage is now related more specifically."""
        return RANKED.index(self.probe.result) < RANKED.index(self.before)


def compare(before: dict[str, str], probes: Iterable[Probe]) -> list[Change]:
    """Return the probes related differently than in the run before."""
    return [
        Change(probe, before[probe.key])
        for probe in probes
        if probe.key in before and before[probe.key] != probe.result
    ]


@dataclass
class Report:
    """The results of a run, for people."""

    summaries: list[Summary]
    changes: list[Change] = field(default_factory=list)
    moment: datetime = field(default_factory=lambda: datetime.now(TIMEZONE))

    def table(self) -> str:
        """Return how each operator's probes came out."""
        columns = ["Operator", "Outages", "Unreadable", "Checked", *RANKED]
        lines = [
            "| " + " | ".join(columns) + " |",
            "|" + " --- |" * len(columns),
        ]
        for summary in self.summaries:
            counts = [
                sum(1 for probe in summary.probes if probe.result == result)
                for result in RANKED
            ]
            checked = len(summary.probes)
            cells = [
                summary.source.name,
                str(summary.outages),
                str(summary.unreadable),
                str(checked),
                *(
                    f"{count} ({count / checked:.0%})" if count else ""
                    for count in counts
                ),
            ]
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)

    def headline(self) -> str:
        """Return the table and how this run differs from the one before."""
        better = sum(1 for change in self.changes if change.better)
        worse = len(self.changes) - better
        since = (
            f"Since the run before: {better} better, {worse} worse."
            if self.changes
            else "Nothing changed since the run before."
        )
        if unknown := self.unknown_numbered():
            since += (
                f"\n{len(unknown)} street names start with a number that texts"
                " written by hand would take for a house."
            )
        return f"{self.table()}\n\n{since}\n"

    def unknown_numbered(self) -> list[str]:
        """Return the streets named with a number first that would be misread."""
        found = {
            name for summary in self.summaries for name in summary.unknown_numbered
        }
        return sorted(found)

    def render(self) -> str:
        """Return the whole report, with every probe not related as ``address``."""
        parts = [
            f"# Matching of recorded outages, {self.moment:%Y-%m-%d %H:%M}",
            "",
            (
                "Each row checks addresses named by outages in the corpus: an"
                " address an outage names should come out as `address`."
            ),
            "",
            self.headline(),
        ]
        if self.changes:
            parts.append("## Changes since the run before\n")
            parts += [
                f"- {'better' if change.better else '**worse**'}: "
                f"{change.before} → {change.probe.result}, {_describe(change.probe)}"
                for change in self.changes
            ]
            parts.append("")
        for summary in self.summaries:
            odd = [probe for probe in summary.probes if probe.result != "address"]
            if not odd:
                continue
            odd.sort(key=lambda probe: RANKED.index(probe.result), reverse=True)
            parts.append(f"## {summary.source.name}: not as `address`\n")
            for probe in odd:
                parts.append(f"- **{probe.result}**: {_describe(probe)}")
                parts.append(f"  > {_quote(probe.text)}")
            parts.append("")
        if unknown := self.unknown_numbered():
            parts += [
                "## Street names that start with a number\n",
                (
                    "Operators list these streets. Written by hand after a comma,"
                    " their number would also be read as a house of the street"
                    " before, which leaves that house uncertain: the word after"
                    " the number belongs in `_AFTER_NUMBER` in `handwritten.py`,"
                    " an ordinal ending in `_ORDINAL`.\n"
                ),
                *(f"- {name}" for name in unknown),
                "",
            ]
        return "\n".join(parts)


_NUMBERED: Final = re.compile(r"(?:(?:ul|al|pl|os)\.\s*)?(?P<name>\d.*)")


def misread_number(street: str) -> bool:
    """Return whether a street's name starts with a number not known to begin one.

    After a comma such a number may be a house of the street before, as in
    "Lipowa 2, 74 Kukki 12"; a known name, "3 Maja", is read as a name.
    """
    if (found := _NUMBERED.fullmatch(street.strip())) is None:
        return False
    text = f", {found['name']}"
    return _name_starts(text, 0, len(text)) != (2,)


def _describe(probe: Probe) -> str:
    return f"{probe.place.label} (`{probe.operator}` outage `{probe.outage}`)"


def _quote(text: str, limit: int = 400) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


async def evaluate(
    directory: Path, keys: list[str], per_operator: int, seed: int
) -> Report:
    """Check samples of the operators' outages kept in the corpus."""
    geocoded = Answers(directory / "geocoder.json")
    streets = Answers(directory / "tauron-streets.json")
    async with ClientSession(connector=TCPConnector(ssl=client_context())) as session:
        tauron = TauronClient(session, user_agent=USER_AGENT)
        sources: list[Source[Any]] = [
            PgeSource(),
            TauronSource(street_names(tauron, streets)),
            EnergaSource(),
            EneaSource(),
            StoenSource(),
        ]
        evaluation = Evaluation(
            geocoder(GugikGeocoder(session), geocoded), per_operator, seed
        )
        try:
            summaries = await asyncio.gather(
                *(
                    evaluation.run(
                        source, Shelf(directory / f"{source.key}.jsonl").rows()
                    )
                    for source in sources
                    if source.key in keys
                )
            )
        finally:
            geocoded.save()
            streets.save()
    results = directory / "results.json"
    before = (
        json.loads(results.read_text(encoding="utf-8")) if results.is_file() else {}
    )
    probes = [probe for summary in summaries for probe in summary.probes]
    report = Report(list(summaries), compare(before, probes))
    results.write_text(
        json.dumps(
            {**before, **{probe.key: probe.result for probe in probes}},
            ensure_ascii=False,
            sort_keys=True,
            indent=1,
        ),
        encoding="utf-8",
    )
    (directory / "report.md").write_text(report.render(), encoding="utf-8")
    return report


def main() -> int:
    """Record or evaluate, as the command line says."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("record", help="keep what the operators publish now")
    check = commands.add_parser("evaluate", help="check that outages are matched")
    check.add_argument(
        "--per-operator", type=int, default=50, help="addresses to check (default: 50)"
    )
    check.add_argument(
        "--operator",
        action="append",
        choices=list(RECORDERS),
        help="only this operator; may be repeated",
    )
    check.add_argument("--seed", type=int, default=0, help="which sample to take")
    arguments = parser.parse_args()
    if arguments.command == "record":
        lines = asyncio.run(record(CORPUS))
        sys.stdout.write("\n".join(lines) + "\n")
        return 0 if all("failed" not in line for line in lines) else 1
    report = asyncio.run(
        evaluate(
            CORPUS,
            arguments.operator or list(RECORDERS),
            arguments.per_operator,
            arguments.seed,
        )
    )
    sys.stdout.write(report.headline())
    sys.stdout.write(f"\nThe report: {CORPUS / 'report.md'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
