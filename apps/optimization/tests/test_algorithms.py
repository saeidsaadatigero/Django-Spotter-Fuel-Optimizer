
"""apps/optimization/tests/test_algorithms.py"""
import pytest

from apps.optimization.algorithms import Station, optimize_fuel_stops


def test_trip_shorter_than_range_needs_no_stops():
    plan = optimize_fuel_stops(300, 500, 10, [])
    assert plan.feasible
    assert plan.total_cost == 0.0
    assert plan.stops == []


def test_infeasible_when_no_stations_and_trip_exceeds_range():
    plan = optimize_fuel_stops(700, 500, 10, [])
    assert not plan.feasible
    assert plan.reason is not None


def test_cheapest_station_not_selected_when_unreachable():
    stations = [
        Station(id="expensive_but_reachable", position_miles=50, price_per_gallon=10.0),
        Station(id="cheap_but_unreachable", position_miles=600, price_per_gallon=1.0),
    ]
    plan = optimize_fuel_stops(700, 500, 10, stations)
    assert not plan.feasible
    used_ids = {s.station_id for s in plan.stops}
    assert "cheap_but_unreachable" not in used_ids


def test_expensive_station_necessary_for_feasibility():
    stations = [Station(id="only_option", position_miles=400, price_per_gallon=8.0)]
    plan = optimize_fuel_stops(800, 500, 10, stations)
    assert plan.feasible
    assert len(plan.stops) == 1
    assert plan.stops[0].station_id == "only_option"
    assert plan.total_cost > 0


def test_fills_completely_at_cheaper_earlier_station():
    """Hand-verified optimum: $140.00 -- see docs/algorithm.md."""
    stations = [
        Station(id="cheap", position_miles=200, price_per_gallon=2.0),
        Station(id="expensive", position_miles=600, price_per_gallon=5.0),
    ]
    plan = optimize_fuel_stops(900, 500, 10, stations)
    assert plan.feasible
    assert plan.total_cost == pytest.approx(140.0, abs=0.5)


def test_never_requires_a_segment_longer_than_range():
    stations = [
        Station(id="a", position_miles=150, price_per_gallon=3.0),
        Station(id="b", position_miles=420, price_per_gallon=2.5),
        Station(id="c", position_miles=900, price_per_gallon=4.0),
    ]
    total_distance, max_range, mpg = 1300, 500, 10
    plan = optimize_fuel_stops(total_distance, max_range, mpg, stations)
    assert plan.feasible

    purchases = {s.station_id: s.miles_purchased for s in plan.stops}
    fuel, pos = max_range, 0.0
    for s in sorted(stations, key=lambda st: st.position_miles):
        fuel -= (s.position_miles - pos)
        assert fuel >= -0.05
        pos = s.position_miles
        fuel += purchases.get(s.id, 0.0)
        assert fuel <= max_range + 0.05
    fuel -= (total_distance - pos)
    assert fuel >= -0.05


def test_total_purchased_not_confused_with_total_consumed():
    stations = [Station(id="s1", position_miles=400, price_per_gallon=3.0)]
    total_distance, max_range, mpg = 600, 500, 10
    plan = optimize_fuel_stops(total_distance, max_range, mpg, stations)
    total_consumed_gallons = total_distance / mpg
    assert plan.feasible
    assert plan.total_gallons_purchased < total_consumed_gallons
    expected = (total_distance - max_range) / mpg
    assert plan.total_gallons_purchased == pytest.approx(expected, abs=0.01)


def test_invalid_inputs_rejected():
    assert not optimize_fuel_stops(100, 0, 10, []).feasible
    assert not optimize_fuel_stops(-1, 500, 10, []).feasible
    assert not optimize_fuel_stops(100, 500, 0, []).feasible


def test_partial_starting_fuel_is_respected_not_assumed_full():
    stations = [Station(id="s1", position_miles=100, price_per_gallon=3.0)]
    plan_full = optimize_fuel_stops(550, 500, 10, stations, starting_fuel_miles=500)
    plan_partial = optimize_fuel_stops(550, 500, 10, stations, starting_fuel_miles=150)
    assert plan_full.feasible
    assert plan_partial.feasible
    assert plan_partial.total_gallons_purchased >= plan_full.total_gallons_purchased
    unreachable = optimize_fuel_stops(550, 500, 10, stations, starting_fuel_miles=50)
    assert not unreachable.feasible
