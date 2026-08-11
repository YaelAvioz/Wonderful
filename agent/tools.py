"""
Tool implementations exposed to the Gemini agent via function calling.

Each function has a docstring that Gemini uses as its tool description.
Type annotations define the parameter schema.
"""
from data.opensky_client import estimate_longhaul_ratio, get_flight_stats
from data.ourairports_client import get_airports_in_region, resolve_airport
from scoring.engine import AirportMetrics, InvestmentScore, compute_score, score_label


def _fetch_stats_and_longhaul(icao: str) -> tuple[dict, dict]:
    stats = get_flight_stats(icao, days=7)
    longhaul = estimate_longhaul_ratio(
        icao,
        stats.get("departures_raw", []),
        longhaul_pct_static=stats.get("longhaul_pct_static"),
    )
    return stats, longhaul


def _build_metrics_and_score(airport: dict, stats: dict, longhaul: dict) -> dict:
    """Shared helper: build AirportMetrics, run scoring, return result dict."""
    quality = longhaul["data_quality"] if stats["data_available"] else "none"
    metrics = AirportMetrics(
        icao=airport["icao"],
        iata=airport["iata"],
        name=airport["name"],
        city=airport["city"],
        airport_type=airport["type"],
        avg_daily_flights=stats["avg_daily_flights"],
        estimated_capacity=airport["estimated_capacity"],
        longhaul_ratio=longhaul["longhaul_ratio"],
        yoy_growth_pct=stats.get("yoy_growth_pct"),
    )
    score: InvestmentScore = compute_score(metrics, data_quality=quality)
    return {
        "airport": score.name,
        "city": score.city,
        "iata": score.iata,
        "icao": score.icao,
        "airport_type": score.airport_type,
        "investment_score": score.total_score,
        "label": score_label(score.total_score),
        "sub_scores": {
            "utilization": score.utilization_score,
            "longhaul": score.longhaul_score,
            "growth": score.growth_score,
        },
        "avg_daily_flights": score.avg_daily_flights,
        "estimated_capacity": score.estimated_capacity,
        "longhaul_ratio_pct": round(longhaul["longhaul_ratio"] * 100, 1),
        "longhaul_sample_size": longhaul["sample_size"],
        "data_quality": score.data_quality,
        "assumptions": score.assumptions,
    }


def get_airport_info(airport_identifier: str) -> dict:
    """
    Get basic information about a US airport.

    Args:
        airport_identifier: IATA code (e.g. 'BOS'), ICAO code (e.g. 'KBOS'),
                            or city/airport name (e.g. 'Boston', 'Logan').
    Returns:
        Airport metadata: name, city, state, type, estimated daily capacity.
        Returns an error key if the airport is not found.
    """
    info = resolve_airport(airport_identifier)
    if not info:
        return {
            "error": f"Airport '{airport_identifier}' not found. "
            "Try an IATA code (e.g. BOS), ICAO code (e.g. KBOS), or city name."
        }
    return info


def get_flight_stats_tool(airport_identifier: str) -> dict:
    """
    Get recent flight statistics for an airport from OpenSky Network (last 7 days).

    Args:
        airport_identifier: IATA or ICAO code, or city name.
    Returns:
        Total and average daily flights, departures, arrivals, long-haul ratio,
        and data quality indicators.
        Note: OpenSky anonymous tier may undercount by ~10–20%.
    """
    info = resolve_airport(airport_identifier)
    if not info:
        return {"error": f"Airport '{airport_identifier}' not found."}

    stats, longhaul = _fetch_stats_and_longhaul(info["icao"])

    return {
        "airport_name": info["name"],
        "city": info["city"],
        "iata": info["iata"],
        "icao": info["icao"],
        "total_flights_7d": stats["total_flights"],
        "avg_daily_flights": stats["avg_daily_flights"],
        "total_departures": stats["total_departures"],
        "total_arrivals": stats["total_arrivals"],
        "longhaul_ratio_pct": round(longhaul["longhaul_ratio"] * 100, 1),
        "longhaul_sample_size": longhaul["sample_size"],
        "data_quality": longhaul["data_quality"],
        "data_available": stats["data_available"],
        "note": "Data covers last 7 days. Anonymous OpenSky tier; may miss some flights.",
    }


def compute_investment_score(airport_identifier: str) -> dict:
    """
    Compute the deterministic investment opportunity score for an airport (0–100).

    Score = 0.45 × Utilization + 0.35 × Long-haul Ratio + 0.20 × Growth
    (Growth uses a neutral estimate when YoY data is unavailable.)

    Args:
        airport_identifier: IATA/ICAO code or city name.
    Returns:
        Investment score, label (Strong/Moderate/Weak), sub-scores, and assumptions.
    """
    info = resolve_airport(airport_identifier)
    if not info:
        return {"error": f"Airport '{airport_identifier}' not found."}

    stats, longhaul = _fetch_stats_and_longhaul(info["icao"])
    return _build_metrics_and_score(info, stats, longhaul)


def rank_airports_in_region(region: str) -> dict:
    """
    Rank all major airports in a US region by investment opportunity score.

    Args:
        region: Region name. Supported: New England, Pacific Northwest, California,
                Southeast, Midwest, South, Mountain, Alaska, Hawaii, Mid-Atlantic,
                Southwest. State names also work (e.g. 'Texas').
    Returns:
        Ranked list of airports with scores and key metrics.
    """
    airports = get_airports_in_region(region)
    if not airports:
        return {
            "error": f"No airports found for region '{region}'. "
            "Try: New England, California, Southeast, Midwest, Alaska, etc."
        }

    ranked = []
    for airport in airports:
        stats, longhaul = _fetch_stats_and_longhaul(airport["icao"])
        result = _build_metrics_and_score(airport, stats, longhaul)
        ranked.append(result)

    ranked.sort(key=lambda x: x["investment_score"], reverse=True)
    for i, r in enumerate(ranked):
        r["rank"] = i + 1

    return {
        "region": region,
        "airports_analyzed": len(ranked),
        "ranked_airports": ranked,
        "scoring_note": (
            "Capacity estimated from OurAirports type (large=600/day, medium=150/day, "
            "small=30/day). YoY growth unavailable; neutral estimate applied to all airports."
        ),
    }


def compare_airports(airport_identifiers: list[str]) -> dict:
    """
    Compare 2–5 airports side-by-side by investment metrics and score.

    Args:
        airport_identifiers: List of IATA/ICAO codes or city names.
    Returns:
        Side-by-side comparison sorted by investment score, with a top pick.
    """
    if len(airport_identifiers) < 2:
        return {"error": "Provide at least 2 airports to compare."}
    if len(airport_identifiers) > 5:
        return {"error": "Provide at most 5 airports to compare."}

    results = []
    errors = []
    for identifier in airport_identifiers:
        score_data = compute_investment_score(identifier)
        if "error" in score_data:
            errors.append(score_data["error"])
        else:
            results.append(score_data)

    results.sort(key=lambda x: x["investment_score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return {
        "comparison": results,
        "top_pick": results[0]["airport"] if results else None,
        "errors": errors if errors else None,
        "note": (
            "Rankings based on deterministic scoring. "
            "YoY growth uses a neutral estimate for all airports."
        ),
    }
