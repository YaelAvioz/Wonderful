"""Focused tests for the deterministic Investment Screening Score engine."""
import pytest

from scoring.engine import (
    MIN_FLIGHTS_FOR_SCORING,
    AirportMetrics,
    compute_score,
    score_label,
)


def _metrics(**overrides) -> AirportMetrics:
    defaults = dict(
        icao="KBOS", iata="BOS", name="Boston Logan", city="Boston",
        airport_type="large_airport",
        avg_daily_flights=420.0,
        estimated_capacity=600,
        longhaul_ratio=0.25,
        longhaul_sample_size=-1,
        flight_data_source="reference_estimate",
        longhaul_data_quality="reference_estimate",
    )
    defaults.update(overrides)
    return AirportMetrics(**defaults)


def test_score_is_deterministic():
    """The same inputs must always produce the same score -- no randomness, no LLM."""
    a = compute_score(_metrics())
    b = compute_score(_metrics())
    assert a.total_score == b.total_score
    a_pressure = a.components["capacity_pressure"].points
    b_pressure = b.components["capacity_pressure"].points
    assert a_pressure == b_pressure


def test_components_sum_to_total_score():
    score = compute_score(_metrics())
    component_sum = round(sum(c.points for c in score.components.values()), 1)
    assert component_sum == score.total_score


def test_component_points_never_exceed_their_weight():
    score = compute_score(_metrics(avg_daily_flights=10_000, estimated_capacity=10))
    for component in score.components.values():
        assert 0 <= component.points <= component.weight_pct


def test_weights_sum_to_50_30_20_by_default():
    score = compute_score(_metrics())
    assert score.components["capacity_pressure"].weight_pct == 50
    assert score.components["traffic_scale"].weight_pct == 30
    assert score.components["longhaul_share"].weight_pct == 20


def test_missing_flight_data_is_excluded_not_scored():
    score = compute_score(_metrics(avg_daily_flights=0.0, flight_data_source="none"))
    assert score.sufficient_data is False
    assert score.total_score is None
    assert score.exclusion_reason is not None
    assert score.components == {}
    assert score_label(score.total_score) == "Insufficient data"


def test_below_min_flights_threshold_is_excluded_with_explicit_reason():
    """A handful of observed flights must not produce a 'confident' ranking."""
    score = compute_score(
        _metrics(avg_daily_flights=3.0, flight_data_source="live_snapshot")
    )
    assert score.sufficient_data is False
    assert score.total_score is None
    assert str(MIN_FLIGHTS_FOR_SCORING) in score.exclusion_reason
    assert "3" in score.exclusion_reason


def test_at_min_flights_threshold_is_scored():
    score = compute_score(_metrics(
        avg_daily_flights=float(MIN_FLIGHTS_FOR_SCORING),
        flight_data_source="live_snapshot",
    ))
    assert score.sufficient_data is True
    assert score.total_score is not None


def test_missing_longhaul_data_does_not_crash_and_is_flagged():
    score = compute_score(_metrics(longhaul_ratio=None))
    assert score.sufficient_data is True
    assert score.components["longhaul_share"].normalized == 0.0
    assert any("long-haul" in a.lower() for a in score.assumptions)


def test_capacity_pressure_caps_at_ceiling():
    """Well beyond the pressure ceiling should saturate at 1.0, not grow unbounded."""
    over_capacity = compute_score(
        _metrics(avg_daily_flights=5_000, estimated_capacity=100)
    )
    assert over_capacity.components["capacity_pressure"].normalized == 1.0


def test_custom_weights_are_renormalized_and_still_sum_correctly():
    score = compute_score(_metrics(), weights={
        "capacity_pressure": 1.0, "traffic_scale": 1.0, "longhaul_share": 2.0,
    })
    # 1:1:2 renormalized -> 25/25/50
    assert score.components["capacity_pressure"].weight_pct == 25
    assert score.components["traffic_scale"].weight_pct == 25
    assert score.components["longhaul_share"].weight_pct == 50
    component_sum = round(sum(c.points for c in score.components.values()), 1)
    assert component_sum == score.total_score


def test_reweighting_changes_score_deterministically():
    baseline = compute_score(_metrics())
    reweighted = compute_score(_metrics(), weights={
        "capacity_pressure": 0.3, "traffic_scale": 0.3, "longhaul_share": 0.4,
    })
    # Long-haul weighted higher should raise this airport's long-haul contribution.
    reweighted_pct = reweighted.components["longhaul_share"].weight_pct
    baseline_pct = baseline.components["longhaul_share"].weight_pct
    assert reweighted_pct > baseline_pct


def test_invalid_weight_keys_raise():
    with pytest.raises(ValueError):
        compute_score(_metrics(), weights={"utilization": 1.0})


def test_ranking_is_reproducible_across_runs():
    airports = [
        _metrics(icao="KBOS", avg_daily_flights=420, estimated_capacity=600),
        _metrics(
            icao="KPVD", avg_daily_flights=60, estimated_capacity=150,
            longhaul_ratio=0.15,
        ),
        _metrics(
            icao="KBDL", avg_daily_flights=80, estimated_capacity=150,
            longhaul_ratio=0.15,
        ),
    ]

    def rank():
        scores = [compute_score(m) for m in airports]
        ranked = sorted(scores, key=lambda s: s.total_score, reverse=True)
        return [s.icao for s in ranked]

    assert rank() == rank()


def test_score_label_thresholds():
    assert score_label(85) == "Strong screening candidate"
    assert score_label(55) == "Moderate screening candidate"
    assert score_label(10) == "Weak screening candidate"
    assert score_label(None) == "Insufficient data"


def test_component_weight_percentages_always_sum_to_100():
    """A 1:1:1 split would round to 33/33/33 (=99) without remainder handling."""
    score = compute_score(_metrics(), weights={
        "capacity_pressure": 1.0, "traffic_scale": 1.0, "longhaul_share": 1.0,
    })
    total_pct = sum(c.weight_pct for c in score.components.values())
    assert total_pct == 100


def test_zero_weights_raise_instead_of_silently_scoring():
    with pytest.raises(ValueError):
        compute_score(_metrics(), weights={
            "capacity_pressure": 0.0, "traffic_scale": 0.0, "longhaul_share": 0.0,
        })


def test_confidence_is_never_high_for_heuristic_data_sources():
    """No available data source is direct/high-coverage enough to earn High."""
    reference = compute_score(_metrics(flight_data_source="reference_estimate"))
    live = compute_score(_metrics(flight_data_source="live_snapshot"))
    assert reference.confidence == "Medium"
    assert live.confidence == "Low"
    assert reference.confidence != "High"
    assert live.confidence != "High"
