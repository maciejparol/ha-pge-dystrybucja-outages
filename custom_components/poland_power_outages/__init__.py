"""Power Outages Poland: planned outages and power failures at an address."""

import logging

from homeassistant.const import (
    CONF_LATITUDE,
    CONF_LONGITUDE,
    Platform,
    __version__ as ha_version,
)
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
    lacks_plot,
    plot_data,
)
from .frontend import async_register_card
from .operators.registry import OPERATORS
from .plots import PlotFinder, PlotFinderError
from .websocket_api import async_register_websocket_commands

_LOGGER = logging.getLogger(__name__)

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
    if lacks_plot(entry.data):
        entry.async_create_background_task(
            hass, _async_add_plot(hass, entry), "find the plot under the house"
        )
    return True


async def _async_add_plot(hass: HomeAssistant, entry: OutagesConfigEntry) -> None:
    """Look up the plot of an address added before plots were looked up."""
    try:
        plot = await PlotFinder(async_get_clientsession(hass)).async_find(
            entry.data[CONF_LATITUDE], entry.data[CONF_LONGITUDE]
        )
    except PlotFinderError as err:
        _LOGGER.debug(
            "Plot of %s not found, trying again later: %s", entry.entry_id, err
        )
        return
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, **plot_data(plot)}
    )
    if plot is not None:
        hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: OutagesConfigEntry) -> bool:
    """Stop watching a location."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: OutagesConfigEntry) -> None:
    """Forget what was seen at a removed location."""
    await async_remove_store(hass, entry.entry_id)
