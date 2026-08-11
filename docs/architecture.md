# Architecture Document — Airport Investment Intelligence Agent

## Overview

A conversational agent that helps investment analysts **screen** US airports for terminal or
runway expansion potential, using public airport/flight data and a deterministic scoring engine.
A language model (Gemini) handles natural language understanding and explanation; it never
computes scores itself.

**Important framing:** this system produces an **Investment Screening Score**, not a financial
ROI or profitability estimate. The available public data has no renovation cost, incremental
revenue, airport fee, or passenger-revenue information, so the system cannot and does not claim
to calculate actual investment returns. It identifies airports whose traffic and capacity
characteristics make them worth an analyst's further attention — the score is a screening
heuristic built from three explainable KPIs, not a prediction of financial outcome.

---

## System Architecture

Two chat frontends share the same agent and scoring engine:

```
User (text or voice)
       │
       ▼
  React chat UI (frontend/)  ──or──  Streamlit UI (app.py)
       │  fetch /api/chat                │  in-process
       ▼                                 │
  FastAPI bridge (api.py)  ◄─────────────┘
       │
       ▼
  Gemini Agent  (agent/orchestrator.py)
  — parses intent, decides which tool(s) to call, generates explanations
       │
       ├──► get_airport_info          → OurAirports CSV (fetched live at startup)
       ├──► get_flight_stats_tool     → reference dataset / OpenSky live snapshot
       ├──► compute_investment_score  → Deterministic Scoring Engine (scoring/engine.py)
       ├──► rank_airports_in_region   → Scoring Engine, ranked + excluded lists
       └──► compare_airports          → Scoring Engine, side-by-side
                │
                ▼
       Structured result (score, component breakdown, confidence,
       assumptions, limitations, data sources) — plain Python dict
                │
                ▼
       Gemini turns the structured result into a natural-language answer
```

The React UI (`frontend/`, talking to `api.py`) is the primary, actively developed interface —
it supports persistent conversations (localStorage), voice input, and streaming-style UI. The
Streamlit UI (`app.py`) is a simpler single-process alternative that exercises the same
`AirportAgent`; both are kept because neither adds meaningful complexity and the assignment
treats "chat interface" as a requirement, not "exactly one implementation of it."

### Why this architecture fits a one-day assignment
- One Python backend (`agent/`, `data/`, `scoring/`), no microservices, no database, no auth.
- The FastAPI layer exists solely to let the React frontend call the same agent code the
  Streamlit app already used in-process — it is a thin bridge, not a service boundary that adds
  new responsibilities.
- Scoring logic lives in exactly one module (`scoring/engine.py`) and is unit-tested directly,
  independent of the LLM, keeping the "risky" (non-deterministic) surface area small.

---

## Data Sources

| Source | What it provides | Access | Live? |
|---|---|---|---|
| **OurAirports** | Airport name, city, state, type, coordinates, IATA/ICAO mapping | Free CSV, fetched at startup, cached in memory | Yes — live fetch |
| **OpenSky Network** (`/states/all`) | Live ADS-B aircraft positions near an airport | Free REST API, no auth | Yes — live fetch, used as a fallback |
| **Static reference dataset** (`data/static_stats.py`) | Approximate daily flight volume and long-haul share for ~90 major US airports | Hand-curated, bundled with the project | **No — static, not a live pull** |

### Why a static reference dataset exists at all
OpenSky's historical route endpoints (`/flights/departure`, `/flights/arrival`) — the ones that
would give real per-route flight counts and destinations — now require an authenticated OpenSky
account for all users, including the anonymous/free tier. That makes them unusable as a "free
public API" for a one-day assignment. Two options were available: (1) skip flight-volume/route
data entirely, or (2) use a small, honestly-labeled reference dataset as a stand-in, backed by a
real live API call for airports outside it. Option 2 was chosen so the agent still has something
useful to say about the airports analysts most likely ask about, while every response makes clear
which numbers are live and which are static reference estimates (see `data_sources` and
`confidence` in every tool result).

