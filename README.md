# Airport Investment Intelligence Agent

An AI-powered agent that helps analysts identify promising US airport investment opportunities based on flight data and deterministic KPI scoring.

## Setup

```bash
cp .env.example .env
# Add your GEMINI_API_KEY to .env

uv sync
uv run streamlit run app.py
```

Get a free Gemini API key at https://aistudio.google.com/

## Example Questions

- Which airports in New England are strong candidates for terminal expansion?
- Compare LAX and SNA congestion levels
- What is the percentage of long haul flights out of Anchorage?
- What is the unmet flight demand in SFO and why?

## Architecture

See [docs/architecture.md](docs/architecture.md) for scoring methodology, tradeoffs, and AI usage.

## Data Sources

- **OpenSky Network** — live flight counts and routes (last 7 days, anonymous tier)
- **OurAirports** — airport metadata fetched at startup from `ourairports.com/data`
