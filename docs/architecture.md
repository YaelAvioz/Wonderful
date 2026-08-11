# Architecture — Airport Investment Intelligence Agent

## Problem

An investment firm wants an AI agent that helps analysts **screen** US
airports for terminal/runway expansion potential, using flight-activity and
capacity-pressure signals, through a conversational interface. This is a
screening heuristic, not a financial model — the public data available has
no renovation cost, revenue, or fee information, so the agent identifies
airports worth further investment analysis; it never estimates ROI.

## Architecture

```
User (text or voice)
  → Chat UI (React+FastAPI, primary — or Streamlit, alternative)
  → LLM (Gemini) — parses intent, selects a tool
  → Tools (agent/tools.py) — fetch data from:
      • OurAirports (live public API) — airport metadata
      • Static reference dataset — flight volume/long-haul for ~90 major airports
      • OpenSky Network (live API) — fallback flight-activity snapshot
  → Deterministic Scoring Engine (scoring/engine.py) — pure Python, no LLM
  → Structured result (score, components, confidence, assumptions,
    data_provenance)
  → LLM explains the structured result in plain English
  → User
```

**The rule that must never be violated:** the LLM interprets intent, selects
tools, and explains results — it never invents an aviation statistic and
never calculates or adjusts a score by hand. `scoring/engine.py` is
independent of the LLM and unit-tested on its own (`tests/`).

## Data Sources

| Source | Provides | Live? |
|---|---|---|
| OurAirports | Airport name, city, type, coordinates | Live public API |
| OpenSky Network (`/states/all`) | Live aircraft snapshot near an airport | Live public API, but only a rough point-in-time signal |
| Static reference dataset (`data/static_stats.py`) | Flight volume & long-haul share for ~90 major airports | **Not live** — used because OpenSky's free tier no longer exposes historical route data without authentication. Always labeled `static_reference`, never presented as live. |

## Scoring Methodology

```
Investment Screening Score = 0.50 × Capacity Pressure
                            + 0.30 × Traffic Scale
                            + 0.20 × Long-haul Share
```

| KPI | Formula | Not to be confused with |
|---|---|---|
| **Capacity Pressure** (50%) | `min(avg_daily_flights / capacity_proxy, 1.5) / 1.5` | Official airport slot/terminal utilization — capacity is a heuristic proxy (large/medium/small airport type → 600/150/30 flights-per-day), not FAA data |
| **Traffic Scale** (30%) | `min(avg_daily_flights / 900, 1.0)` | Passenger demand — only flight counts exist here, no passenger data |
| **Long-haul Share** (20%) | share of flights ≥1,500 miles | Actual revenue — a plausible proxy, not a measurement |

Airports below **10 observed flights/day** are excluded from ranking with an
explicit reason (e.g. "only 3 observed flights/day, below the minimum
threshold of 10") instead of being scored on too little data. Every result
exposes the full point breakdown (not just the total), a confidence level —
`Medium` (static reference data), `Low` (rough live snapshot), or
`Insufficient data` (excluded); **never `High`**, since no flight-activity
source here is a direct, high-coverage observation — and a `data_provenance`
entry per metric (`observed` / `estimated` / `derived` / `static_reference`).
Regional rankings screen only the largest ~10 scheduled-service airports per
region, disclosed explicitly, to bound live per-airport lookups.

**On "unmet demand":** the available data is observed flight activity, not
demand. No source here provides rejected bookings, denied boarding, or
unavailable slots, so the agent never states an unmet-demand number —
instead it explains the limitation and offers Capacity Pressure as the
closest evidence-based proxy.

## Key Tradeoffs

- **Deterministic scoring over LLM-generated scores** — identical inputs
  must always produce identical scores.
- **A small, clearly-labeled static reference dataset** over pretending
  OpenSky's free tier still provides live historical route data (it doesn't,
  without authentication).
- **A heuristic 3-tier capacity proxy** over no capacity signal at all — no
  free source provides real FAA/slot/gate data.
- **Top-N largest airports per region**, not all of them — bounds live
  per-airport lookups per chat query; disclosed in every ranking result.
- **Two thin chat frontends** (React+FastAPI primary, Streamlit alternative)
  — both reuse the same agent/scoring code, so keeping both cost little.

## Where/How AI Is Used

| | LLM (Gemini) | Deterministic backend (Python) |
|---|---|---|
| Does | Parses intent, selects tools, holds conversation state, explains structured results | Fetches data, computes every KPI/score/ranking, validates & normalizes weight overrides for "what if" follow-ups |
| Does NOT | Invent a statistic, compute/adjust a score, claim capacity pressure = official utilization or unmet demand | Any natural-language reasoning — only returns structured dicts |

The system prompt (`agent/orchestrator.py`) enforces this split with
explicit MUST/MUST NOT rules. Five tools are exposed
(`get_airport_info`, `get_flight_stats_tool`, `compute_investment_score`,
`rank_airports_in_region`, `compare_airports`), all backed by
`scoring/engine.py` for anything numeric.

## Limitations

Not implemented, and not claimed to be: historical growth trends, passenger
demand/counts, official FAA terminal or slot capacity, airport financial
data (fees, revenue, operating cost), and any ROI/NPV model. A production
version would add authenticated OpenSky access (real route data), a real
historical dataset for growth, and runway/gate counts for a better capacity
proxy.
