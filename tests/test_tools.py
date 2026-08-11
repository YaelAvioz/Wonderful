"""Focused tests for the agent/tools.py <-> scoring engine boundary."""
from agent.tools import _score_to_dict, _weight_override_error
from scoring.engine import AirportMetrics, compute_score


def _stats(data_source: str = "reference_estimate") -> dict:
    return {
        "data_source": data_source,
        "data_window": "static reference dataset (not date-bounded)",
    }


def test_weight_override_error_returns_none_for_valid_weights():
    assert _weight_override_error(None) is None
    assert _weight_override_error({
        "capacity_pressure": 0.5, "flight_volume": 0.3, "longhaul_share": 0.2,
    }) is None


def test_weight_override_error_catches_invalid_weights_instead_of_raising():
    """rank_airports_in_region/compare_airports must not crash mid-loop on bad input."""
    error = _weight_override_error({
        "capacity_pressure": 0.0, "flight_volume": 0.0, "longhaul_share": 0.0,
    })
    assert error is not None
    assert "error" in error


def test_unknown_longhaul_ratio_is_reported_as_none_not_zero():
    """An airport with no long-haul data must not be reported as a measured 0%."""
    metrics = AirportMetrics(
        icao="KTST", iata="TST", name="Test Airport", city="Testville",
        airport_type="small_airport",
        avg_daily_flights=50.0,
        estimated_capacity=30,
        longhaul_ratio=None,
        longhaul_sample_size=0,
        flight_data_source="live_snapshot",
        longhaul_data_quality="none",
    )
    score = compute_score(metrics)
    longhaul = {"longhaul_ratio": None, "sample_size": 0, "data_quality": "none"}
    result = _score_to_dict(_stats("live_snapshot"), longhaul, score)

    assert result["longhaul_ratio_pct"] is None
