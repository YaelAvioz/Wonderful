# Architecture Document — Airport Investment Intelligence Agent

## 1. Problem

An investment firm that funds airport modernization projects (terminal and runway
expansion) wants an AI agent that helps analysts **screen** US airports for
expansion potential — using flight activity, traffic scale, and capacity-pressure
signals — and answer follow-up questions conversationally.

This is explicitly a **screening** tool, not a financial model. The public data
available (airport metadata, flight activity) contains no renovation cost, revenue,
airport fee, or passenger-revenue data, so the agent identifies airports whose
*traffic and capacity characteristics* may deserve further investment analysis. It
does not, and cannot, estimate ROI or profitability.

---

## 2. Architecture

Two chat frontends share one backend pipeline:

```
User (text or voice)
       │
       ▼
React chat UI (frontend/)  ──or──  Streamlit UI (app.py)
       │  fetch /api/chat                │  in-process
       ▼                                 │
FastAPI bridge (api.py)  ◄───────────────┘
       │
       ▼
Gemini Agent (agent/orchestrator.py)
— parses intent, decides which tool(s) to call, generates explanations
       │
       ├──► get_airport_info          → OurAirports CSV (live public API)
       ├──► get_flight_stats_tool     → static reference dataset / OpenSky live snapshot
       ├──► compute_investment_score  → Deterministic Scoring Engine (scoring/engine.py)
       ├──► rank_airports_in_region   → Scoring Engine, ranked + excluded lists
       └──► compare_airports          → Scoring Engine, same weights for every airport
                │
                ▼
       Structured result: score, component breakdown, confidence,
       assumptions, limitations, data_provenance — a plain Python dict
                │
                ▼
       LLM turns the structured result into a natural-language explanation
                │
                ▼
              User
```

The React UI (`frontend/`, via `api.py`) is the primary, actively developed
interface — persistent conversations (localStorage), voice input, streaming-style
UI. The Streamlit UI (`app.py`) is a simpler single-process alternative exercising
the same `AirportAgent`. Both are kept because neither adds real complexity, and
"chat interface" is a requirement, not "exactly one implementation of it."

**The one architectural rule that must never be violated:** the LLM interprets
intent, selects tools, and explains results. It never invents an aviation
statistic, never calculates or adjusts a score by hand, and never claims a
number it didn't get from a tool call. `scoring/engine.py` is a pure-Python
module with zero LLM involvement — the same inputs always produce the same
score (see `tests/test_scoring.py`).

---

## 3. Data Sources

| Source | What it provides | Live or static | Limitations |
|---|---|---|---|
| **OurAirports** (`data/ourairports_client.py`) | Airport name, city, state, type, coordinates, IATA/ICAO mapping | **Live** — fetched from a public CSV at first use, cached in-process | No official capacity/slot/gate data of any kind. |
| **OpenSky Network** (`/states/all`, in `data/opensky_client.py`) | Live ADS-B aircraft positions near an airport | **Live** — real API call, used as a fallback flight-activity signal | Only a point-in-time snapshot; scaled into a rough daily estimate by a fixed multiplier (10x small/medium, 20x large). Not route/destination data. |
| **Static reference dataset** (`data/static_stats.py`) | Approximate daily flight volume and long-haul share for ~90 major US airports | **Static reference** — hand-curated, bundled with the project, not a live pull | This is the one genuinely non-live data source in the pipeline; see below for why. |

### Why the static reference dataset exists

