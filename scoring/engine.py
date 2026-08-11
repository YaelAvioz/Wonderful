"""
Deterministic investment scoring engine.

Investment Score (0–100) = weighted sum of three normalized KPIs:

  0.45 × Utilization Rate   — avg daily flights / estimated capacity
  0.35 × Long-haul Ratio    — fraction of departures > 1,500 miles (revenue proxy)
  0.20 × Growth Score       — YoY flight growth (neutral estimate when unavailable)

Higher score → stronger investment opportunity for terminal/runway expansion.

Interpretation:
  70–100  Strong candidate
  40–70   Moderate candidate
   <40    Weak candidate
"""
from dataclasses import dataclass, field

WEIGHTS = {
    "utilization": 0.45,
    "longhaul": 0.35,
    "growth": 0.20,
}

# YoY growth normalization: 0% growth → 0.0, ≥20% growth → 1.0
GROWTH_SATURATION_PCT = 20.0

# Neutral growth score used when YoY data is unavailable
GROWTH_NEUTRAL = 0.3


@dataclass
class AirportMetrics:
    icao: str
    iata: str
    name: str
    city: str
    airport_type: str            # large_airport / medium_airport / small_airport
    avg_daily_flights: float
    estimated_capacity: int
    longhaul_ratio: float        # 0.0–1.0
    yoy_growth_pct: float | None  # None = unknown


@dataclass
class InvestmentScore:
    icao: str
    iata: str
    name: str
    city: str
    airport_type: str
    total_score: float           # 0–100
    utilization_score: float     # 0–1
    longhaul_score: float        # 0–1
    growth_score: float          # 0–1
    avg_daily_flights: float
    estimated_capacity: int
    data_quality: str            # high / medium / low / none
    assumptions: list[str] = field(default_factory=list)


def compute_score(metrics: AirportMetrics, data_quality: str = "medium") -> InvestmentScore:
    assumptions: list[str] = []

    # --- Utilization: how congested is the airport? ---
    if metrics.estimated_capacity > 0 and metrics.avg_daily_flights > 0:
        utilization = min(metrics.avg_daily_flights / metrics.estimated_capacity, 1.0)
    else:
        utilization = 0.0
        assumptions.append(
            "No flight data from OpenSky; utilization set to 0. "
            "Airport may have very low traffic or limited transponder coverage."
        )

    # --- Long-haul: revenue potential proxy ---
    longhaul = metrics.longhaul_ratio  # already 0–1

    # --- Growth: YoY trend ---
    if metrics.yoy_growth_pct is not None:
        growth = min(max(metrics.yoy_growth_pct / GROWTH_SATURATION_PCT, 0.0), 1.0)
    else:
        growth = GROWTH_NEUTRAL
        assumptions.append(
            f"YoY growth unavailable (OpenSky provides only ~7 days of history). "
            f"Neutral estimate of {GROWTH_NEUTRAL} used for growth score."
        )

    total = (
        WEIGHTS["utilization"] * utilization
        + WEIGHTS["longhaul"] * longhaul
        + WEIGHTS["growth"] * growth
    ) * 100

    return InvestmentScore(
        icao=metrics.icao,
        iata=metrics.iata,
        name=metrics.name,
        city=metrics.city,
        airport_type=metrics.airport_type,
        total_score=round(total, 1),
        utilization_score=round(utilization, 3),
        longhaul_score=round(longhaul, 3),
        growth_score=round(growth, 3),
        avg_daily_flights=metrics.avg_daily_flights,
        estimated_capacity=metrics.estimated_capacity,
        data_quality=data_quality,
        assumptions=assumptions,
    )


def score_label(score: float) -> str:
    if score >= 70:
        return "Strong candidate"
    if score >= 40:
        return "Moderate candidate"
    return "Weak candidate"
