"""Sports Betting Analyst — Streamlit app.

Pulls live odds from The Odds API, lets you pick a matchup, optionally add
situational context, and generates a structured, data-driven breakdown with
Claude (Opus 4.8).

Run locally:   streamlit run app.py
On Replit:     the run button is wired up via .replit
"""
from __future__ import annotations

import os

import anthropic
import streamlit as st

import claude_client
from analysis import format_event_for_prompt
from odds_api import OddsAPIError, event_label, get_odds, get_sports

st.set_page_config(page_title="Sports Betting Analyst", page_icon="📊", layout="centered")


def get_secret(name: str) -> str:
    """Read a key from st.secrets first, then environment variables."""
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return os.environ.get(name, "")


st.title("📊 Sports Betting Analyst")
st.caption("Live odds + Claude-powered, data-driven matchup analysis.")

# ---------------------------------------------------------------- Sidebar: keys
with st.sidebar:
    st.header("🔑 API Keys")
    odds_key = get_secret("ODDS_API_KEY")
    anthropic_key = get_secret("ANTHROPIC_API_KEY")

    odds_key = st.text_input(
        "The Odds API key",
        value=odds_key,
        type="password",
        help="Free tier at the-odds-api.com (500 req/month).",
    )
    anthropic_key = st.text_input(
        "Anthropic API key",
        value=anthropic_key,
        type="password",
        help="From console.anthropic.com.",
    )
    st.markdown("---")
    st.caption(
        "Keys can also be set as **Secrets** on Replit "
        "(`ODDS_API_KEY`, `ANTHROPIC_API_KEY`) so you don't paste them each time."
    )

if not odds_key or not anthropic_key:
    st.info("👈 Enter both API keys in the sidebar to begin.")
    st.stop()

# ----------------------------------------------------------- Step 1: pick sport
st.subheader("1. Choose a sport")
try:
    sports = get_sports(odds_key)
except OddsAPIError as exc:
    st.error(f"Could not load sports: {exc}")
    st.stop()

# Only sports with active markets are useful; keep group for readability.
sports = [s for s in sports if not s.get("has_outrights", False)]
if not sports:
    st.warning("No in-season sports with game odds are available right now.")
    st.stop()

sport_labels = {f"{s['group']} — {s['title']}": s["key"] for s in sports}
sport_choice = st.selectbox("Sport", list(sport_labels.keys()))
sport_key = sport_labels[sport_choice]

# ---------------------------------------------------------- Step 2: pick matchup
st.subheader("2. Choose a matchup")
try:
    events, headers = get_odds(odds_key, sport_key)
except OddsAPIError as exc:
    st.error(f"Could not load odds: {exc}")
    st.stop()

remaining = headers.get("x-requests-remaining")
if remaining is not None:
    st.caption(f"The Odds API quota remaining this month: **{remaining}**")

if not events:
    st.warning("No upcoming events with odds for this sport. Try another.")
    st.stop()

event_map = {event_label(e): e for e in events}
event_choice = st.selectbox("Matchup", list(event_map.keys()))
event = event_map[event_choice]

odds_block = format_event_for_prompt(event)
with st.expander("📋 View raw odds being analyzed"):
    st.code(odds_block, language="text")

# ------------------------------------------------- Step 3: optional context
st.subheader("3. Add situational context (optional)")
user_context = st.text_area(
    "Injuries, recent form, weather, rest days, travel, etc.",
    placeholder=(
        "e.g. Home team's starting QB is questionable (ankle). Away team on a "
        "back-to-back. Rain expected, 15 mph wind."
    ),
    height=120,
)
st.caption(
    "The more real data you add, the sharper the analysis. Leave blank and the "
    "model will flag what's missing."
)

# ------------------------------------------------------ Step 4: run analysis
st.subheader("4. Generate analysis")
if st.button("🔍 Analyze matchup", type="primary", use_container_width=True):
    try:
        with st.spinner("Claude is analyzing the matchup…"):
            st.write_stream(
                claude_client.stream_analysis(anthropic_key, odds_block, user_context)
            )
    except anthropic.AuthenticationError:
        st.error("Invalid Anthropic API key.")
    except anthropic.RateLimitError:
        st.error("Anthropic rate limit hit. Wait a moment and try again.")
    except anthropic.APIError as exc:
        st.error(f"Anthropic API error: {exc}")

st.markdown("---")
st.caption(
    "⚠️ For informational purposes only. Betting carries real financial risk — "
    "never wager more than you can afford to lose. Not financial advice."
)
