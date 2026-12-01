"""Fill the local Home Assistant with public offices, two for every operator.

Run by ``mise run dev`` once Home Assistant answers, and by hand with
``mise run dev:seed``. Each office is added through the config flow, as a
user would add it, for every operator that watches fewer than two places;
offices already added are left as they are. The dashboard the card's strategy
builds is added too. It ends by saying where to log in and as whom.

A fresh instance is onboarded on the way: its owner is ``dev``, with the
password typed when asked, or given in ``HA_PASSWORD``; it is not stored. An
instance onboarded by hand needs a long-lived access token, from the profile
page, in ``HA_TOKEN`` or in ``.devhome/.seed-token``. Without either nothing
is added.
"""

import asyncio
from collections import Counter
import contextlib
import getpass
from http import HTTPStatus
import json
import os
from pathlib import Path
import sys
from typing import Any, Final

from aiohttp import ClientError, ClientSession

DEVHOME: Final = Path(
    os.environ.get("HA_CONFIG") or Path(__file__).parents[1] / ".devhome"
)
URL: Final = f"http://localhost:{os.environ.get('HA_PORT', '8123')}"
CLIENT_ID: Final = f"{URL}/"
DOMAIN: Final = "poland_power_outages"
OFFICES: Final = (
    ("pge", "Lublin, Spokojna 4"),
    ("pge", "Łódź, Piotrkowska 104"),
    ("tauron", "Katowice, Jagiellońska 25"),
    ("tauron", "Kraków, Basztowa 22"),
    ("energa", "Gdańsk, Nowe Ogrody 8/12"),
    ("energa", "Olsztyn, Plac Jana Pawła II 1"),
    ("enea", "Poznań, Plac Kolegiacki 17"),
    ("enea", "Szczecin, Wały Chrobrego 4"),
    ("stoen", "Warszawa, Plac Bankowy 3/5"),
    ("stoen", "Warszawa, Wiejska 4"),
)
OWNER: Final = "dev"
DASHBOARD: Final = "wylaczenia-pradu"
DASHBOARD_TITLE: Final = "Wyłączenia prądu"
STRATEGY: Final = "poland-power-outages"
PLACES_PER_OPERATOR: Final = 2
START_TIMEOUT: Final = 180
ATTEMPTS: Final = 3
ONBOARDING_PAGE: Final = "/onboarding.html"
TRANSIENT: Final = frozenset({"cannot_connect", "geocoder_unavailable"})


class SeedError(Exception):
    """Home Assistant could not be reached or answered unexpectedly."""


async def _json(session: ClientSession, method: str, path: str, **kwargs: Any) -> Any:  # noqa: ANN401
    async with session.request(method, f"{URL}{path}", **kwargs) as response:
        if response.status >= HTTPStatus.BAD_REQUEST:
            raise SeedError(f"{method} {path}: HTTP {response.status}")
        return await response.json(content_type=None)


async def _wait_until_running(session: ClientSession) -> bool:
    """Wait for the frontend; return whether the instance awaits onboarding."""
    for _ in range(START_TIMEOUT):
        with contextlib.suppress(ClientError):
            async with session.get(f"{URL}/", allow_redirects=False) as response:
                if response.status == HTTPStatus.OK:
                    return False
                if response.status == HTTPStatus.FOUND:
                    return response.headers.get("location") == ONBOARDING_PAGE
        await asyncio.sleep(1)
    raise SeedError(f"Home Assistant does not answer at {URL}")


def _new_password() -> str | None:
    """Return the password for the owner of a fresh instance, if one is given."""
    if password := os.environ.get("HA_PASSWORD"):
        return password
    try:
        # getpass asks on the terminal itself, also when mise redirects stdin.
        Path("/dev/tty").open(encoding="utf-8").close()
    except OSError:
        return None
    return getpass.getpass(f"Password for {OWNER}, the owner of {URL}: ") or None


async def _onboard(session: ClientSession, password: str) -> str:
    """Create the owner of a fresh instance; return its refresh token."""
    answer = await _json(
        session,
        "post",
        "/api/onboarding/users",
        json={
            "client_id": CLIENT_ID,
            "name": "Dev",
            "username": OWNER,
            "password": password,
            "language": "pl",
        },
    )
    tokens = await _json(
        session,
        "post",
        "/auth/token",
        data={
            "grant_type": "authorization_code",
            "code": answer["auth_code"],
            "client_id": CLIENT_ID,
        },
    )
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    await _json(session, "post", "/api/onboarding/core_config", headers=headers)
    await _json(session, "post", "/api/onboarding/analytics", headers=headers)
    await _json(
        session,
        "post",
        "/api/onboarding/integration",
        headers=headers,
        json={"client_id": CLIENT_ID, "redirect_uri": f"{URL}/?auth_callback=1"},
    )
    print(f"Onboarded, with the owner {OWNER}.")
    return str(tokens["refresh_token"])


async def _access_token(session: ClientSession, *, fresh: bool) -> str | None:
    """Return a token for the owner, onboarding a fresh instance first."""
    if token := os.environ.get("HA_TOKEN"):
        (DEVHOME / ".seed-token").write_text(token, encoding="utf-8")
        return token
    stored = DEVHOME / ".seed-token"
    refresh = DEVHOME / ".seed-refresh-token"
    if stored.exists():
        return stored.read_text(encoding="utf-8").strip()
    if fresh:
        if (password := _new_password()) is None:
            return None
        refresh.write_text(await _onboard(session, password), encoding="utf-8")
    if not refresh.exists():
        return None
    tokens = await _json(
        session,
        "post",
        "/auth/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh.read_text(encoding="utf-8").strip(),
            "client_id": CLIENT_ID,
        },
    )
    return str(tokens["access_token"])


