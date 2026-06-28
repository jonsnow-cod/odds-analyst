"""Betting-math helpers and odds-to-text formatting.

Keeps the deterministic math (implied probability, vig, edge) out of the LLM,
and builds the structured data block that gets handed to Claude.
"""
from __future__ import annotations


def american_to_implied_prob(odds: float) -> float:
    """Convert American odds to implied probability (0-1)."""
    if odds < 0:
        return -odds / (-odds + 100.0)
    return 100.0 / (odds + 100.0)


def american_to_decimal(odds: float) -> float:
    """Convert American odds to decimal odds."""
    if odds < 0:
        return 1.0 + 100.0 / -odds
    return 1.0 + odds / 100.0


def remove_vig_two_way(prob_a: float, prob_b: float) -> tuple[float, float]:
    """Normalize a two-way market's implied probabilities to remove the vig."""
    total = prob_a + prob_b
    if total <= 0:
        return prob_a, prob_b
    return prob_a / total, prob_b / total


def summarize_h2h(outcomes: list[dict]) -> list[str]:
    """Format moneyline outcomes with implied + no-vig probabilities."""
    lines: list[str] = []
    probs = [(o, american_to_implied_prob(o["price"])) for o in outcomes if "price" in o]
    if len(probs) == 2:
        (_, pa), (_, pb) = probs
        no_vig = remove_vig_two_way(pa, pb)
        vig_map = {id(probs[0][0]): no_vig[0], id(probs[1][0]): no_vig[1]}
    else:
        vig_map = {}
    for outcome, implied in probs:
        nv = vig_map.get(id(outcome))
        nv_txt = f", no-vig {nv * 100:.1f}%" if nv is not None else ""
        lines.append(
            f"    - {outcome['name']}: {outcome['price']:+g} "
            f"(implied {implied * 100:.1f}%{nv_txt})"
        )
    return lines


def format_event_for_prompt(event: dict, max_books: int = 4) -> str:
    """Render one event's bookmaker markets into a readable text block."""
    lines: list[str] = []
    away = event.get("away_team", "Away")
    home = event.get("home_team", "Home")
    lines.append(f"Matchup: {away} (away) @ {home} (home)")
    lines.append(f"Commence (UTC): {event.get('commence_time', 'unknown')}")
    lines.append(f"Sport: {event.get('sport_title', event.get('sport_key', 'unknown'))}")
    lines.append("")

    bookmakers = event.get("bookmakers", [])[:max_books]
    if not bookmakers:
        lines.append("No bookmaker odds available for this event.")
        return "\n".join(lines)

    for bm in bookmakers:
        lines.append(f"Bookmaker: {bm.get('title', bm.get('key'))}")
        for market in bm.get("markets", []):
            key = market.get("key")
            outcomes = market.get("outcomes", [])
            if key == "h2h":
                lines.append("  Moneyline:")
                lines.extend(summarize_h2h(outcomes))
            elif key == "spreads":
                lines.append("  Spread:")
                for o in outcomes:
                    pt = o.get("point")
                    pt_txt = f" {pt:+g}" if pt is not None else ""
                    lines.append(f"    - {o['name']}{pt_txt} @ {o.get('price'):+g}")
            elif key == "totals":
                lines.append("  Totals (O/U):")
                for o in outcomes:
                    pt = o.get("point")
                    pt_txt = f" {pt:g}" if pt is not None else ""
                    lines.append(f"    - {o['name']}{pt_txt} @ {o.get('price'):+g}")
        lines.append("")
    return "\n".join(lines)
