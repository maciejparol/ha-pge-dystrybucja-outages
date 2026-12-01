"""Tests for the WebSocket API used by the dashboard card.

The entry is set up (and the clock frozen) before the client authenticates,
so that the access token is not issued in the future of the frozen clock.
"""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.poland_power_outages.const import DOMAIN


async def subscribe(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, device_id: str
) -> Any:  # noqa: ANN401
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/subscribe_outages", "device_id": device_id}
    )
    return client


async def test_subscription(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, loaded_entry.entry_id), loaded_entry.entry_id
    )
    assert device is not None
    client = await subscribe(hass, hass_ws_client, device.id)
    assert (await client.receive_json())["success"]

    data = (await client.receive_json())["event"]
    assert data["title"] == "Pino Guowo 33"
    assert data["area"] == {"kind": "region", "name": "Trynina-Steno"}
    assert data["operator"] == {
        "name": "PGE Dystrybucja",
        "page": "https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia",
    }
    assert data["scope"] == "address"
    failure = next(o for o in data["outages"] if o["id"] == "641927")
    assert failure["kind"] == "failure"
    assert failure["proximity"] == "address"
    assert failure["windows"] == [
        {"start": "2026-11-30T07:52:48+01:00", "end": "2026-11-30T09:00:00+01:00"}
    ]
    assert failure["addresses"][0]["numbers"].startswith("33, 33b")

    # A reload replaces the coordinator: the card is told to subscribe again.
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert (await client.receive_json())["event"] == {"reload": True}


async def test_unknown_device(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    client = await subscribe(hass, hass_ws_client, "nope")
    response = await client.receive_json()
    assert not response["success"]
    assert response["error"]["code"] == "not_found"