**This dataset is explicitly not represented as BTS T-100 or any other verified official source.**
An earlier version of this project labeled it that way; that label has been removed because it
could not be substantiated, and doing so would violate the "communicate assumptions and
uncertainty honestly" requirement this system is built around.

### Known data limitations
- **No live route/destination data**: without OpenSky authentication, there is no free API that
  returns real flight routes, so long-haul share for most major airports comes from the static
  reference dataset, not computed live.
- **Live snapshot fallback is rough**: for airports outside the reference dataset, flight volume
  is estimated from a single live ADS-B aircraft count near the airport, scaled by a fixed
  multiplier (10x for smaller airports, 20x for large ones). This is a real API call but a crude
  estimate — it is labeled `live_snapshot` / **Low confidence** everywhere it's used.
- **No official capacity data**: OurAirports has no FAA slot, gate, or terminal capacity figures.
  Capacity is estimated purely from OurAirports' `type` field (large/medium/small airport) — see
  "Capacity Assumptions" below.

---

## Scoring Methodology

### Investment Screening Score (0–100)

Computed entirely in Python (`scoring/engine.py`), with no LLM involvement — deterministic and
reproducible for the same inputs.

```
Investment Screening Score = 50% Capacity Pressure + 30% Flight Volume + 20% Long-haul Share
```

| KPI | Formula | Why this KPI (not something else) |
|---|---|---|
| **Capacity Pressure** (50%) | `avg_daily_flights / estimated_capacity`, capped at 150% before normalizing to 0–1 | Directly measurable from the data the project has (observed flights, size-based capacity proxy). Highest weight because congestion relative to capacity is the clearest, most direct signal that expansion is worth investigating. |
| **Flight Volume** (30%) | `avg_daily_flights`, normalized against a fixed 900/day reference ceiling | A pure count from observed data — no capacity assumption baked in. Included as its own KPI (not folded into Capacity Pressure) because an airport can be highly pressured on a *small* capacity proxy while still being a minor airport in absolute terms; investors care about scale too. Normalizing against a **fixed** ceiling (not "max of whatever's being compared") keeps a given airport's score stable regardless of which other airports are in the same query. |
| **Long-haul Share** (20%) | `long-haul departures / total observed departures`, threshold ≥ 1,500 miles | Long-haul routes are a directly observable proxy for higher-value traffic (more fee revenue and concession spend per gate is a reasonable industry assumption), without claiming to measure actual revenue. Lowest weight because it's a revenue *proxy*, one step further removed from "does this airport need more capacity" than the other two KPIs. |

**Replaced KPI — Growth:** an earlier version of this engine included a 20% "YoY Growth" KPI.
It was removed. The only growth figures available were a single static, hand-typed number per
airport with no real underlying time series — not a measurement of year-over-year change, just a
guess presented as one. Scoring on it would have meant pretending to have data the project does
not have, so it was replaced with **Flight Volume** — one of the KPIs explicitly suggested in the
assignment's example formula, and something this project can actually compute from real observed
data (live or reference).

### What is NOT computed
- **No profitability / ROI**: no renovation cost, revenue, or fee data exists in the available
  sources, so no financial return is estimated. The score name and every explanation call this a
  *screening* score, not a financial prediction.
- **No unmet demand figure**: see the dedicated section below.

### Score interpretation
| Range | Label |
|---|---|
| 70–100 | Strong screening candidate |
| 40–70  | Moderate screening candidate |
| < 40   | Weak screening candidate |
| n/a    | Insufficient data — excluded, not scored |

### Score breakdown (always exposed, not just the total)
Every scored airport returns a structured breakdown, e.g.:

```
Boston Logan (BOS) — Investment Screening Score: 42.3/100 (Moderate)
  Capacity Pressure: 23.3/50   (raw ratio: 0.70, tag: Moderate)
  Flight Volume:     14.0/30   (raw: 420 flights/day, tag: Moderate)
  Long-haul Share:    5.0/20   (raw: 25%, tag: Low)
Confidence: Medium
```

`tag` (High/Moderate/Low) is computed from a fixed threshold in code (≥0.66 / ≥0.33 / below), not
an LLM judgment — so even the qualitative labels the agent uses in its explanation are
deterministic.

