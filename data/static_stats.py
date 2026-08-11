"""
Reference flight-activity dataset for major US airports.

This is a small, hand-curated table of order-of-magnitude estimates, NOT a
live API pull. It exists because OpenSky Network's free/anonymous tier no
longer exposes historical departure/route data (the endpoints that would give
real flight counts and destinations now require an authenticated account),
so there is no free public API that returns this information live.

Treat these numbers as directional reference estimates for demo purposes,
not authoritative or officially sourced figures. Airports not in this table
fall back to a live OpenSky aircraft-position snapshot instead (see
data/opensky_client.py), which is a real API call but a much rougher signal.

avg_daily_flights : approximate average daily operations (arrivals + departures)
longhaul_pct      : approximate fraction of departures to destinations
                     >= LONGHAUL_MILES away (0-1)

Earlier versions of this table also included a "YoY growth %" figure. It was
removed because it had no real underlying time-series source -- it was a
single static guess per airport, not a measured trend -- and using it in the
investment score would have misrepresented a fabricated number as real
year-over-year growth data. See docs/architecture.md for the full rationale.
"""

AIRPORT_STATS: dict[str, dict] = {
    # ── Major hubs ────────────────────────────────────────────────────────
    "KATL": {"avg_daily_flights": 900, "longhaul_pct": 0.25},
    "KLAX": {"avg_daily_flights": 700, "longhaul_pct": 0.45},
    "KORD": {"avg_daily_flights": 800, "longhaul_pct": 0.30},
    "KDFW": {"avg_daily_flights": 750, "longhaul_pct": 0.35},
    "KDEN": {"avg_daily_flights": 600, "longhaul_pct": 0.30},
    "KJFK": {"avg_daily_flights": 450, "longhaul_pct": 0.60},
    "KSFO": {"avg_daily_flights": 500, "longhaul_pct": 0.50},
    "KSEA": {"avg_daily_flights": 450, "longhaul_pct": 0.35},
    "KLAS": {"avg_daily_flights": 450, "longhaul_pct": 0.25},
    "KMCO": {"avg_daily_flights": 550, "longhaul_pct": 0.20},
    "KCLT": {"avg_daily_flights": 650, "longhaul_pct": 0.25},
    "KMIA": {"avg_daily_flights": 500, "longhaul_pct": 0.55},
    "KEWR": {"avg_daily_flights": 400, "longhaul_pct": 0.45},
    "KMSP": {"avg_daily_flights": 450, "longhaul_pct": 0.25},
    "KBOS": {"avg_daily_flights": 420, "longhaul_pct": 0.25},
    "KPHX": {"avg_daily_flights": 550, "longhaul_pct": 0.30},
    "KIAH": {"avg_daily_flights": 500, "longhaul_pct": 0.40},
    "KFLL": {"avg_daily_flights": 350, "longhaul_pct": 0.25},
    "KBWI": {"avg_daily_flights": 300, "longhaul_pct": 0.20},
    "KSLC": {"avg_daily_flights": 400, "longhaul_pct": 0.30},
    "KMDW": {"avg_daily_flights": 280, "longhaul_pct": 0.15},
    "KDCA": {"avg_daily_flights": 280, "longhaul_pct": 0.10},
    "KDTW": {"avg_daily_flights": 380, "longhaul_pct": 0.30},
    "KSAN": {"avg_daily_flights": 300, "longhaul_pct": 0.25},
    "KPDX": {"avg_daily_flights": 280, "longhaul_pct": 0.25},
    "KIAD": {"avg_daily_flights": 350, "longhaul_pct": 0.40},
    "KMSY": {"avg_daily_flights": 200, "longhaul_pct": 0.20},
    "KSTL": {"avg_daily_flights": 250, "longhaul_pct": 0.20},
    "KBNA": {"avg_daily_flights": 280, "longhaul_pct": 0.20},
    "KRDU": {"avg_daily_flights": 280, "longhaul_pct": 0.20},
    "KSMF": {"avg_daily_flights": 200, "longhaul_pct": 0.20},
    "KPIT": {"avg_daily_flights": 180, "longhaul_pct": 0.20},
    "KCLE": {"avg_daily_flights": 200, "longhaul_pct": 0.20},
    "KIND": {"avg_daily_flights": 180, "longhaul_pct": 0.15},
    "KMKE": {"avg_daily_flights": 180, "longhaul_pct": 0.15},
    "KBUF": {"avg_daily_flights": 120, "longhaul_pct": 0.15},
    "KAUS": {"avg_daily_flights": 320, "longhaul_pct": 0.25},
    "KHOU": {"avg_daily_flights": 220, "longhaul_pct": 0.20},
    "KSAT": {"avg_daily_flights": 200, "longhaul_pct": 0.20},
    "KTPA": {"avg_daily_flights": 280, "longhaul_pct": 0.20},
    "KMEM": {"avg_daily_flights": 220, "longhaul_pct": 0.20},
    "KOMA": {"avg_daily_flights": 120, "longhaul_pct": 0.15},
    "KPHL": {"avg_daily_flights": 400, "longhaul_pct": 0.35},

    # ── New England ───────────────────────────────────────────────────────
    "KBDL": {"avg_daily_flights": 80,  "longhaul_pct": 0.15},
    "KPVD": {"avg_daily_flights": 60,  "longhaul_pct": 0.15},
    "KMHT": {"avg_daily_flights": 30,  "longhaul_pct": 0.10},
    "KBTV": {"avg_daily_flights": 20,  "longhaul_pct": 0.05},
    "KPWM": {"avg_daily_flights": 25,  "longhaul_pct": 0.05},
    "KORH": {"avg_daily_flights": 15,  "longhaul_pct": 0.05},

    # ── California ────────────────────────────────────────────────────────
    "KSJC": {"avg_daily_flights": 220, "longhaul_pct": 0.20},
    "KOAK": {"avg_daily_flights": 180, "longhaul_pct": 0.20},
    "KSNA": {"avg_daily_flights": 160, "longhaul_pct": 0.25},
    "KBUR": {"avg_daily_flights": 120, "longhaul_pct": 0.15},
    "KLGB": {"avg_daily_flights": 60,  "longhaul_pct": 0.10},
    "KFAT": {"avg_daily_flights": 80,  "longhaul_pct": 0.10},
    "KSBA": {"avg_daily_flights": 60,  "longhaul_pct": 0.10},
    "KRNO": {"avg_daily_flights": 120, "longhaul_pct": 0.20},
    "KPSP": {"avg_daily_flights": 60,  "longhaul_pct": 0.15},

    # ── Alaska ────────────────────────────────────────────────────────────
    "PANC": {"avg_daily_flights": 100, "longhaul_pct": 0.70},
    "PAFA": {"avg_daily_flights": 30,  "longhaul_pct": 0.60},
    "PAJN": {"avg_daily_flights": 25,  "longhaul_pct": 0.55},
    "PAKN": {"avg_daily_flights": 15,  "longhaul_pct": 0.50},
    "PABE": {"avg_daily_flights": 15,  "longhaul_pct": 0.05},

    # ── Hawaii ────────────────────────────────────────────────────────────
    "PHNL": {"avg_daily_flights": 200, "longhaul_pct": 0.80},
    "PHOG": {"avg_daily_flights": 80,  "longhaul_pct": 0.75},
    "PHKO": {"avg_daily_flights": 50,  "longhaul_pct": 0.70},
    "PHLI": {"avg_daily_flights": 40,  "longhaul_pct": 0.70},
}
