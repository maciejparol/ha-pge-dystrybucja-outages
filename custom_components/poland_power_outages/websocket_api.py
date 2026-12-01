"""WebSocket API feeding the dashboard card."""

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
import probatio

from .const import DOMAIN
from .coordinator import OutagesConfigEntry, OutagesCoordinator


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the commands of the integration."""
    websocket_api.async_register_command(hass, ws_subscribe_outages)


def _coordinator(hass: HomeAssistant, device_id: str) -> OutagesCoordinator:
    device = dr.async_get(hass).async_get(device_id)
    if device is not None:
        entry: OutagesConfigEntry | None = hass.config_entries.async_get_entry(
            device.config_entry_id
        )
        if (
            entry is not None
            and entry.domain == DOMAIN
            and entry.state is ConfigEntryState.LOADED
        ):
            return entry.runtime_data
    raise KeyError(device_id)


def serialize(coordinator: OutagesCoordinator) -> dict[str, Any]:
    """Describe the outages of a location for the card."""
    entry = coordinator.config_entry
    data = coordinator.data
    return {
        "title": entry.title,
        "operator": {
            "name": coordinator.operator.name,
            "page": coordinator.outages_page,
        },
        "area": (
            {"kind": coordinator.area.kind.value, "name": coordinator.area.name}
            if coordinator.area
            else None
        ),
        "fetched_at": data.fetched_at.isoformat(),
        "last_update_success": coordinator.last_update_success,
        "scope": coordinator.preferences.scope.value,
        "lookahead_days": coordinator.preferences.lookahead.days,
        "outages": [
            {
                "id": matched.outage.id,
                "kind": matched.outage.kind.value,
                "proximity": matched.proximity.value,
                "revoked": matched.outage.revoked,
                "revocation_reason": matched.outage.revocation_reason,
                "description": matched.outage.description,
                "windows": [
                    {
                        "start": window.start.isoformat(),
                        "end": window.end.isoformat() if window.end else None,
                    }
                    for window in matched.outage.windows
                ],
                "addresses": [
                    {
                        "city": address.city,
                        "street": address.street,
                        "numbers": address.house_numbers.raw or None,
                    }
                    for address in matched.outage.addresses
                ],
            }
            for matched in data.outages
            if coordinator.preferences.show_revoked or not matched.outage.revoked
        ],
    }


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/subscribe_outages",
        probatio.Required("device_id"): str,
    }
)
@callback
def ws_subscribe_outages(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the outages of a location now and after every update."""
    try:
        coordinator = _coordinator(hass, msg["device_id"])
    except KeyError:
        connection.send_error(
            msg["id"],
            websocket_api.ERR_NOT_FOUND,
            "No such Power Outages Poland device",
        )
        return

    @callback
    def forward() -> None:
        connection.send_message(
            websocket_api.event_message(msg["id"], serialize(coordinator))
        )

    subscription = _Subscription(coordinator.async_add_listener(forward))

    @callback
    def unload() -> None:
        # The entry is reloading or going away: tell the card to subscribe again.
        if subscription.cancel():
            connection.subscriptions.pop(msg["id"], None)
            connection.send_message(
                websocket_api.event_message(msg["id"], {"reload": True})
            )

    coordinator.config_entry.async_on_unload(unload)
    connection.subscriptions[msg["id"]] = subscription.cancel
    connection.send_result(msg["id"])
    forward()


class _Subscription:
    """A listener that can be cancelled from either end, once."""

    def __init__(self, remove_listener: CALLBACK_TYPE) -> None:
        self._remove_listener: CALLBACK_TYPE | None = remove_listener

    @callback
    def cancel(self) -> bool:
        """Stop listening; return whether it was still listening."""
        if self._remove_listener is None:
            return False
        self._remove_listener()
        self._remove_listener = None
        return True
