"""Tests for serving the dashboard card."""

import hashlib
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
import pytest

from custom_components.poland_power_outages import frontend


async def test_card_is_served_and_loaded(hass: HomeAssistant, tmp_path: Path) -> None:
    card = tmp_path / "card.js"
    card.write_text("customElements.define('x', class extends HTMLElement {});")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")

    with (
        patch.object(frontend, "CARD_PATH", card),
        patch("homeassistant.components.frontend.add_extra_js_url") as add_js,
    ):
        await frontend.async_register_card(hass)

    (paths,) = hass.http.async_register_static_paths.call_args.args
    assert paths[0].url_path == "/poland_power_outages/poland-power-outages-card.js"
    assert paths[0].path == str(card)
    (url,) = add_js.call_args.args[1:]
    digest = hashlib.sha256(card.read_bytes()).hexdigest()[:16]
    assert url == f"/poland_power_outages/poland-power-outages-card.js?v={digest}"
    assert paths[0].cache_headers


async def test_a_changed_card_gets_a_new_url(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    card = tmp_path / "card.js"
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")
    urls = []
    for content in ("console.log(1);", "console.log(2);"):
        card.write_text(content)
        with (
            patch.object(frontend, "CARD_PATH", card),
            patch("homeassistant.components.frontend.add_extra_js_url") as add_js,
        ):
            await frontend.async_register_card(hass)
        urls.append(add_js.call_args.args[1])
    assert urls[0] != urls[1]


async def test_nothing_to_serve_without_a_build(
    hass: HomeAssistant, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch.object(frontend, "CARD_PATH", tmp_path / "missing.js"):
        await frontend.async_register_card(hass)
    hass.http.async_register_static_paths.assert_not_called()
    assert "The dashboard card was not built" in caplog.text
