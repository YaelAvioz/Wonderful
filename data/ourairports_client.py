"""OurAirports data client — fetches and caches US airport metadata at startup."""
from functools import lru_cache
from io import StringIO
from math import asin, cos, radians, sin, sqrt

import httpx
import pandas as pd

AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"


class AirportDataUnavailable(Exception):
    """Raised when the OurAirports dataset can't be fetched (network/API failure).

    Caught at the agent/tools.py boundary and turned into a structured
    {"error": ...} result instead of crashing the whole chat turn.
    """

# Named US regions mapped to ISO region codes
REGION_STATES: dict[str, list[str]] = {
    "new england": ["US-MA", "US-VT", "US-NH", "US-ME", "US-RI", "US-CT"],
    "pacific northwest": ["US-WA", "US-OR"],
    "southwest": ["US-AZ", "US-NV", "US-NM", "US-UT"],
    "southeast": ["US-FL", "US-GA", "US-SC", "US-NC", "US-AL", "US-MS", "US-TN"],
    "midwest": ["US-IL", "US-OH", "US-MI", "US-IN", "US-WI", "US-MN", "US-IA", "US-MO"],
    "south": ["US-TX", "US-LA", "US-AR", "US-OK"],
    "mountain": ["US-CO", "US-WY", "US-MT", "US-ID"],
    "alaska": ["US-AK"],
    "hawaii": ["US-HI"],
    "mid-atlantic": ["US-NY", "US-NJ", "US-PA", "US-DE", "US-MD"],
    "california": ["US-CA"],
}

# Estimated daily flight capacity by OurAirports airport type
# Assumption: derived from typical operations at representative airports of each type.
# Not official FAA slot counts.
CAPACITY_BY_TYPE: dict[str, int] = {
    "large_airport": 600,
    "medium_airport": 150,
    "small_airport": 30,
}

# For regional screening, we limit the candidate set to the largest
# scheduled-service airports available in the dataset (by OurAirports type:
# large before medium before small). This keeps a region query fast and
# avoids an unbounded number of sequential per-airport OpenSky lookups for
# airports outside the static reference dataset, but it does mean smaller
# airports in a large region may be excluded from ranking even though they
# have scheduled service. See docs/architecture.md, "Assumptions".
MAX_AIRPORTS_PER_REGION = 10


@lru_cache(maxsize=1)
def _load_airports_df() -> pd.DataFrame:
    """Fetch OurAirports CSV and cache in memory for the session.

    lru_cache does not cache raised exceptions, so a failed fetch is safely
    retried on the next call rather than being "stuck" returning an error.
    """
    try:
        response = httpx.get(AIRPORTS_URL, timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as e:
        raise AirportDataUnavailable(f"OurAirports data fetch failed: {e}") from e
    df = pd.read_csv(StringIO(response.text), low_memory=False)
    df = df[
        (df["iso_country"] == "US")
        & (df["scheduled_service"] == "yes")
        & (df["type"].isin(["large_airport", "medium_airport", "small_airport"]))
    ].copy()
    df["iata_code"] = df["iata_code"].fillna("").str.upper()
    df["ident"] = df["ident"].str.upper()
    df["estimated_capacity"] = df["type"].map(CAPACITY_BY_TYPE).fillna(30).astype(int)
    return df


def resolve_airport(identifier: str) -> dict | None:
    """
    Resolve any identifier (IATA code, ICAO code, city/airport name) to airport info.

    Returns None if not found.
    """
    identifier = identifier.strip()
    upper = identifier.upper()
    df = _load_airports_df()

    # 3-letter IATA code
    if len(identifier) == 3:
        match = df[df["iata_code"] == upper]
        if not match.empty:
            return _row_to_dict(match.iloc[0])

    # 4-letter ICAO code
    if len(identifier) == 4:
        match = df[df["ident"] == upper]
        if not match.empty:
            return _row_to_dict(match.iloc[0])

    # City or airport name fuzzy match
    lower = identifier.lower()
    match = df[
        df["municipality"].str.lower().str.contains(lower, na=False)
        | df["name"].str.lower().str.contains(lower, na=False)
    ]
    if not match.empty:
        # Prefer larger airports in name matches
        type_order = {"large_airport": 0, "medium_airport": 1, "small_airport": 2}
        match = match.copy()
        match["_order"] = match["type"].map(type_order).fillna(3)
        match = match.sort_values("_order")
        return _row_to_dict(match.iloc[0])

    return None


def get_airports_in_region(region: str) -> list[dict]:
    """
    Return up to MAX_AIRPORTS_PER_REGION airports in the named region,
    preferring larger airports.
    """
    df = _load_airports_df()
    region_lower = region.lower()
    states = REGION_STATES.get(region_lower)

    if states:
        matches = df[df["iso_region"].isin(states)].copy()
    else:
        # Fallback: try treating the input as a state abbreviation
        matches = df[df["iso_region"].str.lower() == f"us-{region_lower}"].copy()

    if matches.empty:
        return []

    type_order = {"large_airport": 0, "medium_airport": 1, "small_airport": 2}
    matches["_order"] = matches["type"].map(type_order).fillna(3)
    matches = matches.sort_values("_order").head(MAX_AIRPORTS_PER_REGION)

    return [_row_to_dict(row) for _, row in matches.iterrows()]


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two lat/lon points in miles."""
    R = 3958.8
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return R * 2 * asin(sqrt(a))


def _row_to_dict(row: pd.Series) -> dict:
    return {
        "icao": str(row["ident"]),
        "iata": str(row["iata_code"]),
        "name": str(row["name"]),
        "city": str(row["municipality"]),
        "state": str(row["iso_region"]),
        "type": str(row["type"]),
        "latitude": float(row["latitude_deg"]),
        "longitude": float(row["longitude_deg"]),
        "estimated_capacity": int(row["estimated_capacity"]),
    }
