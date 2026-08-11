# Airport Investment Intelligence Agent

A conversational agent that helps analysts screen US airports for terminal/runway expansion \
potential, using public aviation data and a deterministic KPI scoring engine. An LLM (Gemini) \
handles conversation and explanation; it never invents scores — those come from \
`scoring/engine.py`.

## Setup

```bash
cp .env.example .env
# Add your GEMINI_API_KEY to .env

uv sync
```

Get a free Gemini API key at https://aistudio.google.com/

### Option A — React chat UI (primary)

```bash
# Terminal 1: API backend
uv run uvicorn api:app --reload

# Terminal 2: frontend
cd frontend
npm install
npm run dev
```

Open the printed Vite URL (usually http://localhost:5173). The frontend proxies `/api/*` to the \
FastAPI backend on port 8000.

### Option B — Streamlit UI (single-process alternative)

```bash
uv run streamlit run app.py
```

Both UIs talk to the same `AirportAgent` (`agent/orchestrator.py`) and the same scoring engine.

## Example Questions

- Which airports in New England are strong candidates for terminal expansion?
- Compare LAX and Santa Ana airport congestion levels.
- What is the percentage of long-haul flights out of Anchorage airport?
- What is the unmet flight demand in SFO airport and why?

## Architecture

See [docs/architecture.md](docs/architecture.md) for the scoring methodology, KPI definitions, \
data sources, assumptions/limitations, and key tradeoffs.

## Data Sources

- **OurAirports** — airport metadata (name, city, type, coordinates), fetched live from a public CSV.
- **OpenSky Network** — live aircraft snapshot API (no auth), used as a fallback flight-activity signal.
- **Static reference dataset** (`data/static_stats.py`) — hand-curated, order-of-magnitude flight \
  activity/long-haul estimates for major airports, used because OpenSky's free tier no longer \
  exposes historical route data without authentication. Clearly labeled as non-live throughout the app.

## Tests

```bash
uv run pytest
```
