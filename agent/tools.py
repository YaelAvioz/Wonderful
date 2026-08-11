"""
Tool implementations exposed to the Gemini agent via function calling.

Each function has a docstring that Gemini uses as its tool description.
Type annotations define the parameter schema.

Architectural rule: every number in a tool's return value is produced by
scoring/engine.py or the data clients -- never invented here or by the LLM.
These functions only fetch data, run the deterministic scoring engine, and
shape the result into a structured dict for the LLM to explain.

Data provenance vocabulary (used consistently in every tool result's
`data_provenance` list, and in the README/architecture doc/system prompt):

  observed          Directly obtained from a live public API response.
  estimated         A heuristic value that is not directly observed (e.g. a
                     live aircraft count scaled by a rough multiplier).
  derived           Calculated from other values by this project's own code
                     (e.g. the score components -- ratios/weighted points).
  static_reference  Curated/static data used in place of a live pull because
                     no suitable free public API is available for it.
"""
import functools

from data.opensky_client import estimate_longhaul_ratio, get_flight_stats
from data.ourairports_client import (
    AirportDataUnavailable,
    get_airports_in_region,
    resolve_airport,
)
from scoring.engine import (
    DEFAULT_WEIGHTS,
    AirportMetrics,
    InvestmentScore,
    ScoreComponent,
    compute_score,
    normalize_weights,
    score_label,
)

DATA_SOURCE_LABELS = {
    "reference_estimate": (
        "Static reference dataset (order-of-magnitude estimate, not a live pull)"
    ),
    "live_snapshot": "OpenSky Network live snapshot (real-time, roughly scaled)",
    "none": "No flight data available",
}

# Maps a flight-activity data_source to the provenance vocabulary above.
FLIGHT_DATA_TYPE = {
    "reference_estimate": "static_reference",
    "live_snapshot": "estimated",
    "none": "none",
}


