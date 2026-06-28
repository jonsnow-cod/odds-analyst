"""Thin client for The Odds API (https://the-odds-api.com).

Free tier: 500 requests/month. Get a key at https://the-odds-api.com/.
Only the endpoints this app needs are wrapped here.
"""
from __future__ import annotations

import requests

BASE_URL = "https://api.the-odds-api.com/v4"
DEFAULT_TIMEOUT = 15


class OddsAPIError(Exception):
    """Raised when The Odds API returns an error or is unreachable."""


def _get(path: str, params: dict) -> tuple[object, dict]:
    """GET a path and return (json, response_headers).

    Raises OddsAPIError on any non-200 response or network failure.
    """
    try:
        resp = requests.get(f"{BASE_URL}{path}", params=params, timeout=DEFAULT_TIMEOUT)
    except requests.RequestException as exc:
        raise OddsAPIError(f"Network error contacting The Odds API: {exc}") from exc

    if resp.status_code == 401:
        raise OddsAPIError("Invalid API key (401). Check your The Odds API key.")
    if resp.status_code == 429:
        raise OddsAPIError("Rate limit / quota exceeded (429). Check your monthly usage.")
    if resp.status_code != 200:
        raise OddsAPIError(f"The Odds API error {resp.status_code}: {resp.text[:300]}")

    try:
        return resp.json(), dict(resp.headers)
    except ValueError as exc:
        raise OddsAPIError("Could not parse JSON from The Odds API.") from exc


def get_sports(api_key: str) -> list[dict]:
    """Return the list of in-season sports the key can access."""
    data, _ = _get("/sports", {"apiKey": api_key})
    if not isinstance(data, list):
        raise OddsAPIError("Unexpected response shape from /sports.")
    return data


def get_odds(
    api_key: str,
    sport_key: str,
    regions: str = "us",
    markets: str = "h2h,spreads,totals",
    odds_format: str = "american",
) -> tuple[list[dict], dict]:
    """Return (events, headers) for a sport.

    Each event includes bookmaker markets (moneyline, spread, totals).
    Headers carry x-requests-remaining / x-requests-used for quota display.
    """
    data, headers = _get(
        f"/sports/{sport_key}/odds",
        {
            "apiKey": api_key,
            "regions": regions,
            "markets": markets,
            "oddsFormat": odds_format,
        },
    )
    if not isinstance(data, list):
        raise OddsAPIError("Unexpected response shape from /odds.")
    return data, headers


def event_label(event: dict) -> str:
    """Human-friendly label for a matchup selectbox."""
    away = event.get("away_team", "Away")
    home = event.get("home_team", "Home")
    start = event.get("commence_time", "")
    return f"{away} @ {home}  ({start[:16].replace('T', ' ')} UTC)"
