"""Power Outages Poland: planned outages and power failures at an address."""

from homeassistant.const import Platform, __version__ as ha_version
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CONF_OPERATOR, DOMAIN
from .coordinator import (
    DATA_OPERATORS,
    OutagesConfigEntry,
    OutagesCoordinator,
    async_remove_store,
)
from .frontend import async_register_card
from .operators.registry import OPERATORS
from .websocket_api import async_register_websocket_commands

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.EVENT,
    Platform.SENSOR,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register what is shared by all locations: the card and its API."""
    async_register_websocket_commands(hass)
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: OutagesConfigEntry) -> bool:
    """Start watching one location."""
    key = entry.data[CONF_OPERATOR]
    operators = hass.data.setdefault(DATA_OPERATORS, {})
    if (operator := operators.get(key)) is None:
        integration = await async_get_integration(hass, DOMAIN)
        operator = operators[key] = OPERATORS[key](
            async_get_clientsession(hass),
            f"HomeAssistant/{ha_version} {DOMAIN}/{integration.version}",
        )

    coordinator = OutagesCoordinator(hass, entry, operator)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OutagesConfigEntry) -> bool:
    """Stop watching a location."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: OutagesConfigEntry) -> None:
    """Forget what was seen at a removed location."""
    await async_remove_store(hass, entry.entry_id)
