"""Serve the dashboard card bundled with the integration."""

from pathlib import Path
from typing import Final

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

CARD_FILENAME: Final = "pge-dystrybucja-card.js"
CARD_PATH: Final = Path(__file__).parent / "www" / CARD_FILENAME
CARD_URL: Final = f"/{DOMAIN}/{CARD_FILENAME}"


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card and load it in every dashboard, no resource needed."""
    if hass.http is None or not await hass.async_add_executor_job(CARD_PATH.is_file):
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_PATH), cache_headers=True)]
    )
    if "frontend" in hass.config.components:
        from homeassistant.components.frontend import (  # noqa: PLC0415
            add_extra_js_url,
        )

        integration = await async_get_integration(hass, DOMAIN)
        # The version busts the browser cache after an update.
        add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
