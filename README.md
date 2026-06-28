# 📊 Sports Betting Analyst

A Streamlit app that pulls **live betting odds** and generates objective,
data-driven matchup breakdowns using **Claude (Opus 4.8)**.

It computes the deterministic betting math itself (implied probability, no-vig
probability) and hands the odds to Claude with an expert-analyst system prompt
that always returns the same structured report:

- **Matchup Overview**
- **Key Statistical Factors**
- **Situational Variables**
- **Odds Analysis** (is there mathematical value?)
- **Final Verdict & Risk Level** (Low / Medium / High)
- **Disclaimer**

> ⚠️ For informational purposes only. Betting carries real financial risk — never
> wager more than you can afford to lose. Not financial advice.

---

## What you need

1. **The Odds API key** — free tier (500 requests/month): https://the-odds-api.com/
2. **Anthropic API key** — https://console.anthropic.com/

---

## Run on Replit (one click)

1. Create a new Repl → **Import from GitHub** (or upload this folder).
2. Open the **Secrets** tab (🔒) and add:
   - `ODDS_API_KEY` = your The Odds API key
   - `ANTHROPIC_API_KEY` = your Anthropic key
3. Press **Run**. Replit installs `requirements.txt` and launches Streamlit on port 8080.

The `.replit` file already wires the run command, port, and deployment target,
so no extra setup is needed. (You can also paste the keys directly in the app's
sidebar instead of using Secrets.)

---

## Run locally

```bash
pip install -r requirements.txt

# Option A: copy the example secrets file and fill it in
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
#   then edit .streamlit/secrets.toml

# Option B: export env vars instead
export ODDS_API_KEY=...
export ANTHROPIC_API_KEY=...

streamlit run app.py
```

Open http://localhost:8501 (local) — on Replit it opens automatically.

---

## How it works

| File | Responsibility |
|------|----------------|
| `app.py` | Streamlit UI: pick sport → matchup → add context → analyze |
| `odds_api.py` | Thin client for The Odds API (`/sports`, `/odds`) |
| `analysis.py` | Betting math (implied & no-vig probability) + odds formatting |
| `claude_client.py` | Analyst system prompt + streaming call to Claude Opus 4.8 |

The app sends Claude the live odds plus any situational notes you provide. If you
leave the context box blank, the model explicitly flags the missing data before
giving its breakdown — as a responsible analyst should.

---

## Notes

- Odds are fetched live each time you select a sport; the sidebar shows your
  remaining monthly quota.
- The analysis math (vig removal, implied probability) is done in Python, so the
  numbers are deterministic and verifiable — Claude reasons over them rather than
  inventing them.
- Model: `claude-opus-4-8` with adaptive thinking. To change models, edit
  `MODEL` in `claude_client.py`.
