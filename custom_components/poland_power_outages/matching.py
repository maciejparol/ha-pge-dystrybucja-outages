"""How an outage relates to a watched location, for every operator.

Each operator decides the relation from what it publishes; the scale and the
location are shared, and so is what the options report.
"""

from dataclasses import dataclass
from enum import StrEnum

from .house_numbers import NumberMatch
from .models import Outage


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
    plot: str | None = None
    """The number of the plot under the house, or of a plot watched without
    an address, e.g. ``"24/35"``."""


ON_STREET = {
    NumberMatch.LISTED: Proximity.ADDRESS,
    NumberMatch.ALL: Proximity.STREET,
    NumberMatch.UNKNOWN: Proximity.UNCERTAIN,
    NumberMatch.NOT_LISTED: Proximity.SAME_STREET,
}


@dataclass(frozen=True, slots=True)
class MatchedOutage:
    """An outage together with how it relates to the watched location."""

    outage: Outage
    proximity: Proximity
