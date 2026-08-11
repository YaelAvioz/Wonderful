"""Focused tests for the agent/tools.py <-> scoring engine boundary."""
from agent.tools import _provenance_entries, _score_to_dict, _weight_override_error
from scoring.engine import AirportMetrics, compute_score


def _stats(data_source: str = "reference_estimate") -> dict:
    return {
        "data_source": data_source,
        "data_window": "static reference dataset (not date-bounded)",
    }


def test_weight_override_error_returns_none_for_valid_weights():
    assert _weight_override_error(None) is None
    assert _weight_override_error({
        "capacity_pressure": 0.5, "traffic_scale": 0.3, "longhaul_share": 0.2,
    }) is None


def test_weight_override_error_catches_invalid_weights_instead_of_raising():
    """rank_airports_in_region/compare_airports must not crash mid-loop on bad input."""
    error = _weight_override_error({
        "capacity_pressure": 0.0, "traffic_scale": 0.0, "longhaul_share": 0.0,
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


def _sample_metrics() -> AirportMetrics:
    return AirportMetrics(
        icao="KBOS", iata="BOS", name="Boston Logan", city="Boston",
        airport_type="large_airport",
        avg_daily_flights=420.0,
        estimated_capacity=600,
        longhaul_ratio=0.25,
        longhaul_sample_size=-1,
        flight_data_source="reference_estimate",
        longhaul_data_quality="reference_estimate",
    )


def test_data_provenance_entries_use_the_documented_vocabulary():
    score = compute_score(_sample_metrics())
    longhaul = {
        "longhaul_ratio": 0.25, "sample_size": -1, "data_quality": "reference_estimate",
    }
    entries = _provenance_entries(_stats("reference_estimate"), longhaul, score)

    allowed_data_types = {
        "observed", "estimated", "derived", "static_reference", "none",
    }
    for entry in entries:
        assert {"metric", "value", "source", "data_type", "confidence"} <= entry.keys()
        assert entry["data_type"] in allowed_data_types
        # Nothing heuristic should ever be reported as "High" confidence.
        assert entry["confidence"] != "High"

    metric_names = {e["metric"] for e in entries}
    assert "investment_score" in metric_names
    assert "capacity_pressure" in metric_names
    assert "traffic_scale" in metric_names
    assert "longhaul_share" in metric_names


def test_insufficient_data_provenance_has_no_score_entries():
    metrics = _sample_metrics()
    metrics.avg_daily_flights = 0.0
    metrics.flight_data_source = "none"
    score = compute_score(metrics)
    longhaul = {"longhaul_ratio": None, "sample_size": 0, "data_quality": "none"}
    entries = _provenance_entries(_stats("none"), longhaul, score)

    metric_names = {e["metric"] for e in entries}
    assert "investment_score" not in metric_names
    assert "avg_daily_flights" in metric_names


def test_same_weights_applied_across_airports_yields_same_methodology():
    """compare_airports must not mix results computed under different assumptions."""
    weights = {"capacity_pressure": 0.4, "traffic_scale": 0.4, "longhaul_share": 0.2}
    a = compute_score(_sample_metrics(), weights=weights)
    other = _sample_metrics()
    other.icao, other.avg_daily_flights = "KPVD", 60.0
    b = compute_score(other, weights=weights)

    for key in ("capacity_pressure", "traffic_scale", "longhaul_share"):
        assert a.components[key].weight_pct == b.components[key].weight_pct
