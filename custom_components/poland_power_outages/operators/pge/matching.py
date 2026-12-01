"""How a PGE Dystrybucja outage relates to a watched location.

PGE publishes affected addresses with TERYT codes, so matching compares
identifiers (locality SIMC, street ULIC) and only falls back to names when an
identifier is missing. The outage outlines in the feed are too rough for this:
in a sample most affected addresses lay outside their outage's polygon.
"""

from collections.abc import Iterable
import re

from ...house_numbers import NumberMatch
from ...matching import ON_STREET, Location, MatchedOutage, Proximity
from ...models import Outage, OutageAddress
from .districts import locality_ids

_STREET_PREFIX = re.compile(r"^(?:ul|al|pl|os|rondo|skwer|bulw)\.?\s+")
_WHITESPACE = re.compile(r"\s+")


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


_PLOT_ON_A_STREET = {
    NumberMatch.ALL: Proximity.UNCERTAIN,
    NumberMatch.UNKNOWN: Proximity.UNCERTAIN,
    NumberMatch.NOT_LISTED: Proximity.SAME_LOCALITY,
}


def _classify_watched_plot(address: OutageAddress, location: Location) -> Proximity:
    """Relate an address in the locality to a plot watched without an address.

    The plot's street is not known, so a whole street may be its own.
    """
    numbers = address.house_numbers.match(None, location.plot)
    if numbers is NumberMatch.LISTED:
        return Proximity.ADDRESS
    if address.street is None:
        return _LOCALITY_WIDE[numbers]
    return _PLOT_ON_A_STREET[numbers]


def classify_address(address: OutageAddress, location: Location) -> Proximity | None:
    """Relate one affected address of an outage to a location."""
    if not _same_locality(address, location):
        same_commune = location.commune_id and address.commune_id == location.commune_id
        return Proximity.SAME_COMMUNE if same_commune else None
    if location.house_number is None:
        watched = _classify_watched_plot if location.plot else _classify_watched_area
        return watched(address, location)

    numbers = address.house_numbers.match(location.house_number, location.plot)
    if address.street is None:
        if numbers is NumberMatch.LISTED:
            # Numbers without a street are only certain where there are no
            # streets at all, or for the plot under the house.
            certain = location.street is None or address.house_numbers.names_plot(
                location.plot
            )
            return Proximity.ADDRESS if certain else Proximity.UNCERTAIN
        return _LOCALITY_WIDE[numbers]
    if _same_street(address, location):
        return ON_STREET[numbers]
    return Proximity.SAME_LOCALITY


def classify(outage: Outage, location: Location) -> Proximity | None:
    """Return the most specific relation between an outage and a location."""
    found = (classify_address(address, location) for address in outage.addresses)
    return min(
        (proximity for proximity in found if proximity is not None),
        key=lambda proximity: proximity.rank,
        default=None,
    )


def match_outages(outages: Iterable[Outage], location: Location) -> list[MatchedOutage]:
    """Return every outage related to ``location``, most specific first."""
    matched = [
        MatchedOutage(outage, proximity)
        for outage in outages
        if (proximity := classify(outage, location)) is not None
    ]
    matched.sort(key=lambda item: (item.proximity.rank, item.outage.start))
    return matched
