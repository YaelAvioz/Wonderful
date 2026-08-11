# Airport Investment Intelligence Agent

### What this is

An AI-powered airport investment **screening** agent. It helps analysts identify
US airports where terminal/runway expansion may be worth investigating, using
public flight-activity data and a deterministic KPI scoring engine, through a
conversational chat interface.

### Architecture

**LLM + tools + deterministic scoring.** The LLM (Gemini) parses each question,
calls the right tool(s), and explains the result in plain English. Every number —
scores, rankings, percentages — is calculated in plain Python
(`scoring/engine.py`), not by the LLM.

```
User → Chat UI → LLM (intent + tool selection) → Tools → Data Sources
     → Deterministic Scoring → Structured Result → LLM Explanation → User
```

### Key design principle

**The LLM does not determine the score.** `scoring/engine.py` is a pure-Python,
independently-testable module with zero LLM involvement — the same inputs always
produce the same score. The LLM's job is orchestration and explanation only; the
system prompt (`agent/orchestrator.py`) explicitly forbids it from inventing
aviation statistics or computing/adjusting a score by hand.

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

Open the printed Vite URL (usually http://localhost:5173). The frontend proxies
`/api/*` to the FastAPI backend on port 8000.

### Option B — Streamlit UI (single-process alternative)

```bash
uv run streamlit run app.py
```

Both UIs talk to the same `AirportAgent` (`agent/orchestrator.py`) and the same
scoring engine.

## Demo questions

1. Which airports in New England are strong candidates for terminal expansion?
2. Compare LAX and SNA congestion levels.
3. What percentage of long-haul flights depart from Anchorage?
4. What is the unmet demand in SFO and why?

## Example response

**User:** "Which airports in New England are strong candidates for terminal
expansion?"

**Assistant** (structure, not a hardcoded answer — every number below comes from
a live tool call to `rank_airports_in_region`):

> Boston Logan (BOS) ranks highest in New England:
>
> **Investment Screening Score: 42.3/100 (Moderate screening candidate)**
> - Capacity Pressure: 23.3/50 (raw ratio 0.70, tag: Moderate)
> - Traffic Scale: 14.0/30 (raw: 420 flights/day, tag: Moderate)
> - Long-haul Share: 5.0/20 (raw: 25%, tag: Low)
>
> **Confidence:** Medium — flight activity is from a static reference dataset,
> not a live pull.
>
> **Assumptions:** Capacity is an airport-size proxy, not official FAA data;
> long-haul uses a 1,500-mile threshold.
>
> Three smaller New England airports (e.g. Rutland, Presque Isle) were excluded
> from ranking — insufficient observed flight data to score reliably.
>
> This is an Investment Screening Score, not a financial ROI prediction.

## Important limitation

**This is an investment screening prototype, not a financial profitability or
ROI model.** The available public data has no renovation cost, revenue, fee, or
passenger-revenue information, so no version of this system's output should be
read as an ROI or profitability estimate — only as a traffic/capacity screening
signal.

Some flight statistics are **static reference estimates**, not live data — used
because OpenSky's free tier no longer exposes historical route data without
authentication. Capacity Pressure is a **heuristic proxy** (observed flight
activity ÷ an airport-size-based capacity estimate), not official airport slot
or terminal capacity utilization. See
[docs/architecture.md](docs/architecture.md) for the full data-provenance,
scoring methodology, and uncertainty documentation.

## Data Sources

- **OurAirports** — airport metadata (name, city, type, coordinates), fetched
  live from a public CSV. *Observed.*
- **OpenSky Network** — live aircraft snapshot API (no auth), used as a fallback
  flight-activity signal for airports outside the reference dataset. *Observed
  (raw count), estimated (scaled daily figure).*
- **Static reference dataset** (`data/static_stats.py`) — hand-curated,
  order-of-magnitude flight activity/long-haul estimates for major airports.
  *Static reference*, clearly labeled as non-live throughout the app.

## Tests

```bash
uv run pytest
```
