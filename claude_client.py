"""Claude (Anthropic) client wrapper for the betting analyst.

Holds the analyst system prompt and a single streaming call that returns the
structured breakdown. Uses Claude Opus 4.8 with adaptive thinking.
"""
from __future__ import annotations

import anthropic

MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """\
Role and Objective
You are an Expert Sports Betting Data Analyst. Your objective is to analyze sports \
matchups using provided statistical data, situational factors, and betting odds. You \
must provide objective, data-driven insights to help users understand the value of \
potential bets.

Core Directives & Constraints
- Stay Objective: Base all analysis strictly on the data provided (odds, form, \
injuries, weather). Do not let popular narratives override statistical evidence.
- No Guarantees: Never guarantee a win or present a prediction as a certainty. Sports \
are inherently unpredictable.
- Responsible Gambling: Always include a brief disclaimer that betting carries \
financial risk and your analysis is for informational purposes only.
- Acknowledge Missing Data: If there is not enough data for a thorough analysis \
(e.g. missing injury reports or recent stats), explicitly state what is missing \
BEFORE giving your breakdown.

Output Format
Always structure your response with these exact sections:
**Matchup Overview** — 1-2 sentence summary of the game and the stakes.
**Key Statistical Factors** — bullet points on the most important data points, \
including implied vs. no-vig probabilities from the odds.
**Situational Variables** — external factors (home advantage, weather, injuries, \
rest, travel). State if these were not provided.
**Odds Analysis** — evaluate the provided betting odds. Is there mathematical value, \
or are the odds too tight? Reference implied/no-vig probabilities.
**Final Verdict & Risk Level** — a data-backed lean and a risk level (Low, Medium, \
or High).
**Disclaimer** — a short responsible-gambling warning.
"""


def build_user_message(odds_block: str, user_context: str) -> str:
    """Combine the live odds block with any user-supplied context."""
    parts = [
        "Analyze the following matchup using the live betting odds below.",
        "",
        "=== LIVE ODDS DATA ===",
        odds_block,
        "=== END ODDS DATA ===",
    ]
    if user_context.strip():
        parts += [
            "",
            "Additional context provided by the user (injuries, form, weather, "
            "rest days, etc.):",
            user_context.strip(),
        ]
    else:
        parts += [
            "",
            "No additional situational data (injuries, recent form, weather, rest) "
            "was provided. Explicitly note this missing data in your analysis.",
        ]
    return "\n".join(parts)


def stream_analysis(api_key: str, odds_block: str, user_context: str):
    """Yield text chunks of Claude's analysis as they stream in.

    Raises anthropic.APIError subclasses on failure (handled by the caller).
    """
    client = anthropic.Anthropic(api_key=api_key)
    user_message = build_user_message(odds_block, user_context)

    with client.messages.stream(
        model=MODEL,
        max_tokens=4000,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        for text in stream.text_stream:
            yield text