### Adjustable weights (supports "what if" follow-ups)
`compute_investment_score`, `rank_airports_in_region`, and `compare_airports` all accept optional
`capacity_pressure_weight` / `flight_volume_weight` / `longhaul_share_weight` overrides. Weights
don't need to sum to 1 — they're renormalized in `scoring/engine.py` — so a user can ask "what if
long-haul mattered twice as much?" and the agent calls the tool again with an adjusted weight,
producing a real recalculated score rather than an LLM guess about the effect.

---

## Capacity Assumptions (read this before trusting "utilization" numbers)

Capacity is **never** official FAA, gate, or terminal data — OurAirports does not provide it, and
no other source in this project does either. It is a coarse proxy based only on OurAirports'
`type` classification:

| Airport type | Assumed daily capacity |
|---|---|
| `large_airport` | 600 flights/day |
| `medium_airport` | 150 flights/day |
| `small_airport` | 30 flights/day |

These numbers are a heuristic proxy chosen to be roughly plausible for each size class, not
derived from any airport-specific engineering study. Every place the UI or the agent presents a
capacity-derived number, it is labeled "Capacity Pressure" or "estimated capacity proxy" — never
plain "utilization" or "capacity" — specifically so it isn't mistaken for authoritative data.

---

## "Unmet Demand" — What Can and Cannot Be Measured

The assignment asks about "unmet flight demand." This phrase is easy to answer dishonestly, so
it gets explicit treatment:

- **What the data shows**: OpenSky and the reference dataset describe *observed* flight activity
  — flights that happened (or a live snapshot of aircraft in the air/on the ground).
- **What the data does not show**: bookings that were never accepted, routes airlines wanted to
  fly but couldn't get a slot/gate for, or passengers turned away. None of the available public
  APIs expose rejected or unscheduled demand — that data simply isn't in scope for a free public
  API in a one-day project (it would require airline internal booking/yield data).
- **The proxy this system offers instead**: **Capacity Pressure** (`observed flights / estimated
  capacity proxy`). High capacity pressure *may* indicate constrained capacity, but it is not a
  count of turned-away passengers or rejected routes — it's a ratio of two things this project can
  actually measure (observed activity and a size-based capacity estimate).
- **Agent behavior**: the system prompt (`agent/orchestrator.py`) explicitly instructs the LLM to
  state that true unmet demand cannot be directly measured from this data, then offer Capacity
  Pressure as the evidence-based proxy — never to state a specific "unmet demand" number, because
  none exists in the data.

---

## Confidence and Missing/Insufficient Data

Every scored result includes a `confidence` value, derived from the data source actually used —
not from the score value itself:

| Confidence | When |
|---|---|
| Medium | Flight activity from the static reference dataset (the common case for major airports) |
| Low | Flight activity from a live OpenSky snapshot scaled by a rough multiplier |
| Insufficient data | No flight data found at all — airport is **excluded from rankings**, not scored |

