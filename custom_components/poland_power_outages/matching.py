"""Decide how an outage relates to a configured location.

PGE publishes affected addresses with TERYT codes, so matching compares
identifiers (locality SIMC, street ULIC) and only falls back to names when an
identifier is missing. The outage outlines in the feed are too rough for this:
in a sample most affected addresses lay outside their outage's polygon.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
import re

from .house_numbers import NumberMatch
from .models import Outage, OutageAddress
from .operators.pge.districts import locality_ids

_STREET_PREFIX = re.compile(r"^(?:ul|al|pl|os|rondo|skwer|bulw)\.?\s+")
_WHITESPACE = re.compile(r"\s+")


class Proximity(StrEnum):
    """How an outage relates to a location, from most to least specific."""

    ADDRESS = "address"
    """The house number is listed or falls into a listed range."""

    STREET = "street"
    """The whole street is affected."""

    LOCALITY = "locality"
    """The whole locality is affected."""

    UNCERTAIN = "uncertain"
    """Listed in a way that cannot be interpreted reliably (prose instead of
    numbers, or house numbers given without the street)."""

    SAME_STREET = "same_street"
    """Other house numbers on the same street."""

    SAME_LOCALITY = "same_locality"
    """Other streets of the same locality."""

    SAME_COMMUNE = "same_commune"
    """Other localities of the same commune (gmina)."""

    @property
    def affects_location(self) -> bool:
        """Return whether the location itself is (or may be) without power."""
        return self in _AFFECTING

    @property
    def rank(self) -> int:
        """Return the position in specificity order; lower is more specific."""
        return _ORDER.index(self)


_ORDER = tuple(Proximity)
_AFFECTING = frozenset(
    {Proximity.ADDRESS, Proximity.STREET, Proximity.LOCALITY, Proximity.UNCERTAIN}
)


class Scope(StrEnum):
    """How far from the location outages are reported."""

    ADDRESS = "address"
    STREET = "street"
    LOCALITY = "locality"
    COMMUNE = "commune"


_SCOPE_REACH = {
    Scope.ADDRESS: (),
    Scope.STREET: (Proximity.SAME_STREET,),
    Scope.LOCALITY: (Proximity.SAME_STREET, Proximity.SAME_LOCALITY),
    Scope.COMMUNE: (
        Proximity.SAME_STREET,
        Proximity.SAME_LOCALITY,
        Proximity.SAME_COMMUNE,
    ),
}


def reported_proximities(
    scope: Scope, *, include_uncertain: bool
) -> frozenset[Proximity]:
    """Return the proximities worth reporting for a scope."""
    reported = {Proximity.ADDRESS, Proximity.STREET, Proximity.LOCALITY}
    if include_uncertain:
        reported.add(Proximity.UNCERTAIN)
    reported.update(_SCOPE_REACH[scope])
    return frozenset(reported)


@dataclass(frozen=True, slots=True)
class Location:
    """A place to watch, identified by TERYT codes."""

    city: str
    city_id: str | None
    commune_id: str | None = None
    street: str | None = None
    street_id: str | None = None
    house_number: str | None = None


def normalize_name(name: str) -> str:
    """Normalize a locality or street name for comparison."""
    name = _WHITESPACE.sub(" ", name).strip().casefold()
    return _STREET_PREFIX.sub("", name)


def _same_locality(address: OutageAddress, location: Location) -> bool:
    if address.city_id and location.city_id:
        return address.city_id in locality_ids(location.city_id)
    if (
        address.commune_id
        and location.commune_id
        and address.commune_id != location.commune_id
    ):
        return False
    return normalize_name(address.city) == normalize_name(location.city)


def _same_street(address: OutageAddress, location: Location) -> bool:
    if address.street is None or location.street is None:
        return False
    if address.street_id and location.street_id:
        return address.street_id == location.street_id
    return normalize_name(address.street) == normalize_name(location.street)


_LOCALITY_WIDE = {
    NumberMatch.ALL: Proximity.LOCALITY,
    NumberMatch.UNKNOWN: Proximity.UNCERTAIN,
    NumberMatch.NOT_LISTED: Proximity.SAME_LOCALITY,
}
_ON_STREET = {
    NumberMatch.LISTED: Proximity.ADDRESS,
    NumberMatch.ALL: Proximity.STREET,
    NumberMatch.UNKNOWN: Proximity.UNCERTAIN,
    NumberMatch.NOT_LISTED: Proximity.SAME_STREET,
}


def _classify_watched_area(address: OutageAddress, location: Location) -> Proximity:
    """Relate an address in the locality to a whole street or locality watched.

    Without a house number the watched place is the whole street or locality,
    so an outage of any house in it affects the place itself, as ``address``.
    An outage of all of it keeps ``street`` or ``locality``, which say so.
    """
    whole = address.house_numbers.match(None) is NumberMatch.ALL
    if address.street is None:
        if whole:
            return Proximity.LOCALITY
        # Houses named without a street are in the watched locality for
        # sure, but on the watched street only perhaps.
        return Proximity.ADDRESS if location.street is None else Proximity.UNCERTAIN
    if location.street is None or _same_street(address, location):
        return Proximity.STREET if whole else Proximity.ADDRESS
    return Proximity.SAME_LOCALITY


def classify_address(address: OutageAddress, location: Location) -> Proximity | None:
    """Relate one affected address of an outage to a location."""
    if not _same_locality(address, location):
        same_commune = location.commune_id and address.commune_id == location.commune_id
        return Proximity.SAME_COMMUNE if same_commune else None
    if location.house_number is None:
        return _classify_watched_area(address, location)

    numbers = address.house_numbers.match(location.house_number)
    if address.street is None:
        if numbers is NumberMatch.LISTED:
            # Numbers without a street are only certain where there are no
            # streets at all.
            return Proximity.ADDRESS if location.street is None else Proximity.UNCERTAIN
        return _LOCALITY_WIDE[numbers]
    if _same_street(address, location):
        return _ON_STREET[numbers]
    return Proximity.SAME_LOCALITY


def classify(outage: Outage, location: Location) -> Proximity | None:
    """Return the most specific relation between an outage and a location."""
    found = (classify_address(address, location) for address in outage.addresses)
    return min(
        (proximity for proximity in found if proximity is not None),
        key=lambda proximity: proximity.rank,
        default=None,
    )


@dataclass(frozen=True, slots=True)
class MatchedOutage:
    """An outage together with how it relates to the watched location."""

    outage: Outage
    proximity: Proximity


def match_outages(outages: Iterable[Outage], location: Location) -> list[MatchedOutage]:
    """Return every outage related to ``location``, most specific first."""
    matched = [
        MatchedOutage(outage, proximity)
        for outage in outages
        if (proximity := classify(outage, location)) is not None
    ]
    matched.sort(key=lambda item: (item.proximity.rank, item.outage.start))
    return matched