async def _add(
    session: ClientSession, headers: dict[str, str], operator: str, address: str
) -> str:
    """Add one office through the config flow; return what happened."""
    flows = "/api/config/config_entries/flow"
    for attempt in range(1, ATTEMPTS + 1):
        step = await _json(
            session, "post", flows, headers=headers, json={"handler": DOMAIN}
        )
        flow = f"{flows}/{step['flow_id']}"
        step = await _json(
            session, "post", flow, headers=headers, json={"address": address}
        )
        if step.get("step_id") == "place":
            step = await _json(
                session, "post", flow, headers=headers, json={"place": "0"}
            )
        if step.get("step_id") == "operator":
            step = await _json(
                session, "post", flow, headers=headers, json={"operator": operator}
            )
        if step.get("type") == "create_entry":
            return f"added as {step['title']}"
        if step.get("type") == "abort":
            return (
                "already there"
                if step["reason"] == "already_configured"
                else step["reason"]
            )
        await _json(session, "delete", flow, headers=headers)
        errors = set((step.get("errors") or {}).values())
        if not errors & TRANSIENT or attempt == ATTEMPTS:
            break
        await asyncio.sleep(10)
    return f"not added: {step.get('errors')}"


def _places_per_operator() -> Counter[str]:
    """Count the places each operator watches, from Home Assistant's storage."""
    path = DEVHOME / ".storage" / "core.config_entries"
    if not path.exists():
        return Counter()
    entries = json.loads(path.read_text(encoding="utf-8"))["data"]["entries"]
    return Counter(
        entry["data"].get("operator") for entry in entries if entry["domain"] == DOMAIN
    )


def _usernames() -> list[str]:
    """Return who can log in, from Home Assistant's storage."""
    path = DEVHOME / ".storage" / "auth_provider.homeassistant"
    if not path.exists():
        return []
    users = json.loads(path.read_text(encoding="utf-8"))["data"]["users"]
    return [user["username"] for user in users]


def _login() -> str:
    """Describe how to log in: who, and which password."""
    users = _usernames()
    if (DEVHOME / ".seed-refresh-token").exists() or users == [OWNER]:
        return f"{OWNER}, with the password typed when it was first set up"
    if users:
        return f"{', '.join(users)}, with the password set during onboarding"
    return "finish the onboarding in the browser"


def _has_dashboard() -> bool:
    """Return whether the dashboard was added, from Home Assistant's storage."""
    path = DEVHOME / ".storage" / "lovelace_dashboards"
    if not path.exists():
        return False
    items = json.loads(path.read_text(encoding="utf-8"))["data"]["items"]
    return any(item["url_path"] == DASHBOARD for item in items)


async def _add_dashboard(session: ClientSession, token: str) -> str:
    """Add the dashboard built by the card's strategy; return what happened."""
    async with session.ws_connect(f"{URL}/api/websocket") as ws:
        await ws.receive_json()
        await ws.send_json({"type": "auth", "access_token": token})
        if (await ws.receive_json()).get("type") != "auth_ok":
            raise SeedError("the token was refused")
        requests: list[dict[str, Any]] = [
            {"type": "lovelace/dashboards/list"},
            {
                "type": "lovelace/dashboards/create",
                "url_path": DASHBOARD,
                "title": DASHBOARD_TITLE,
                "icon": "mdi:transmission-tower-off",
                "show_in_sidebar": True,
                "require_admin": False,
            },
            {
                "type": "lovelace/config/save",
                "url_path": DASHBOARD,
                "config": {"strategy": {"type": f"custom:{STRATEGY}"}},
            },
        ]
        for number, request in enumerate(requests, 1):
            await ws.send_json({"id": number, **request})
            answer = await ws.receive_json()
            if not answer.get("success"):
                raise SeedError(f"{request['type']}: {answer.get('error')}")
            if number == 1 and any(
                item["url_path"] == DASHBOARD for item in answer["result"]
            ):
                return "already there"
    return "added"


async def _seed(session: ClientSession, *, fresh: bool) -> None:
    """Add offices for operators with fewer than two places, and the dashboard."""
    places = _places_per_operator()
    missing = [
        (operator, address)
        for operator, address in OFFICES
        if places[operator] < PLACES_PER_OPERATOR
    ]
    if not missing and _has_dashboard():
        print(f"Every operator watches {PLACES_PER_OPERATOR} places or more.")
        return
    token = await _access_token(session, fresh=fresh)
    if token is None:
        print(
            "Offices or dashboard not added: give the owner's password for a fresh "
            "instance, HA_PASSWORD=<password> mise run dev:seed, or for one you "
            "onboarded a long-lived access token from your profile page, "
            "HA_TOKEN=<token> mise run dev:seed."
        )
        return
    headers = {"Authorization": f"Bearer {token}"}
    for operator, address in missing:
        try:
            result = await _add(session, headers, operator, address)
        except (ClientError, SeedError) as err:
            result = f"not added: {err}"
        print(f"{operator:7} {address:32} {result}")
    try:
        result = await _add_dashboard(session, token)
    except (ClientError, SeedError) as err:
        result = f"not added: {err}"
    print(f"dashboard {DASHBOARD_TITLE:30} {result}")


async def main() -> int:
    """Seed the local Home Assistant and say where to log in."""
    async with ClientSession() as session:
        try:
            fresh = await _wait_until_running(session)
            await _seed(session, fresh=fresh)
        except (ClientError, SeedError) as err:
            print(f"Offices not added: {err}", file=sys.stderr)
            return 1
    print(
        f"\nHome Assistant: {URL}\nDashboard:      {URL}/{DASHBOARD}\n"
        f"Log in as:      {_login()}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
