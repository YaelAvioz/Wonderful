"""
Flight activity client.

Primary source : reference dataset of estimated flight activity (data/static_stats.py)
Fallback       : OpenSky Network live states API (anonymous, no auth needed)

Note: The OpenSky historical flights API (/flights/departure, /flights/arrival)
now requires authentication for all users, so it cannot be used as a free,
no-auth public API for this project. We therefore use:
  1. A static reference lookup for known major airports (data/static_stats.py) --
     NOT a live pull; see that module's docstring for why.
  2. A live aircraft snapshot from OpenSky's /states/all endpoint for airports
     not in the reference table -- a real public API call, but only a
     point-in-time count, scaled into a rough daily estimate.
"""
import time

import httpx

from data.ourairports_client import haversine_miles, resolve_airport
from data.static_stats import AIRPORT_STATS
from scoring.engine import LONGHAUL_MILES

OPENSKY_BASE = "https://opensky-network.org/api"
CACHE_TTL = 300  # seconds
_cache: dict[str, tuple[object, float]] = {}


def _cached_get(url: str, params: dict) -> object | None:
    key = url + str(sorted(params.items()))
    now = time.time()
    if key in _cache:
        data, ts = _cache[key]
        if now - ts < CACHE_TTL:
            return data
    try:
        r = httpx.get(url, params=params, timeout=15)
        if r.status_code == 200:
            data = r.json()
            _cache[key] = (data, now)
            return data
        return None
    except (httpx.HTTPError, ValueError):
        # ValueError covers r.json() raising json.JSONDecodeError on a
        # malformed/empty 200 response (e.g. a rate-limit HTML page).
        return None


def _live_aircraft_count(lat: float, lon: float, radius_deg: float = 0.2) -> int:
    """Count live ADS-B aircraft in a bounding box around airport coordinates."""
    data = _cached_get(
        f"{OPENSKY_BASE}/states/all",
        {
            "lamin": lat - radius_deg,
            "lomin": lon - radius_deg,
            "lamax": lat + radius_deg,
            "lomax": lon + radius_deg,
        },
    )
    if data and isinstance(data, dict) and data.get("states"):
        return len(data["states"])
    return 0


def get_flight_stats(icao: str, days: int = 7) -> dict:
    """
    Return flight activity statistics for an airport.

    Uses the static reference dataset for known major airports.
    Falls back to a live OpenSky aircraft snapshot for unknown airports.

    `data_source` values and what they mean:
      'reference_estimate' -- static, hand-curated reference table (not live; see
                               data/static_stats.py for why no live source exists).
      'live_snapshot'      -- live ADS-B aircraft count from OpenSky, scaled to a
                               rough daily estimate. Real API call, rough number.
      'none'                -- no data available for this airport.
    """
    icao = icao.upper()

    # ── Primary: static reference lookup ──────────────────────────────────
    if icao in AIRPORT_STATS:
        s = AIRPORT_STATS[icao]
        avg_daily = s["avg_daily_flights"]
        return {
            "icao": icao,
            "avg_daily_flights": float(avg_daily),
            "total_flights": avg_daily * days,
            "total_departures": avg_daily // 2,
            "total_arrivals": avg_daily // 2,
            "days_sampled": days,
            "data_available": True,
            "data_source": "reference_estimate",
            "data_window": "static reference dataset (not date-bounded)",
            "departures_raw": [],  # no raw routes; longhaul from reference table
            "longhaul_pct_static": s.get("longhaul_pct", 0.0),
            "note": (
                "Figures from a hand-curated reference dataset (order-of-magnitude "
                "estimates), not a live API pull. See data/static_stats.py."
            ),
        }

    # ── Fallback: OpenSky live states around airport ──────────────────────
    airport = resolve_airport(icao)
    if airport:
        count = _live_aircraft_count(airport["latitude"], airport["longitude"])
        # Very rough estimate: visible aircraft at a moment x ops-per-visible factor
        scale = 20 if airport["type"] == "large_airport" else 10
        estimated_daily = count * scale
        return {
            "icao": icao,
            "avg_daily_flights": float(estimated_daily),
            "total_flights": estimated_daily * days,
            "total_departures": estimated_daily // 2,
            "total_arrivals": estimated_daily // 2,
            "days_sampled": days,
            "data_available": estimated_daily > 0,
            "data_source": "live_snapshot",
            "data_window": "live snapshot at request time (single point-in-time count)",
            "departures_raw": [],
            "longhaul_pct_static": None,
            "note": (
                f"Live OpenSky aircraft snapshot ({count} visible) scaled to a daily "
                "estimate. Treat as a rough approximation only."
            ),
        }

    return {
        "icao": icao,
        "avg_daily_flights": 0.0,
        "total_flights": 0,
        "total_departures": 0,
        "total_arrivals": 0,
        "days_sampled": days,
        "data_available": False,
        "data_source": "none",
        "data_window": None,
        "departures_raw": [],
        "longhaul_pct_static": None,
        "note": "No flight data found for this airport.",
    }


def estimate_longhaul_ratio(
    icao: str, departures: list, longhaul_pct_static: float | None = None
) -> dict:
    """
    Return long-haul ratio for an airport.

    Uses the static reference percentage when available.
    Falls back to computing from OpenSky departure routes (requires departures_raw,
    which is only populated when authenticated OpenSky route data is supplied).
    """
    icao = icao.upper()

    # ── Primary: static reference lookup ──────────────────────────────────
    if longhaul_pct_static is not None:
        return {
            "longhaul_ratio": longhaul_pct_static,
            "sample_size": -1,  # -1 = from reference table, not counted from routes
            "data_quality": "reference_estimate",
            "note": "Long-haul ratio from the reference dataset, not live routes.",
        }

    # ── Fallback: haversine from OpenSky departure routes ─────────────────
    if not departures:
        return {"longhaul_ratio": None, "sample_size": 0, "data_quality": "none"}

    source = resolve_airport(icao)
    if not source:
        return {"longhaul_ratio": None, "sample_size": 0, "data_quality": "low"}

    resolved = 0
    longhaul = 0
    for flight in departures:
        dest_icao = flight.get("estArrivalAirport")
        if not dest_icao:
            continue
        dest = resolve_airport(dest_icao)
        if not dest:
            continue
        dist = haversine_miles(
            source["latitude"], source["longitude"],
            dest["latitude"], dest["longitude"],
        )
        resolved += 1
        if dist >= LONGHAUL_MILES:
            longhaul += 1

    if resolved == 0:
        return {"longhaul_ratio": None, "sample_size": 0, "data_quality": "low"}

    quality = "high" if resolved >= 50 else "medium" if resolved >= 10 else "low"
    return {
        "longhaul_ratio": round(longhaul / resolved, 3),
        "longhaul_count": longhaul,
        "sample_size": resolved,
        "data_quality": quality,
    }
