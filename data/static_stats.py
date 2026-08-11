"""
Pre-aggregated flight statistics for major US airports.

Source: BTS T-100 Domestic/International Segment Data (public domain).
        Figures represent approximate annual averages; individual days vary.

avg_daily_flights : estimated average daily operations (arrivals + departures)
longhaul_pct      : fraction of departures to destinations > 1,500 miles (0–1)
yoy_growth_pct    : approximate recent YoY growth %; None when unavailable

These are used as primary data when the OpenSky API is unavailable or
returns no results (the anonymous tier no longer allows historical queries).
"""

AIRPORT_STATS: dict[str, dict] = {
    # ── Major hubs ────────────────────────────────────────────────────────
    "KATL": {"avg_daily_flights": 900, "longhaul_pct": 0.25, "yoy_growth_pct": 4.0},
    "KLAX": {"avg_daily_flights": 700, "longhaul_pct": 0.45, "yoy_growth_pct": 3.5},
    "KORD": {"avg_daily_flights": 800, "longhaul_pct": 0.30, "yoy_growth_pct": 2.5},
    "KDFW": {"avg_daily_flights": 750, "longhaul_pct": 0.35, "yoy_growth_pct": 4.0},
    "KDEN": {"avg_daily_flights": 600, "longhaul_pct": 0.30, "yoy_growth_pct": 5.0},
    "KJFK": {"avg_daily_flights": 450, "longhaul_pct": 0.60, "yoy_growth_pct": 3.0},
    "KSFO": {"avg_daily_flights": 500, "longhaul_pct": 0.50, "yoy_growth_pct": 3.0},
    "KSEA": {"avg_daily_flights": 450, "longhaul_pct": 0.35, "yoy_growth_pct": 4.5},
    "KLAS": {"avg_daily_flights": 450, "longhaul_pct": 0.25, "yoy_growth_pct": 4.0},
    "KMCO": {"avg_daily_flights": 550, "longhaul_pct": 0.20, "yoy_growth_pct": 5.5},
    "KCLT": {"avg_daily_flights": 650, "longhaul_pct": 0.25, "yoy_growth_pct": 3.5},
    "KMIA": {"avg_daily_flights": 500, "longhaul_pct": 0.55, "yoy_growth_pct": 4.0},
    "KEWR": {"avg_daily_flights": 400, "longhaul_pct": 0.45, "yoy_growth_pct": 2.5},
    "KMSP": {"avg_daily_flights": 450, "longhaul_pct": 0.25, "yoy_growth_pct": 3.0},
    "KBOS": {"avg_daily_flights": 420, "longhaul_pct": 0.25, "yoy_growth_pct": 3.5},
    "KPHX": {"avg_daily_flights": 550, "longhaul_pct": 0.30, "yoy_growth_pct": 4.5},
    "KIAH": {"avg_daily_flights": 500, "longhaul_pct": 0.40, "yoy_growth_pct": 3.5},
    "KFLL": {"avg_daily_flights": 350, "longhaul_pct": 0.25, "yoy_growth_pct": 5.0},
    "KBWI": {"avg_daily_flights": 300, "longhaul_pct": 0.20, "yoy_growth_pct": 3.0},
    "KSLC": {"avg_daily_flights": 400, "longhaul_pct": 0.30, "yoy_growth_pct": 4.0},
    "KMDW": {"avg_daily_flights": 280, "longhaul_pct": 0.15, "yoy_growth_pct": 2.5},
    "KDCA": {"avg_daily_flights": 280, "longhaul_pct": 0.10, "yoy_growth_pct": 2.0},
    "KDTW": {"avg_daily_flights": 380, "longhaul_pct": 0.30, "yoy_growth_pct": 3.0},
    "KSAN": {"avg_daily_flights": 300, "longhaul_pct": 0.25, "yoy_growth_pct": 3.5},
    "KPDX": {"avg_daily_flights": 280, "longhaul_pct": 0.25, "yoy_growth_pct": 3.5},
    "KIAD": {"avg_daily_flights": 350, "longhaul_pct": 0.40, "yoy_growth_pct": 3.0},
    "KMSY": {"avg_daily_flights": 200, "longhaul_pct": 0.20, "yoy_growth_pct": 4.0},
    "KSTL": {"avg_daily_flights": 250, "longhaul_pct": 0.20, "yoy_growth_pct": 2.0},
    "KBNA": {"avg_daily_flights": 280, "longhaul_pct": 0.20, "yoy_growth_pct": 6.0},
    "KRDU": {"avg_daily_flights": 280, "longhaul_pct": 0.20, "yoy_growth_pct": 5.0},
    "KSMF": {"avg_daily_flights": 200, "longhaul_pct": 0.20, "yoy_growth_pct": 3.5},
    "KPIT": {"avg_daily_flights": 180, "longhaul_pct": 0.20, "yoy_growth_pct": 3.0},
    "KCLE": {"avg_daily_flights": 200, "longhaul_pct": 0.20, "yoy_growth_pct": 2.5},
    "KIND": {"avg_daily_flights": 180, "longhaul_pct": 0.15, "yoy_growth_pct": 3.0},
    "KMKE": {"avg_daily_flights": 180, "longhaul_pct": 0.15, "yoy_growth_pct": 3.0},
    "KBUF": {"avg_daily_flights": 120, "longhaul_pct": 0.15, "yoy_growth_pct": 2.5},
    "KAUS": {"avg_daily_flights": 320, "longhaul_pct": 0.25, "yoy_growth_pct": 7.0},
    "KHOU": {"avg_daily_flights": 220, "longhaul_pct": 0.20, "yoy_growth_pct": 3.5},
    "KSAT": {"avg_daily_flights": 200, "longhaul_pct": 0.20, "yoy_growth_pct": 4.0},
    "KTPA": {"avg_daily_flights": 280, "longhaul_pct": 0.20, "yoy_growth_pct": 5.0},
    "KMEM": {"avg_daily_flights": 220, "longhaul_pct": 0.20, "yoy_growth_pct": 2.5},
    "KOMA": {"avg_daily_flights": 120, "longhaul_pct": 0.15, "yoy_growth_pct": 3.0},
    "KPHL": {"avg_daily_flights": 400, "longhaul_pct": 0.35, "yoy_growth_pct": 2.5},

    # ── New England ───────────────────────────────────────────────────────
    "KBDL": {"avg_daily_flights": 80,  "longhaul_pct": 0.15, "yoy_growth_pct": 2.0},
    "KPVD": {"avg_daily_flights": 60,  "longhaul_pct": 0.15, "yoy_growth_pct": 2.5},
    "KMHT": {"avg_daily_flights": 30,  "longhaul_pct": 0.10, "yoy_growth_pct": 1.5},
    "KBTV": {"avg_daily_flights": 20,  "longhaul_pct": 0.05, "yoy_growth_pct": 3.0},
    "KPWM": {"avg_daily_flights": 25,  "longhaul_pct": 0.05, "yoy_growth_pct": 3.5},
    "KORH": {"avg_daily_flights": 15,  "longhaul_pct": 0.05, "yoy_growth_pct": 1.0},

    # ── California ────────────────────────────────────────────────────────
    "KSJC": {"avg_daily_flights": 220, "longhaul_pct": 0.20, "yoy_growth_pct": 4.0},
    "KOAK": {"avg_daily_flights": 180, "longhaul_pct": 0.20, "yoy_growth_pct": 3.0},
    "KSNA": {"avg_daily_flights": 160, "longhaul_pct": 0.25, "yoy_growth_pct": 4.5},
    "KBUR": {"avg_daily_flights": 120, "longhaul_pct": 0.15, "yoy_growth_pct": 3.5},
    "KLGB": {"avg_daily_flights": 60,  "longhaul_pct": 0.10, "yoy_growth_pct": 2.0},
    "KFAT": {"avg_daily_flights": 80,  "longhaul_pct": 0.10, "yoy_growth_pct": 3.0},
    "KSBA": {"avg_daily_flights": 60,  "longhaul_pct": 0.10, "yoy_growth_pct": 2.5},
    "KRNO": {"avg_daily_flights": 120, "longhaul_pct": 0.20, "yoy_growth_pct": 3.5},
    "KPSP": {"avg_daily_flights": 60,  "longhaul_pct": 0.15, "yoy_growth_pct": 3.0},

    # ── Alaska ────────────────────────────────────────────────────────────
    "PANC": {"avg_daily_flights": 100, "longhaul_pct": 0.70, "yoy_growth_pct": 2.5},
    "PAFA": {"avg_daily_flights": 30,  "longhaul_pct": 0.60, "yoy_growth_pct": 1.5},
    "PAJN": {"avg_daily_flights": 25,  "longhaul_pct": 0.55, "yoy_growth_pct": 2.0},
    "PAKN": {"avg_daily_flights": 15,  "longhaul_pct": 0.50, "yoy_growth_pct": 1.0},
    "PABE": {"avg_daily_flights": 15,  "longhaul_pct": 0.05, "yoy_growth_pct": 1.0},

    # ── Hawaii ────────────────────────────────────────────────────────────
    "PHNL": {"avg_daily_flights": 200, "longhaul_pct": 0.80, "yoy_growth_pct": 4.0},
    "PHOG": {"avg_daily_flights": 80,  "longhaul_pct": 0.75, "yoy_growth_pct": 4.5},
    "PHKO": {"avg_daily_flights": 50,  "longhaul_pct": 0.70, "yoy_growth_pct": 5.0},
    "PHLI": {"avg_daily_flights": 40,  "longhaul_pct": 0.70, "yoy_growth_pct": 4.0},
}
