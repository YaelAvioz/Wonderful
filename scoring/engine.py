"""
Deterministic Investment Screening Score.

This score is a traffic/capacity SCREENING HEURISTIC, not a financial ROI
calculation. The available public data (OurAirports metadata, OpenSky flight
activity) contains no renovation cost, revenue, fee, or ROI information, so
this engine never claims to estimate profitability -- only which airports
show traffic/capacity characteristics that may deserve further investment
analysis. Never call this an "Investment Opportunity Score", "Profitability
Score", "Expected ROI", or similar -- it is the "Investment Screening Score",
and that distinction is deliberate (see docs/architecture.md).

Investment Screening Score (0-100) = weighted sum of three KPIs, each
computed from data the project actually has:

  50% Capacity Pressure  -- observed flight activity / estimated capacity
                            PROXY (see CAPACITY_PRESSURE_CEILING). This is
                            NOT official airport slot/gate/terminal capacity
                            utilization, and it is NOT a measurement of
                            rejected or unscheduled ("unmet") demand -- both
                            would require data this project does not have.
  30% Traffic Scale       -- observed daily flights, normalized against a
                            fixed reference ceiling. Larger absolute traffic
                            means an expansion would affect more flights --
                            this is a traffic-scale signal, not a measurement
                            of passenger demand (no passenger data exists here).
  20% Long-haul Share     -- fraction of flights >= LONGHAUL_MILES. A proxy
                            for revenue-per-gate potential (long-haul routes
                            generally carry higher fees/concession spend),
                            not a measurement of actual revenue.

A prior version of this engine included a "Growth" KPI (YoY flight change).
It was removed: the only growth figures available were a hardcoded per-airport
lookup table, not a real time-series from a public API, so the KPI could not
be honestly computed. See docs/architecture.md for the full rationale.

Interpretation:
  70-100  Strong screening candidate
  40-70   Moderate screening candidate
   <40    Weak screening candidate
"""
from dataclasses import dataclass, field

# ── Centralized scoring configuration ───────────────────────────────────────

DEFAULT_WEIGHTS: dict[str, float] = {
    "capacity_pressure": 0.50,
    "traffic_scale": 0.30,
    "longhaul_share": 0.20,
}

LONGHAUL_MILES = 1500  # canonical definition; data/opensky_client.py imports this

# Capacity pressure ratio (avg_daily_flights / estimated_capacity) at or above
# this value is treated as maximum pressure (normalized = 1.0). Allowing the
# ratio to exceed 1.0 before capping preserves the distinction between an
# airport running near its proxy capacity (100%) and one running well past it
# (e.g. 150%), which is a stronger investment signal.
CAPACITY_PRESSURE_CEILING = 1.5

# Traffic scale is normalized against this fixed reference ceiling (roughly
# the busiest US airports' daily operations in our reference data) rather
# than the max of whatever set is being compared, so a single airport's score
# doesn't change depending on which other airports were queried alongside it.
TRAFFIC_SCALE_CEILING = 900

# Below this many observed daily flights, treat the airport as having
# insufficient data to score rather than producing a misleadingly confident
# ranking off a handful of observations.
#
# Why 10 (the upper end of the assignment's suggested 5-10 range): with the
# current data sources, a nonzero flight count is never actually below 10 --
# reference-dataset entries are all >=15/day (see data/static_stats.py), and
# the live-OpenSky-snapshot fallback multiplies a raw aircraft count by a
# 10x/20x scale factor, so a single stray detection already reads as 10+.
# That means this threshold has little effect on today's exact dataset, but
# it is an explicit, auditable floor rather than an implicit one, and it
# guards against the exact failure mode the assignment calls out (a lone
# observation producing a "confident" score) if the live-snapshot scaling is
# ever tuned down, or if a lower-volume live data source is added later.
MIN_FLIGHTS_FOR_SCORING = 10

# Limitations that apply to every score, regardless of airport or data
# quality -- these describe what this system fundamentally cannot measure.
GLOBAL_LIMITATIONS: list[str] = [
    "No official FAA/airport terminal or gate capacity data is available; "
    "capacity is estimated from an airport-size proxy, not measured.",
    "No direct measurement of rejected, diverted, or unscheduled demand exists "
    "in the available data; capacity pressure is a proxy, not an unmet-demand count.",
    "No renovation cost, passenger revenue, or fee data is available; this is a "
    "traffic/capacity screening score, not a financial ROI estimate.",
]


