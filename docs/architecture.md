# Architecture Document — Airport Investment Intelligence Agent

## Overview

An AI-powered conversational agent that helps investment analysts identify US airports where terminal or runway expansion projects are likely to be most profitable. The agent combines live flight data, public airport metadata, and a deterministic scoring engine — with a language model (Gemini) handling natural language understanding and explanation.

---

## System Architecture

```
User (text or voice)
       │
       ▼
  Streamlit UI  (app.py)
       │
       ▼
  Gemini Agent  (agent/orchestrator.py)
  — parses intent, decides which tools to call, generates explanations
       │
       ├──► get_airport_info          → OurAirports CSV (fetched at startup)
       ├──► get_flight_stats          → OpenSky Network REST API (last 7 days)
       ├──► compute_investment_score  → Scoring Engine (deterministic)
       ├──► rank_airports_in_region   → Scoring Engine (deterministic, ranked list)
       └──► compare_airports          → Scoring Engine (side-by-side)
```

---

## Data Sources

| Source | What it provides | Access |
|---|---|---|
| **OpenSky Network** | Departure/arrival counts, routes (ICAO codes), last 7 days | Free REST API, no auth needed |
| **OurAirports** | Airport name, city, state, type, coordinates, IATA/ICAO mapping | Free CSV, fetched at startup and cached in memory |

### Known data limitations
- **OpenSky anonymous tier**: up to 400 API credits/day; may miss 10–20% of flights due to transponder coverage gaps.
- **No YoY growth data**: OpenSky's anonymous API only exposes ~7 days of history. Bureau of Transportation Statistics (BTS) data would improve this but requires offline CSV ingestion.
- **Capacity estimates**: OurAirports does not provide official FAA slot or gate counts. Capacity is estimated by airport type:
  - `large_airport`: 600 flights/day
  - `medium_airport`: 150 flights/day
  - `small_airport`: 30 flights/day

---

## Scoring Methodology

### Investment Score (0–100)

The score is computed entirely in Python (`scoring/engine.py`) with no LLM involvement, making it deterministic and reproducible.

```
Investment Score = 0.45 × Utilization + 0.35 × Long-haul Ratio + 0.20 × Growth
```

| KPI | Formula | Rationale |
|---|---|---|
| **Utilization Rate** | `avg_daily_flights / estimated_capacity`, capped at 1.0 | High utilization = congestion = need for expansion |
| **Long-haul Ratio** | Fraction of departures where haversine distance to destination > 1,500 miles | Long-haul routes generate significantly more revenue per gate/slot; airports with high long-haul ratios offer better ROI on terminal investment |
| **Growth Score** | `min(yoy_growth_pct / 20, 1.0)`; neutral 0.3 when unavailable | Rising demand validates investment before breaking ground |

### Score interpretation
| Range | Label |
|---|---|
| 70–100 | Strong candidate |
| 40–70  | Moderate candidate |
| < 40   | Weak candidate |

### Weight rationale
- Utilization (45%) is weighted highest because it directly signals current capacity stress — the core trigger for investment.
- Long-haul ratio (35%) is weighted heavily because it captures revenue potential, distinguishing a high-value hub from a high-volume regional connector.
- Growth (20%) is weighted lowest because the data source (OpenSky 7-day window) cannot compute it; a neutral estimate is used, making this KPI least informative in the current implementation.

---

## Where and How AI Is Used

| Role | Details |
|---|---|
| **Intent parsing** | Gemini reads natural language questions and decides which tools to call and with what parameters |
| **Conversation continuity** | Full chat history is maintained in Streamlit session state; Gemini uses it for follow-up questions |
| **Narrative generation** | Gemini explains scores, sub-scores, and comparative rankings in plain English |
| **Uncertainty communication** | System prompt instructs Gemini to always flag data estimates, stale data, and missing information |
| **Scoring** | NOT the LLM — scoring is performed by a deterministic Python function for reproducibility and auditability |

---

## Key Tradeoffs

| Decision | Choice | Alternative considered | Reason |
|---|---|---|---|
| Scoring engine | Deterministic Python | LLM-generated rankings | Reproducibility; scores must not change between runs for the same inputs |
| Airport metadata | OurAirports CSV (fetched at runtime) | Bundled static JSON | Stays up to date; aligns with "use public APIs" requirement |
| Flight data | OpenSky Network (7-day window) | BTS T-100 monthly data | BTS has no REST API; OpenSky is live and free but shallower history |
| LLM provider | Google Gemini 1.5 Flash | OpenAI GPT-4o, Groq | Free tier; function calling support; sufficient reasoning quality |
| Frontend | Streamlit | React + FastAPI backend | Single-file Python app; appropriate for a one-day analyst tool |
| Region ranking limit | Top 10 airports (by size) | All airports in region | Caps OpenSky API calls; focuses on investment-relevant targets |

---

## Assumptions Summary

1. Airport capacity is estimated from OurAirports type classification — not official FAA slot data.
2. YoY growth is unknown for all airports; a neutral estimate (0.3/1.0) is applied uniformly.
3. Long-haul threshold is 1,500 miles, consistent with US domestic long-haul convention.
4. OpenSky flight counts may undercount actual operations by 10–20% due to transponder coverage gaps.
5. Only airports with `scheduled_service = yes` in OurAirports are considered.
6. Region definitions follow conventional US geographic groupings (see `REGION_STATES` in `ourairports_client.py`).

---

## Voice Input

The Streamlit UI integrates the browser's Web Speech API via `streamlit-mic-recorder`. Speech is transcribed client-side (in Chrome/Edge) and submitted as text to the agent. No additional API key is required. Firefox is not supported by the Web Speech API.

---

## Suggested Improvements (Beyond Scope)

- Ingest BTS T-100 monthly segment data for real YoY growth calculation.
- Add runway count from OurAirports `runways.csv` for a more precise capacity model.
- Cache OurAirports data to disk with a daily TTL to reduce startup latency.
- Add a Plotly bar chart to the UI for side-by-side score visualization.
- Authenticate with OpenSky for higher rate limits and longer history windows.
