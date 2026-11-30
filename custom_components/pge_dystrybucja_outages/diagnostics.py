"""Diagnostics: what the integration sees, without the watched address."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant

from .const import CONF_HOUSE_NUMBER, CONF_STREET, CONF_STREET_ID
from .coordinator import PgeDystrybucjaConfigEntry

TO_REDACT = {
    CONF_HOUSE_NUMBER,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_STREET,
    CONF_STREET_ID,
    "title",
    "unique_id",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PgeDystrybucjaConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "last_update_success": coordinator.last_update_success,
        "preferences": {
            "key": coordinator.preferences.key,
            "proximities": sorted(coordinator.preferences.proximities),
        },
        "feed": {
            "fetched_at": data.fetched_at.isoformat(),
            "region_outages": data.region_outages,
            "skipped": data.skipped,
        },
        "reported_outages": [
            {
                "id": matched.outage.id,
                "kind": matched.outage.kind,
                "proximity": matched.proximity,
                "revoked": matched.outage.revoked,
                "windows": [
                    [w.start.isoformat(), w.end.isoformat() if w.end else None]
                    for w in matched.outage.windows
                ],
            }
            for matched in data.outages
        ],
    }