@dataclass
class AirportMetrics:
    icao: str
    iata: str
    name: str
    city: str
    airport_type: str              # large_airport / medium_airport / small_airport
    avg_daily_flights: float
    estimated_capacity: int
    longhaul_ratio: float | None   # 0.0-1.0, or None if unknown
    longhaul_sample_size: int      # routes the ratio was computed from (-1 = reference)
    flight_data_source: str        # "reference_estimate" | "live_snapshot" | "none"
    longhaul_data_quality: str     # "reference_estimate" | high/medium/low | "none"


@dataclass
class ScoreComponent:
    label: str
    weight_pct: int    # this component's share of the 100-point total
    raw_value: float    # underlying ratio/pct before capping, e.g. 0.83 = 83% pressure
    normalized: float   # 0.0-1.0 after capping against the KPI's ceiling
    points: float         # normalized * weight_pct -- e.g. 41.0 out of 50
    tag: str               # deterministic High/Moderate/Low label from fixed thresholds


@dataclass
class InvestmentScore:
    icao: str
    iata: str
    name: str
    city: str
    airport_type: str
    sufficient_data: bool
    total_score: float | None       # 0-100, or None when sufficient_data is False
    components: dict[str, ScoreComponent]
    confidence: str                  # "Medium" | "Low" | "Insufficient data"
    assumptions: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=lambda: list(GLOBAL_LIMITATIONS))
    exclusion_reason: str | None = None
    avg_daily_flights: float = 0.0
    estimated_capacity: int = 0


def _tag(normalized: float) -> str:
    """Deterministic qualitative label from a fixed threshold, not an LLM judgment."""
    if normalized >= 0.66:
        return "High"
    if normalized >= 0.33:
        return "Moderate"
    return "Low"


def normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """Validate and renormalize custom weights so they always sum to 1.0.

    Supports the "what if long-haul mattered twice as much" style of
    follow-up question: callers pass relative weights and this function
    rescales them, rather than the LLM inventing a new score by itself.

    Public (not prefixed with `_`) so agent/tools.py can validate weight
    overrides up front and return a clean {"error": ...} instead of letting
    a ValueError raised mid-loop (e.g. while ranking a region) discard
    every airport already scored in that call.
    """
    if not weights:
        return dict(DEFAULT_WEIGHTS)
    if set(weights) != set(DEFAULT_WEIGHTS):
        raise ValueError(f"weights must specify exactly: {sorted(DEFAULT_WEIGHTS)}")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("weights must sum to a positive number")
    return {k: v / total for k, v in weights.items()}


def _weight_percentages(weights: dict[str, float]) -> dict[str, int]:
    """Round each weight to a whole percent so the three always sum to 100.

    Plain independent rounding (e.g. three-way 1/3 splits each to 33) can
    sum to 99 or 101, which would make the displayed "X/Y points" breakdown
    look inconsistent. Largest-remainder rounding guarantees the max-points
    shown for each component always add up to exactly 100.
    """
    raw = {k: v * 100 for k, v in weights.items()}
    floors = {k: int(v) for k, v in raw.items()}
    remainder = 100 - sum(floors.values())
    by_fractional_part_desc = sorted(
        raw, key=lambda k: raw[k] - floors[k], reverse=True
    )
    for k in by_fractional_part_desc[:remainder]:
        floors[k] += 1
    return floors


