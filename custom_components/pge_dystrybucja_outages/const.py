"""Constants for the PGE Dystrybucja integration."""

from datetime import timedelta
from typing import Final
from zoneinfo import ZoneInfo

DOMAIN: Final = "pge_dystrybucja_outages"

FEED_URL: Final = "https://power-outage.gkpge.pl/api/power-outage"
GEOCODER_URL: Final = "https://services.gugik.gov.pl/uug/"
OUTAGES_PAGE_URL: Final = "https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia"

# The feed is cached server-side for 300 s.
UPDATE_INTERVAL: Final = timedelta(minutes=5)
FEED_CACHE_TTL: Final = timedelta(minutes=4)
# Until the region is known the national feed (~2.3 MB) is polled: every
# 30 minutes at first, then twice as long after each miss, up to 6 hours.
UNKNOWN_REGION_UPDATE_INTERVAL: Final = timedelta(minutes=30)
UNKNOWN_REGION_MAX_UPDATE_INTERVAL: Final = timedelta(hours=6)
# How often the region is verified against the national feed.
REGION_CHECK_INTERVAL: Final = timedelta(days=1)

CONF_CITY: Final = "city"
CONF_CITY_ID: Final = "city_id"
CONF_COMMUNE_ID: Final = "commune_id"
CONF_STREET: Final = "street"
CONF_STREET_ID: Final = "street_id"
CONF_HOUSE_NUMBER: Final = "house_number"

CONF_SCOPE: Final = "scope"
CONF_INCLUDE_UNCERTAIN: Final = "include_uncertain"
CONF_OUTAGE_KINDS: Final = "outage_kinds"
CONF_LOOKAHEAD_DAYS: Final = "lookahead_days"
CONF_SHOW_REVOKED: Final = "show_revoked"
CONF_REMINDER_HOURS: Final = "reminder_hours"

DEFAULT_OPTIONS: Final = {
    CONF_SCOPE: "address",
    CONF_INCLUDE_UNCERTAIN: True,
    CONF_OUTAGE_KINDS: ["planned", "failure"],
    CONF_LOOKAHEAD_DAYS: 14,
    CONF_SHOW_REVOKED: False,
    CONF_REMINDER_HOURS: 12,
}

# Fired on the event bus for every outage event of every watched address, so
# that one automation can serve them all.
EVENT_OUTAGE: Final = f"{DOMAIN}_event"

ISSUE_FEED_BLOCKED: Final = "feed_blocked"
ISSUE_REGION_UNKNOWN: Final = "region_unknown"

PGE_TIMEZONE: Final = ZoneInfo("Europe/Warsaw")
