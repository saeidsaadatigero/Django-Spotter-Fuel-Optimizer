from unittest.mock import patch

import pytest

from apps.optimization.algorithms import Station, optimize_fuel_stops

URL = "/api/v1/routes/optimize-fuel/"
TRIP = {
    "origin": {"latitude": 34.0522, "longitude": -118.2437},
    "destination": {"latitude": 36.1699, "longitude": -115.1398},
}


@pytest.mark.django_db
def test_vehicle_defaults_and_map(api_client):
    geometry = [(34.0522, -118.2437), (36.1699, -115.1398)]
    with patch("apps.optimization.views.get_route", return_value=(geometry, 270, 14400)) as route:
        response = api_client.post(URL, TRIP, format="json")
        assert response.status_code == 200
        trip = response.json()["data"]
        assert trip["fuel_stops"] == []
        assert trip["total_fuel_cost"] == 0
        assert api_client.get(trip["map_url"]).status_code == 200
        route.assert_called_once()


def test_foreign_location_rejected_before_routing(api_client):
    payload = {**TRIP, "destination": {"latitude": 43.65, "longitude": -79.38}}
    with patch("apps.optimization.views.get_route") as route:
        assert api_client.post(URL, payload, format="json").status_code == 400
        route.assert_not_called()


def test_round_trip_access_counts_against_range_and_cost():
    stop = Station("pump", 490, 3, 11)
    assert not optimize_fuel_stops(600, 500, 10, [stop]).feasible
    stop.detour_miles = 10
    plan = optimize_fuel_stops(600, 500, 10, [stop])
    assert plan.feasible
    assert plan.total_cost == 36