def _handle_data_errors(fn):
    """Turn an OurAirports fetch failure into a structured {"error": ...}
    result instead of letting it crash the whole chat turn."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AirportDataUnavailable as e:
            return {"error": f"Airport metadata is temporarily unavailable: {e}"}
    return wrapper


def _fetch_stats_and_longhaul(icao: str) -> tuple[dict, dict]:
    stats = get_flight_stats(icao, days=7)
    longhaul = estimate_longhaul_ratio(
        icao,
        stats.get("departures_raw", []),
        longhaul_pct_static=stats.get("longhaul_pct_static"),
    )
    return stats, longhaul


def _weights_from_args(
    capacity_pressure_weight: float | None,
    traffic_scale_weight: float | None,
    longhaul_share_weight: float | None,
) -> dict[str, float] | None:
    """Build a custom weight dict from optional per-component overrides.

    Returns None (use DEFAULT_WEIGHTS) if no override was given. Any
    combination of the three may be supplied; unspecified ones fall back to
    the default weight before renormalization in scoring/engine.py.
    """
    all_unset = (
        capacity_pressure_weight is None
        and traffic_scale_weight is None
        and longhaul_share_weight is None
    )
    if all_unset:
        return None
    def _or_default(value: float | None, key: str) -> float:
        return value if value is not None else DEFAULT_WEIGHTS[key]

    return {
        "capacity_pressure": _or_default(capacity_pressure_weight, "capacity_pressure"),
        "traffic_scale": _or_default(traffic_scale_weight, "traffic_scale"),
        "longhaul_share": _or_default(longhaul_share_weight, "longhaul_share"),
    }


def _weight_override_error(weights: dict[str, float] | None) -> dict | None:
    """Validate weight overrides up front; returns an {"error": ...} dict if
    invalid (e.g. all zero/negative), else None.

    Without this, an invalid override would only surface as a ValueError
    raised mid-loop inside compute_score -- which, in rank_airports_in_region
    or compare_airports, would discard every airport already scored in that
    call instead of returning a clean, single error message.
    """
    if weights is None:
        return None
    try:
        normalize_weights(weights)
    except ValueError as e:
        return {"error": str(e)}
    return None


def _component_dict(c: ScoreComponent) -> dict:
    return {
        "label": c.label,
        "points": c.points,
        "max_points": c.weight_pct,
        "value": c.raw_value,
        "tag": c.tag,
    }


def _provenance_entries(
    stats: dict, longhaul: dict, score: InvestmentScore
) -> list[dict]:
    """Build the data-provenance table for one scored airport.

    Every entry uses the vocabulary documented at the top of this file
    (observed / estimated / derived / static_reference) so the LLM -- and,
    through it, the user -- can see exactly where each number came from and
    how much to trust it, instead of everything reading as equally solid.
    """
    entries = [
        {
            "metric": "avg_daily_flights",
            "value": score.avg_daily_flights,
            "source": DATA_SOURCE_LABELS.get(
                stats["data_source"], stats["data_source"]
            ),
            "data_type": FLIGHT_DATA_TYPE.get(stats["data_source"], "estimated"),
            "confidence": score.confidence,
        },
        {
            "metric": "estimated_capacity_proxy",
            "value": score.estimated_capacity,
            "source": (
                "OurAirports airport-size classification (heuristic, NOT FAA data)"
            ),
            "data_type": "estimated",
            "confidence": "Medium",
        },
    ]
    if not score.sufficient_data:
        return entries

    longhaul_known = longhaul["longhaul_ratio"] is not None
    entries.append({
        "metric": "longhaul_ratio_pct",
        "value": (
            round(longhaul["longhaul_ratio"] * 100, 1) if longhaul_known else None
        ),
        "source": (
            "static reference dataset"
            if longhaul["data_quality"] == "reference_estimate"
            else "computed from live OpenSky route data" if longhaul_known
            else "unavailable"
        ),
        "data_type": (
            "static_reference"
            if longhaul["data_quality"] == "reference_estimate"
            else "derived" if longhaul_known
            else "none"
        ),
        "confidence": score.confidence if longhaul_known else "Insufficient data",
    })
    for key, component in score.components.items():
        entries.append({
            "metric": key,
            "value": component.points,
            "source": "derived (scoring/engine.py weighted calculation)",
            "data_type": "derived",
            "confidence": score.confidence,
        })
    entries.append({
        "metric": "investment_score",
        "value": score.total_score,
        "source": "derived (weighted sum of the components above)",
        "data_type": "derived",
        "confidence": score.confidence,
    })
    return entries


def _score_to_dict(stats: dict, longhaul: dict, score: InvestmentScore) -> dict:
    result = {
        "airport": score.name,
        "city": score.city,
        "iata": score.iata,
        "icao": score.icao,
        "airport_type": score.airport_type,
        "sufficient_data": score.sufficient_data,
        "avg_daily_flights": score.avg_daily_flights,
        "estimated_capacity_proxy": score.estimated_capacity,
        "data_sources": [
            "OurAirports (airport metadata)",
            DATA_SOURCE_LABELS.get(stats["data_source"], stats["data_source"]),
        ],
        "flight_data_window": stats.get("data_window"),
        "confidence": score.confidence,
        "limitations": score.limitations,
        # Per-metric value/source/data_type/confidence -- see the vocabulary
        # docstring at the top of this file. Lets the LLM (and the user)
        # distinguish live data from static reference data from heuristics
        # from derived calculations, instead of everything looking equally solid.
        "data_provenance": _provenance_entries(stats, longhaul, score),
    }

    if not score.sufficient_data:
        result["investment_score"] = None
        result["label"] = score_label(None)
        result["excluded"] = True
        result["exclusion_reason"] = score.exclusion_reason
        return result

    result.update({
        "investment_score": score.total_score,
        "label": score_label(score.total_score),
        "excluded": False,
        "components": {k: _component_dict(v) for k, v in score.components.items()},
        # Use the raw longhaul dict (preserves None when unknown), not the
        # component's normalized value, which defaults unknown to 0.0 for
        # scoring purposes -- reporting that 0.0 as a percentage here would
        # misrepresent "unknown" as a measured "0% long-haul".
        "longhaul_ratio_pct": (
            round(longhaul["longhaul_ratio"] * 100, 1)
            if longhaul["longhaul_ratio"] is not None else None
        ),
        "longhaul_sample_size": longhaul["sample_size"],
        "assumptions": score.assumptions,
    })
    return result


def _build_metrics_and_score(
    airport: dict, stats: dict, longhaul: dict, weights: dict[str, float] | None = None,
) -> dict:
    """Build AirportMetrics, run the deterministic scoring engine, return a result."""
    metrics = AirportMetrics(
        icao=airport["icao"],
        iata=airport["iata"],
        name=airport["name"],
        city=airport["city"],
        airport_type=airport["type"],
        avg_daily_flights=stats["avg_daily_flights"],
        estimated_capacity=airport["estimated_capacity"],
        longhaul_ratio=longhaul["longhaul_ratio"],
        longhaul_sample_size=longhaul["sample_size"],
        flight_data_source=stats["data_source"],
        longhaul_data_quality=longhaul["data_quality"],
    )
    score = compute_score(metrics, weights=weights)
    return _score_to_dict(stats, longhaul, score)


@_handle_data_errors
def get_airport_info(airport_identifier: str) -> dict:
    """
    Get basic information about a US airport.

    Args:
        airport_identifier: IATA code (e.g. 'BOS'), ICAO code (e.g. 'KBOS'),
                            or city/airport name (e.g. 'Boston', 'Logan').
    Returns:
        Airport metadata: name, city, state, type (observed, from the live
        OurAirports API), plus an estimated capacity PROXY (a heuristic
        lookup by airport-size type, not official FAA/gate data -- see
        data_provenance for the distinction). Returns an error key if the
        airport is not found or airport data is temporarily unavailable.
    """
    info = resolve_airport(airport_identifier)
    if not info:
        return {
            "error": f"Airport '{airport_identifier}' not found. "
            "Try an IATA code (e.g. BOS), ICAO code (e.g. KBOS), or city name."
        }
    return {
        **info,
        "data_provenance": [
            {
                "metric": "name/city/state/type/coordinates",
                "value": f"{info['name']}, {info['city']}",
                "source": "OurAirports (public API, fetched live)",
                "data_type": "observed",
                "confidence": "High",
            },
            {
                "metric": "estimated_capacity",
                "value": info["estimated_capacity"],
                "source": "OurAirports airport-size classification (heuristic lookup)",
                "data_type": "estimated",
                "confidence": "Medium",
            },
        ],
    }


@_handle_data_errors
def get_flight_stats_tool(airport_identifier: str) -> dict:
    """
    Get recent flight activity statistics for an airport.

    Args:
        airport_identifier: IATA or ICAO code, or city name.
    Returns:
        Observed flight activity (NOT a measure of true demand -- see
        capacity_pressure in compute_investment_score for the closest proxy
        this system can offer), long-haul share, and data source/quality info,
        including a data_provenance entry per metric (observed/estimated/
        derived/static_reference -- see the vocabulary docstring at the top
        of this file).
    """
    info = resolve_airport(airport_identifier)
    if not info:
        return {"error": f"Airport '{airport_identifier}' not found."}

    stats, longhaul = _fetch_stats_and_longhaul(info["icao"])
    longhaul_ratio = longhaul["longhaul_ratio"]

    return {
        "airport_name": info["name"],
        "city": info["city"],
        "iata": info["iata"],
        "icao": info["icao"],
        "avg_daily_flights": stats["avg_daily_flights"],
        "total_flights_7d_equivalent": stats["total_flights"],
        "longhaul_ratio_pct": (
            round(longhaul_ratio * 100, 1) if longhaul_ratio is not None else None
        ),
        "longhaul_sample_size": longhaul["sample_size"],
        "data_available": stats["data_available"],
        "data_source": DATA_SOURCE_LABELS.get(
            stats["data_source"], stats["data_source"]
        ),
        "data_type": FLIGHT_DATA_TYPE.get(stats["data_source"], "estimated"),
        "flight_data_window": stats.get("data_window"),
        "note": stats.get("note"),
    }


@_handle_data_errors
def compute_investment_score(
    airport_identifier: str,
    capacity_pressure_weight: float | None = None,
    traffic_scale_weight: float | None = None,
    longhaul_share_weight: float | None = None,
) -> dict:
    """
    Compute the deterministic Investment Screening Score for an airport (0-100).

    This is a traffic/capacity SCREENING heuristic, NOT a financial ROI
    estimate and NOT "Investment Opportunity Score" or a profitability
    prediction -- the underlying data has no cost, revenue, or fee information.

    Default score = 50% Capacity Pressure (observed activity / capacity proxy,
    NOT official utilization) + 30% Traffic Scale (absolute observed flight
    volume) + 20% Long-haul Share (share of flights >= 1,500 miles). Pass one
    or more of the *_weight args (they don't need to sum to 1; they're
    renormalized) to answer "what if" reweighting follow-up questions -- e.g.
    capacity_pressure_weight=0.5, longhaul_share_weight=0.4 to make long-haul
    roughly twice as important as the 20% default.

    Args:
        airport_identifier: IATA/ICAO code or city name.
        capacity_pressure_weight: Optional override for the capacity-pressure weight.
        traffic_scale_weight: Optional override for the traffic-scale weight.
        longhaul_share_weight: Optional override for the long-haul-share weight.
    Returns:
        Score, per-component point breakdown (out of each component's max),
        confidence, assumptions, limitations, data sources, and a
        data_provenance table. If data was insufficient (below the minimum
        flights/day threshold), investment_score is null and
        exclusion_reason explains why -- never a silently low score.
    """
    info = resolve_airport(airport_identifier)
    if not info:
        return {"error": f"Airport '{airport_identifier}' not found."}

    weights = _weights_from_args(
        capacity_pressure_weight, traffic_scale_weight, longhaul_share_weight
    )
    if (error := _weight_override_error(weights)) is not None:
        return error
    stats, longhaul = _fetch_stats_and_longhaul(info["icao"])
    return _build_metrics_and_score(info, stats, longhaul, weights=weights)


@_handle_data_errors
def rank_airports_in_region(
    region: str,
    capacity_pressure_weight: float | None = None,
    traffic_scale_weight: float | None = None,
    longhaul_share_weight: float | None = None,
) -> dict:
    """
    Rank major airports in a US region by Investment Screening Score.

    Args:
        region: Region name. Supported: New England, Pacific Northwest, California,
                Southeast, Midwest, South, Mountain, Alaska, Hawaii, Mid-Atlantic,
                Southwest. State names also work (e.g. 'Texas').
        capacity_pressure_weight: Optional override for the capacity-pressure weight
            (for "what if" reweighting follow-ups; renormalized with the others).
        traffic_scale_weight: Optional override for the traffic-scale weight.
        longhaul_share_weight: Optional override for the long-haul-share weight.
    Returns:
        Ranked list of airports with scores and component breakdowns, plus an
        `excluded` list for airports with insufficient flight data, and a
        `candidate_set_note` explaining that only the largest scheduled-service
        airports in the region are screened (see data/ourairports_client.py,
        MAX_AIRPORTS_PER_REGION), not every airport in it.
    """
    airports = get_airports_in_region(region)
    if not airports:
        return {
            "error": f"No airports found for region '{region}'. "
            "Try: New England, California, Southeast, Midwest, Alaska, etc."
        }

    weights = _weights_from_args(
        capacity_pressure_weight, traffic_scale_weight, longhaul_share_weight
    )
    if (error := _weight_override_error(weights)) is not None:
        return error

    ranked = []
    excluded = []
    for airport in airports:
        stats, longhaul = _fetch_stats_and_longhaul(airport["icao"])
        result = _build_metrics_and_score(airport, stats, longhaul, weights=weights)
        if result["sufficient_data"]:
            ranked.append(result)
        else:
            excluded.append({
                "airport": result["airport"],
                "reason": result["exclusion_reason"],
            })

    ranked.sort(key=lambda x: x["investment_score"], reverse=True)
    for i, r in enumerate(ranked):
        r["rank"] = i + 1

    return {
        "region": region,
        "airports_analyzed": len(ranked),
        "airports_excluded": len(excluded),
        "ranked_airports": ranked,
        "excluded": excluded,
        "weights_used": weights or DEFAULT_WEIGHTS,
        "candidate_set_note": (
            "For regional screening, we limit the candidate set to the largest "
            "scheduled-service airports available in the dataset (largest first "
            "by OurAirports type). This keeps the query responsive but may "
            "exclude smaller airports with scheduled service in this region."
        ),
    }


@_handle_data_errors
def compare_airports(
    airport_identifiers: list[str],
    capacity_pressure_weight: float | None = None,
    traffic_scale_weight: float | None = None,
    longhaul_share_weight: float | None = None,
) -> dict:
    """
    Compare 2-5 airports side-by-side by Investment Screening Score and its components.

    Every airport is scored with the exact same weights and methodology in
    a single call, so the comparison never mixes results computed under
    different assumptions.

    Args:
        airport_identifiers: List of IATA/ICAO codes or city names.
        capacity_pressure_weight: Optional override for the capacity-pressure weight.
        traffic_scale_weight: Optional override for the traffic-scale weight.
        longhaul_share_weight: Optional override for the long-haul-share weight.
    Returns:
        Side-by-side comparison sorted by score, with a top pick. Airports
        with insufficient data are returned in `errors` instead of being scored.
    """
    if len(airport_identifiers) < 2:
        return {"error": "Provide at least 2 airports to compare."}
    if len(airport_identifiers) > 5:
        return {"error": "Provide at most 5 airports to compare."}

    weights = _weights_from_args(
        capacity_pressure_weight, traffic_scale_weight, longhaul_share_weight
    )
    if (error := _weight_override_error(weights)) is not None:
        return error

    results = []
    errors = []
    for identifier in airport_identifiers:
        info = resolve_airport(identifier)
        if not info:
            errors.append(f"Airport '{identifier}' not found.")
            continue
        stats, longhaul = _fetch_stats_and_longhaul(info["icao"])
        result = _build_metrics_and_score(info, stats, longhaul, weights=weights)
        if result["sufficient_data"]:
            results.append(result)
        else:
            errors.append(result["exclusion_reason"])

    results.sort(key=lambda x: x["investment_score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return {
        "comparison": results,
        "top_pick": results[0]["airport"] if results else None,
        "errors": errors if errors else None,
        "weights_used": weights or DEFAULT_WEIGHTS,
    }
