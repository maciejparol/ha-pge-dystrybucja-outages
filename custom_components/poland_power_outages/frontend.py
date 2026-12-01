"""Serve the dashboard card bundled with the integration."""

import hashlib
import logging
from pathlib import Path
from typing import Final

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN

CARD_FILENAME: Final = "poland-power-outages-card.js"
CARD_PATH: Final = Path(__file__).parent / "www" / CARD_FILENAME
CARD_URL: Final = f"/{DOMAIN}/{CARD_FILENAME}"

_LOGGER = logging.getLogger(__name__)


def _card_digest() -> str | None:
    try:
        return hashlib.sha256(CARD_PATH.read_bytes()).hexdigest()[:16]
    except FileNotFoundError:
        return None


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card and load it in every dashboard, no resource needed.

    The file is served with a month-long cache lifetime under a URL that
    carries a hash of its content, so browsers keep it until it changes and
    fetch the new one right after an update.
    """
    digest = await hass.async_add_executor_job(_card_digest)
    if digest is None:
        _LOGGER.warning(
            "The dashboard card was not built, so the card and the dashboard "
            "are missing: %s does not exist",
            CARD_PATH,
        )
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_PATH), cache_headers=True)]
    )
    if "frontend" in hass.config.components:
        from homeassistant.components.frontend import (  # noqa: PLC0415
            add_extra_js_url,
        )

        add_extra_js_url(hass, f"{CARD_URL}?v={digest}")
