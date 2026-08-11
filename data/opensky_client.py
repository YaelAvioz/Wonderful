"""
Flight statistics client.

Primary source : pre-aggregated BTS T-100 statistics (data/static_stats.py)
Fallback       : OpenSky Network live states API (anonymous, no auth needed)

Note: The OpenSky historical flights API (/flights/departure, /flights/arrival)
now requires authentication for all users. We therefore use:
  1. Static BTS-derived lookup for known major airports (preferred).
  2. Live aircraft count from /states/all for unknown airports (snapshot only).
"""
import time

import httpx

from data.ourairports_client import haversine_miles, resolve_airport
from data.static_stats import AIRPORT_STATS

OPENSKY_BASE = "https://opensky-network.org/api"
LONGHAUL_MILES = 1500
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
    except Exception:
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
    Return flight statistics for an airport.

    Uses pre-aggregated BTS statistics for known airports.
    Falls back to OpenSky live aircraft snapshot for unknown airports.

    Data quality flags:
      'bts_aggregated' — from BTS T-100 national statistics (annual average)
      'live_snapshot'  — live ADS-B count × scaling factor (rough estimate)
      'none'           — no data available
    """
    icao = icao.upper()

    # ── Primary: BTS static lookup ────────────────────────────────────────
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
            "data_source": "bts_aggregated",
            "departures_raw": [],  # no raw routes; longhaul from static table
            "longhaul_pct_static": s.get("longhaul_pct", 0.0),
            "yoy_growth_pct": s.get("yoy_growth_pct"),
            "note": "Figures from BTS T-100 national statistics (annual average). Not real-time.",
        }

    # ── Fallback: OpenSky live states around airport ──────────────────────
    airport = resolve_airport(icao)
    if airport:
        count = _live_aircraft_count(airport["latitude"], airport["longitude"])
        # Very rough estimate: visible aircraft at a moment × ops-per-visible factor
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
            "departures_raw": [],
            "longhaul_pct_static": None,
            "yoy_growth_pct": None,
            "note": (
                f"Live aircraft snapshot ({count} visible) scaled to daily estimate. "
                "Treat as rough approximation only."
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
        "departures_raw": [],
        "longhaul_pct_static": None,
        "yoy_growth_pct": None,
        "note": "No flight data found for this airport.",
    }


def estimate_longhaul_ratio(icao: str, departures: list, longhaul_pct_static: float | None = None) -> dict:
    """
    Return long-haul ratio for an airport.

    Uses static BTS-derived percentage when available.
    Falls back to computing from OpenSky departure routes (requires departures_raw).
    """
    icao = icao.upper()

    # ── Primary: static lookup ────────────────────────────────────────────
    if longhaul_pct_static is not None:
        return {
            "longhaul_ratio": longhaul_pct_static,
            "sample_size": -1,  # -1 = from table, not counted
            "data_quality": "bts_aggregated",
            "note": "Long-haul ratio from BTS T-100 route statistics.",
        }

    # ── Fallback: haversine from OpenSky departure routes ─────────────────
    if not departures:
        return {"longhaul_ratio": 0.0, "sample_size": 0, "data_quality": "none"}

    source = resolve_airport(icao)
    if not source:
        return {"longhaul_ratio": 0.0, "sample_size": 0, "data_quality": "low"}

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
        return {"longhaul_ratio": 0.0, "sample_size": 0, "data_quality": "low"}

    quality = "high" if resolved >= 50 else "medium" if resolved >= 10 else "low"
    return {
        "longhaul_ratio": round(longhaul / resolved, 3),
        "longhaul_count": longhaul,
        "sample_size": resolved,
        "data_quality": quality,
    }