def compute_score(
    metrics: AirportMetrics,
    weights: dict[str, float] | None = None,
) -> InvestmentScore:
    """Compute the deterministic Investment Screening Score for one airport.

    `weights` optionally overrides DEFAULT_WEIGHTS (e.g. to answer a
    follow-up like "reweight long-haul to 40%"); it is always renormalized
    to sum to 1.0 so the total score stays on a 0-100 scale.
    """
    w = normalize_weights(weights)
    assumptions: list[str] = []

    if metrics.flight_data_source == "none":
        exclusion_reason = (
            f"No flight activity data was available for {metrics.name} "
            f"({metrics.icao}), so no score was computed."
        )
    elif metrics.avg_daily_flights < MIN_FLIGHTS_FOR_SCORING:
        exclusion_reason = (
            f"Insufficient data for reliable scoring: only "
            f"{metrics.avg_daily_flights:g} observed flights/day for "
            f"{metrics.name} ({metrics.icao}), below the minimum threshold "
            f"of {MIN_FLIGHTS_FOR_SCORING} flights/day."
        )
    else:
        exclusion_reason = None

    if exclusion_reason is not None:
        return InvestmentScore(
            icao=metrics.icao, iata=metrics.iata, name=metrics.name, city=metrics.city,
            airport_type=metrics.airport_type,
            sufficient_data=False,
            total_score=None,
            components={},
            confidence="Insufficient data",
            assumptions=[],
            exclusion_reason=exclusion_reason,
            avg_daily_flights=metrics.avg_daily_flights,
            estimated_capacity=metrics.estimated_capacity,
        )

    # --- Capacity Pressure: observed activity vs. size-based capacity proxy ---
    if metrics.estimated_capacity > 0:
        pressure_ratio = metrics.avg_daily_flights / metrics.estimated_capacity
    else:
        pressure_ratio = 0.0
    pressure_norm = min(pressure_ratio / CAPACITY_PRESSURE_CEILING, 1.0)
    assumptions.append(
        "Capacity is an airport-size proxy (large/medium/small type), not official "
        "FAA/terminal/gate capacity; capacity pressure is that proxy, not a measured "
        "queue or rejected-demand figure."
    )

    # --- Traffic Scale: absolute observed traffic, fixed reference ceiling ---
    scale_norm = min(metrics.avg_daily_flights / TRAFFIC_SCALE_CEILING, 1.0)

    # --- Long-haul Share: fraction of flights beyond the long-haul threshold ---
    if metrics.longhaul_ratio is not None:
        longhaul_norm = metrics.longhaul_ratio
    else:
        longhaul_norm = 0.0
        assumptions.append(
            "No long-haul route data was available; treated as 0% long-haul."
        )

    if metrics.flight_data_source == "reference_estimate":
        assumptions.append(
            "Flight activity uses a static reference dataset (not a live API pull) "
            "because OpenSky's free tier no longer exposes historical route data "
            "without authentication."
        )
    elif metrics.flight_data_source == "live_snapshot":
        assumptions.append(
            "Flight activity is estimated from a live OpenSky aircraft snapshot scaled "
            "to a daily estimate; treat as a rough approximation."
        )

    weight_pcts = _weight_percentages(w)
    components = {
        "capacity_pressure": ScoreComponent(
            label="Capacity Pressure",
            weight_pct=weight_pcts["capacity_pressure"],
            raw_value=round(pressure_ratio, 3),
            normalized=round(pressure_norm, 3),
            points=round(pressure_norm * w["capacity_pressure"] * 100, 1),
            tag=_tag(pressure_norm),
        ),
        "traffic_scale": ScoreComponent(
            label="Traffic Scale",
            weight_pct=weight_pcts["traffic_scale"],
            raw_value=metrics.avg_daily_flights,
            normalized=round(scale_norm, 3),
            points=round(scale_norm * w["traffic_scale"] * 100, 1),
            tag=_tag(scale_norm),
        ),
        "longhaul_share": ScoreComponent(
            label="Long-haul Share",
            weight_pct=weight_pcts["longhaul_share"],
            raw_value=round(longhaul_norm, 3),
            normalized=round(longhaul_norm, 3),
            points=round(longhaul_norm * w["longhaul_share"] * 100, 1),
            tag=_tag(longhaul_norm),
        ),
    }
    total = round(sum(c.points for c in components.values()), 1)

    confidence = _derive_confidence(metrics)

    return InvestmentScore(
        icao=metrics.icao, iata=metrics.iata, name=metrics.name, city=metrics.city,
        airport_type=metrics.airport_type,
        sufficient_data=True,
        total_score=total,
        components=components,
        confidence=confidence,
        assumptions=assumptions,
        avg_daily_flights=metrics.avg_daily_flights,
        estimated_capacity=metrics.estimated_capacity,
    )


def _derive_confidence(metrics: AirportMetrics) -> str:
    """Confidence reflects how the numbers were obtained, not the score value.

    "High" is deliberately never returned here: every flight-activity source
    this project has is fundamentally heuristic -- a static reference dataset
    or a roughly-scaled live snapshot -- so claiming High confidence would
    misrepresent data quality that doesn't exist. If a genuinely live,
    high-coverage route data source were added (see docs/architecture.md,
    "Limitations / Future Improvements"), a real High tier could be added
    then, tied to that source rather than reused for the current ones.
    """
    if metrics.flight_data_source == "reference_estimate":
        return "Medium"
    return "Low"


def score_label(score: float | None) -> str:
    if score is None:
        return "Insufficient data"
    if score >= 70:
        return "Strong screening candidate"
    if score >= 40:
        return "Moderate screening candidate"
    return "Weak screening candidate"