OpenSky's historical route endpoints (`/flights/departure`, `/flights/arrival`) —
which would give real per-route flight counts and destinations — now require an
authenticated OpenSky account for all users, including the free tier. That makes
them unusable as a free public API for a one-day project. The alternative would be
to have nothing to say about most major airports at all. Instead, this project uses
a small, explicitly-labeled reference dataset as a stand-in, backed by a real live
API call (OpenSky's `/states/all`) for airports outside it. **Every tool result
that uses this dataset says so** via `data_source`, `data_type: "static_reference"`,
and a `Medium` (never `High`) confidence — it is never presented as live data.

An earlier version of this project labeled the same numbers as "BTS T-100 data."
That label was removed — it could not be substantiated, and doing so would
misrepresent a curated estimate as an official government statistic.

---

## 4. Scoring Methodology

### Investment Screening Score (0–100)

Computed entirely in Python (`scoring/engine.py`), with no LLM involvement:

```
Investment Screening Score = 0.50 × Capacity Pressure
                            + 0.30 × Traffic Scale
                            + 0.20 × Long-haul Share
```

| KPI | Formula | What it is NOT |
|---|---|---|
| **Capacity Pressure** (50%) | `min(avg_daily_flights / estimated_capacity, 1.5) / 1.5` → 0–1 | **Not** official airport slot/gate/terminal capacity utilization — `estimated_capacity` is a heuristic proxy (see §5). **Not** a measurement of rejected or unscheduled ("unmet") demand. |
| **Traffic Scale** (30%) | `min(avg_daily_flights / 900, 1.0)` → 0–1, fixed ceiling | **Not** passenger demand — no passenger-count data exists in this pipeline, only flight counts. |
| **Long-haul Share** (20%) | `long-haul departures / total observed departures`, threshold ≥ 1,500 miles | **Not** a measurement of actual revenue — long-haul routes are a plausible proxy for higher fee/concession revenue per gate, nothing more. |

**Normalization**: Capacity Pressure is capped at 150% of the capacity proxy before
normalizing (so an airport running well past its proxy capacity still scores higher
than one merely at it, without unbounded growth). Traffic Scale is normalized
against a **fixed** reference ceiling (900/day, roughly the busiest US airports in
the reference data) rather than the maximum of whatever airports are in the current
query — so a given airport's score is stable regardless of what it's compared against.

**Weights**: default 50/30/20, but every scoring tool accepts optional
`capacity_pressure_weight` / `traffic_scale_weight` / `longhaul_share_weight`
overrides for "what if" follow-ups (e.g. "what if long-haul mattered twice as
much"). Overrides don't need to sum to 1 — `scoring.engine.normalize_weights`
renormalizes them — and the LLM never computes the adjusted score itself; it
calls the tool again and explains the recomputed result.

### Minimum-data threshold

`MIN_FLIGHTS_FOR_SCORING = 10` (flights/day). Below this, an airport is
**excluded from ranking, not scored** — the tool returns
`sufficient_data: false` and an explicit `exclusion_reason`, e.g.:

> "Insufficient data for reliable scoring: only 3 observed flights/day, below the
> minimum threshold of 10."

Why 10 (the upper end of the reasonable 5–10 range): with the current data
sources, a nonzero flight count is never actually below 10 — every reference-
dataset entry is ≥15/day, and the live-OpenSky-snapshot fallback multiplies a raw
aircraft count by a 10×/20× scale factor, so a single stray detection already
reads as 10+. This means the exact threshold value has limited effect on today's
dataset, but it is an explicit, auditable floor (not an implicit one), and it
directly guards against the failure mode of a lone observation producing a
confident-looking score — which matters if the live-snapshot scaling is ever
tuned down, or a lower-volume data source is added later.

### Score breakdown (always exposed, not just the total)

```
Boston Logan (BOS) — Investment Screening Score: 42.3/100 (Moderate)
  Capacity Pressure: 23.3/50   (raw ratio: 0.70, tag: Moderate)
  Traffic Scale:     14.0/30   (raw: 420 flights/day, tag: Moderate)
  Long-haul Share:    5.0/20   (raw: 25%, tag: Low)
Confidence: Medium
```

Weighted contribution = `normalized_value × weight`, e.g. Capacity Pressure at a
0.70 normalized value with a 50-point weight → 35.0 points before rounding
nuances; the per-component `points` field in every tool result **is** this
weighted contribution, and the three always sum to `total_score` (enforced by
`tests/test_scoring.py::test_components_sum_to_total_score`). Component weight
percentages use largest-remainder rounding so they always sum to exactly 100,
even for uneven custom-weight splits (e.g. a 1/3-1/3-1/3 override).

### Interpretation

| Range | Label |
|---|---|
| 70–100 | Strong screening candidate |
| 40–70 | Moderate screening candidate |
| < 40 | Weak screening candidate |
| n/a | Insufficient data — excluded, not scored |

### Long-haul definition

A departure is classified long-haul if the great-circle distance to its
destination is **≥ 1,500 miles** (`LONGHAUL_MILES` in `scoring/engine.py`,
imported by `data/opensky_client.py` so the two never drift out of sync). This
is a project-defined convention, consistent with common US domestic long-haul
usage, not an industry-standard regulatory definition.

### A KPI that was removed

An earlier version of this engine included a 20% "Growth" (YoY flight change) KPI.
It was removed: the only growth figures available were a single static, hand-typed
number per airport, not a real time series — scoring on it would have meant
pretending to have data this project does not have. It was replaced with
**Traffic Scale**, one of the KPIs the assignment itself suggests, and something
this project can compute from data it actually has.

---

## 5. Assumptions

Explicitly, this system assumes:

- **Capacity proxy**: airport capacity is a heuristic lookup by OurAirports'
  `type` field — `large_airport` → 600 flights/day, `medium_airport` → 150,
  `small_airport` → 30 (`CAPACITY_BY_TYPE` in `data/ourairports_client.py`). These
  are plausible order-of-magnitude figures for each size class, **not** derived
  from any airport-specific engineering study or FAA data. Capacity Pressure is
  always presented as a proxy, never as "utilization" alone.
- **Long-haul definition**: ≥1,500 miles great-circle distance (see §4).
- **Flight-volume assumptions**: for ~90 major airports, flight volume comes from
  a static reference dataset (order-of-magnitude, not live). For all others, it
  comes from a live OpenSky aircraft-position snapshot scaled by a fixed
  multiplier — a real API call, but a rough one.
- **Regional candidate limitations**: `rank_airports_in_region` screens only the
  largest scheduled-service airports available in the dataset (up to
  `MAX_AIRPORTS_PER_REGION = 10`, largest OurAirports type first). This keeps a
  region query fast and avoids an unbounded number of sequential per-airport
  OpenSky calls, but it does mean smaller airports with real scheduled service can
  be excluded from a regional ranking. This is disclosed in every ranking result's
  `candidate_set_note`, not hidden.
- **Static data limitations**: the reference dataset is a curated snapshot, not
  continuously updated; it will drift from reality over time and carries no
  specific "as of" date.
- **Scope**: only US airports with `scheduled_service = yes` in OurAirports are
  considered.

---

## 6. Uncertainty

**What this system knows**: airport metadata (live), a size-based capacity proxy,
approximate flight-activity figures (mostly static reference, sometimes a rough
live snapshot), and a long-haul share computed against a defined distance
threshold.

**What this system does NOT know, and will say so rather than fabricate**:

- **We cannot directly measure unmet demand or financial profitability from the
  available public data.** No source here provides rejected bookings, denied
  boarding, flights that couldn't be scheduled, or unavailable slots — nor does
  any source provide renovation cost, revenue, or fee data. When asked about
  "unmet demand," the agent explains this limitation and offers Capacity Pressure
  as an evidence-based *proxy*, never a fabricated percentage.
- Official FAA/airport terminal or gate capacity — never available, always a proxy.
- Real-time congestion, delays, or queue length — not observed anywhere in this
  pipeline.
- Whether an airport's static reference figures still reflect current operations.

**Confidence** is derived from *how* a number was obtained, not from the score
value: `Medium` when flight activity comes from the static reference dataset,
`Low` when it comes from a live-but-roughly-scaled OpenSky snapshot,
`Insufficient data` when an airport is excluded outright. **`High` is never
returned** — every flight-activity source this project has is fundamentally
heuristic (a static reference table or a roughly-scaled live snapshot), so
claiming high confidence would misrepresent data quality that doesn't exist.
(Airport metadata itself — name, city, coordinates, directly from the live
OurAirports API — is the one thing in this system that *is* labeled `High`
confidence in `data_provenance`, since it's genuinely observed, not estimated.)

---

## 7. AI Usage

| Role | Details |
|---|---|
| **Intent detection** | Gemini reads the natural-language question and decides which tool(s) to call and with what parameters. |
| **Tool selection** | Gemini chooses among `get_airport_info`, `get_flight_stats_tool`, `compute_investment_score`, `rank_airports_in_region`, `compare_airports`. |
| **Conversation** | Gemini keeps one persistent chat session per conversation (`chats.create`), so follow-ups reuse prior context without re-fetching data unnecessarily. |
| **Explanation** | Gemini turns a structured tool result (score, components, confidence, assumptions, `data_provenance`) into plain English. |
| **What Gemini does NOT do** | Compute or adjust a score, invent a flight count or percentage, or claim data it wasn't given by a tool. The system prompt (`agent/orchestrator.py`) enumerates explicit MUST / MUST NOT rules covering exactly this boundary. |

| Deterministic backend | Details |
|---|---|
| **KPI calculation** | `scoring/engine.py::compute_score` — pure Python, no LLM. |
| **Normalization** | Fixed ceilings/caps per KPI (see §4), largest-remainder weight-percentage rounding. |
| **Scoring & ranking** | `compute_score`, sorted by `agent/tools.py`'s `rank_airports_in_region`/`compare_airports`. |
| **Validation** | `scoring.engine.normalize_weights` validates and renormalizes weight overrides; `agent/tools.py`'s `_weight_override_error` catches bad input before it reaches the scoring loop. |

---

## 8. Key Tradeoffs

| Decision | Choice | Alternative considered | Reason |
|---|---|---|---|
| Scoring engine | Deterministic Python | LLM-generated rankings | Reproducibility — identical inputs must always produce identical scores. |
| Static reference data | Used, clearly labeled `static_reference` | Pretend OpenSky's free tier still gives route data | Being honest about a static fallback beats fabricating a "live" data pull that doesn't exist. |
| Capacity proxy | 3-tier heuristic by airport type | Try to source real FAA slot data | No free public API provides it in scope for a one-day project; a labeled heuristic beats no signal at all. |
| Regional candidate set | Top-N largest airports (≤10) | Score every airport in the region | Avoids an unbounded number of sequential live API calls per region query; disclosed explicitly rather than silently limiting scope. |
| Growth KPI | Removed, replaced with Traffic Scale | Keep a "neutral estimate" growth KPI | The only growth data available was a single static per-airport guess with no real time series; scoring on it would misrepresent it as measured. |
| Confidence tiers | Medium/Low/Insufficient (never High) | Allow High for "good-looking" static data | No source here is a direct, high-coverage observation of flight activity — High would overstate data quality. |
| Frontend | React + FastAPI (primary), Streamlit (alternative) | Pick exactly one | Both are thin, both reuse the same agent/scoring code; keeping both cost little given how the project evolved. |
| Weight overrides | Optional per-call args, renormalized in the engine | Free-form natural-language reweighting handled by the LLM | Keeps reweighting deterministic and auditable instead of trusting LLM arithmetic. |

---

## 9. Limitations / Future Improvements

Not implemented, and not claimed to be implemented:

- **Historical flight trends** — no real YoY/growth data; the prior fabricated
  version was deliberately removed rather than kept.
- **Passenger demand or passenger counts** — this system only ever sees flight
  counts, never passenger volume.
- **Official airport terminal/gate capacity** — capacity is a 3-tier heuristic
  proxy, not FAA slot data.
- **Official FAA slot constraints** — not modeled at all.
- **Airport financial data** (fees, revenue) — not available from any source used.
- **Operating cost** — not available.
- **Incremental passenger forecasts** — would require a demand model this project
  doesn't build.
- **ROI / NPV modeling** — explicitly out of scope; this is a screening heuristic,
  not a financial model, and the terminology throughout this project is chosen to
  never imply otherwise.

What a production system would realistically add, in rough priority order:

1. Authenticated OpenSky access (or a paid aviation data provider) for real live
   route/destination data, removing the need for the static reference dataset.
2. A real historical dataset (e.g. BTS T-100 Domestic/International Segment Data,
   ingested offline) to support an honest growth KPI.
3. Runway/gate counts (OurAirports `runways.csv`) for a materially better capacity
   proxy than a three-tier size bucket.
4. If genuine financial modeling is ever in scope: renovation cost estimates,
   airport fee schedules, and passenger revenue data — a distinctly larger effort
   than this screening tool, requiring data sources outside what's public and free.
5. Scoring every airport in a region (not just the top-N) once live per-airport
   lookups are fast/cheap enough not to matter for chat-response latency.
