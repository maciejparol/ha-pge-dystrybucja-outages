"""Constants for the PGE Dystrybucja integration."""

from typing import Final
from zoneinfo import ZoneInfo

DOMAIN: Final = "pge_dystrybucja"

FEED_URL: Final = "https://power-outage.gkpge.pl/api/power-outage"
GEOCODER_URL: Final = "https://services.gugik.gov.pl/uug/"

PGE_TIMEZONE: Final = ZoneInfo("Europe/Warsaw")