Airports with `avg_daily_flights` below a minimum threshold, or no data source at all, are never
silently scored. `rank_airports_in_region` and `compare_airports` return them in a separate
`excluded` list with a plain-language reason (e.g. *"No usable flight observations were available
for Rutland–Southern Vermont Regional Airport, so no score was computed."*), instead of assigning
them a misleadingly low score.

---

## Where and How AI Is Used

| Role | Details |
|---|---|
| **Intent parsing** | Gemini reads natural language questions and decides which tool(s) to call and with what parameters |
| **Conversation continuity** | Full chat history is kept in the Gemini chat session (both UIs keep one `AirportAgent` per conversation); follow-ups reuse it |
| **Narrative generation** | Gemini turns the structured tool result (score, components, confidence, assumptions) into plain English |
| **Uncertainty communication** | The system prompt instructs Gemini to surface confidence and 1–3 relevant assumptions/limitations concisely on every scored answer, and to handle "unmet demand" questions per the section above |
| **Scoring** | **Not the LLM.** `scoring/engine.py` computes every score, component, and label. The LLM is instructed never to invent or adjust a number itself — reweighting requests go back through the tool, not through LLM arithmetic |

This separation is the core architectural rule of the project:

```
User → Chat UI → LLM (interprets question, picks tool) → Public APIs / reference data
     → Deterministic scoring engine → Structured result (score, components, confidence,
       assumptions, limitations, data sources) → LLM (explains the structured result) → User
```

---

## Key Tradeoffs

| Decision | Choice | Alternative considered | Reason |
|---|---|---|---|
| Scoring engine | Deterministic Python | LLM-generated rankings | Reproducibility; identical inputs must always produce identical scores |
| Growth KPI | Removed, replaced with Flight Volume | Keep a "neutral estimate" growth KPI | The only growth data available was a fabricated-looking static guess; scoring on it would misrepresent it as real |
| Flight/route data | Static reference dataset + live OpenSky snapshot fallback | Wait for/require authenticated OpenSky access | Free-tier historical route data is no longer available; a labeled reference dataset keeps the tool useful without pretending it's live |
| Flight volume normalization | Fixed 900/day ceiling | Normalize against the max of the current query's result set | Keeps a given airport's score stable across different queries/comparisons |
| Airport metadata | OurAirports CSV (fetched live) | Bundled static JSON | Stays current; satisfies "use public APIs" |
| LLM provider | Google Gemini 2.5 Flash | OpenAI GPT-4o, Groq | Free tier; function calling support; sufficient reasoning quality |
| Frontend | React + FastAPI (primary), Streamlit (alternative) | Pick exactly one | Both are thin, both reuse the same agent/scoring code, and keeping both cost little given how the project evolved |
| Region ranking limit | Top 10 airports (by size) per region | All airports in region | Bounds API calls per query; focuses on investment-relevant (larger) airports |
| Weight overrides | Optional per-call weight args, renormalized in the engine | Free-form natural-language reweighting handled by the LLM | Keeps reweighting deterministic and auditable instead of trusting the LLM's arithmetic |

---

## Assumptions Summary

1. Airport capacity is a heuristic proxy from OurAirports' `type` field — not official FAA/gate data.
2. Flight volume and long-haul share for major airports come from a static, hand-curated reference
   dataset (not a live pull); other airports use a live OpenSky snapshot scaled by a rough
   multiplier. Both are labeled in every tool result via `data_sources` and `confidence`.
3. Long-haul threshold is 1,500 miles, consistent with common US domestic long-haul convention.
4. "Capacity Pressure" is a proxy for possible constraint, not a measurement of rejected/unmet demand.
5. Only airports with `scheduled_service = yes` in OurAirports are considered.
6. Region definitions follow conventional US geographic groupings (`REGION_STATES` in `ourairports_client.py`).
7. This score is a traffic/capacity screening heuristic; it does not estimate financial ROI.

---

## Voice Input

Two independent voice paths exist, one per UI:
- **React UI**: `frontend/src/hooks/useVoiceInput.ts` wraps the browser's Web Speech API directly,
  with a live waveform (`VoiceWaveform.tsx`) driven by the Web Audio API. No server-side speech
  processing or additional API key required.
- **Streamlit UI**: `streamlit-mic-recorder`, also backed by the browser's Web Speech API.

Both are client-side transcription (Chrome/Edge); Firefox does not support the Web Speech API.

---

## What Would Be Added in a Production System

- Authenticated OpenSky access (or a paid aviation data provider) for real live route/destination
  data, removing the need for the static reference dataset entirely.
- Ingest a real historical dataset (e.g. BTS T-100 Domestic/International Segment Data, downloaded
  and processed offline) to support an honest, real growth KPI.
- Runway/gate counts (OurAirports `runways.csv`) for a materially better capacity proxy than a
  three-tier size bucket.
- If genuine financial modeling is in scope: renovation cost estimates, airport fee schedules, and
  passenger revenue data, to support an actual ROI/profitability model — clearly a different,
  larger effort than this screening tool.
- Persist conversations and scores server-side (currently: React keeps history in `localStorage`;
  Streamlit keeps it in-memory per session) if multi-device or multi-analyst continuity is needed.
- Automated data refresh/caching with a TTL for the OurAirports CSV instead of an in-process
  `lru_cache` that lives only as long as the server process.
