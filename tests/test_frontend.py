"""Tests for serving the dashboard card."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.pge_dystrybucja import frontend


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
    assert paths[0].url_path == "/pge_dystrybucja/pge-dystrybucja-card.js"
    assert paths[0].path == str(card)
    (url,) = add_js.call_args.args[1:]
    assert url.startswith("/pge_dystrybucja/pge-dystrybucja-card.js?v=")


async def test_nothing_to_serve_without_a_build(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch.object(frontend, "CARD_PATH", tmp_path / "missing.js"):
        await frontend.async_register_card(hass)
    hass.http.async_register_static_paths.assert_not_called()
