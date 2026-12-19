"""Minimum-cost refueling on a fixed route with estimated access distances."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix


@dataclass
class Station:
    id: str
    position_miles: float  # distance along the route from the origin
    price_per_gallon: float
    detour_miles: float = 0.0


@dataclass
class FuelStop:
    station_id: str
    position_miles: float
    price_per_gallon: float
    miles_purchased: float
    gallons_purchased: float
    cost: float


@dataclass
class FuelPlan:
    feasible: bool
    total_cost: float
    total_gallons_purchased: float
    stops: list[FuelStop]
    reason: Optional[str] = None


_ZERO_PURCHASE_TOLERANCE_MILES = 1e-8  # ignore solver roundoff


def optimize_fuel_stops(
    total_distance_miles: float,
    max_range_miles: float,
    mpg: float,
    stations: list[Station],
    starting_fuel_miles: float | None = None,
) -> FuelPlan:
    if max_range_miles <= 0:
        return FuelPlan(False, 0.0, 0.0, [], "max_range_miles must be positive")
    if total_distance_miles < 0:
        return FuelPlan(False, 0.0, 0.0, [], "total_distance_miles must be non-negative")
    if mpg <= 0:
        return FuelPlan(False, 0.0, 0.0, [], "mpg must be positive")

    starting_fuel = max_range_miles if starting_fuel_miles is None else starting_fuel_miles
    if starting_fuel < 0 or starting_fuel > max_range_miles:
        return FuelPlan(
            False, 0.0, 0.0, [],
            f"starting_fuel_miles ({starting_fuel:.1f}) must be between 0 and "
            f"max_range_miles ({max_range_miles:.1f})",
        )

    if total_distance_miles <= starting_fuel:
        return FuelPlan(True, 0.0, 0.0, [])

    ordered = sorted(stations, key=lambda s: s.position_miles)
    n = len(ordered)

    if n == 0:
        return FuelPlan(
            False, 0.0, 0.0, [],
            f"Trip requires {total_distance_miles:.1f} mi but starting fuel only "
            f"covers {starting_fuel:.1f} mi, and no candidate fuel stations were "
            f"found along the route corridor.",
        )

    positions = [s.position_miles for s in ordered]
    # Variable blocks contain fuel back on the highway, miles purchased, and
    # a binary visit indicator. Skipping a station incurs zero access miles.
    c = np.zeros(3 * n)
    c[n:2*n] = [station.price_per_gallon / mpg for station in ordered]
    matrix = lil_matrix((4 * n + 1, 3 * n))
    lower = np.full(4 * n + 1, -np.inf)
    upper = np.full(4 * n + 1, np.inf)
    for i, station in enumerate(ordered):
        row = 4 * i
        access = station.detour_miles
        gap = positions[i] - (positions[i-1] if i else 0)
        initial = 0 if i else starting_fuel
        # Fuel conservation between consecutive highway positions.
        matrix[row, i] = 1
        matrix[row, n+i] = -1
        matrix[row, 2*n+i] = 2 * access
        if i:
            matrix[row, i-1] = -1
            matrix[row+1, i-1] = 1
        lower[row] = upper[row] = initial - gap
        # Reach the pump before purchasing. Respect capacity at the pump.
        matrix[row+1, 2*n+i] = -access
        lower[row+1] = gap - initial
        matrix[row+2, i] = 1
        matrix[row+2, 2*n+i] = access
        upper[row+2] = max_range_miles
        # Purchases require visiting the station.
        matrix[row+3, n+i] = 1
        matrix[row+3, 2*n+i] = -max_range_miles
        upper[row+3] = 0

    matrix[-1, n-1] = 1
    lower[-1] = total_distance_miles - positions[-1]
    bounds = Bounds(0, np.r_[np.full(2*n, max_range_miles), np.ones(n)])
    result = milp(c, integrality=np.r_[np.zeros(2*n), np.ones(n)], bounds=bounds,
                  constraints=LinearConstraint(matrix.tocsr(), lower, upper),
                  options={"mip_rel_gap": 0})
    if not result.success:
        return FuelPlan(False, 0.0, 0.0, [], "Starting fuel and tank range cannot cover the gaps between available stations.")

    stops = []
    for station, miles in zip(ordered, result.x[n:2*n]):
        miles = float(miles)
        if miles > _ZERO_PURCHASE_TOLERANCE_MILES:
            gallons = miles / mpg
            stops.append(
                FuelStop(
                    station_id=station.id,
                    position_miles=station.position_miles,
                    price_per_gallon=station.price_per_gallon,
                    miles_purchased=round(miles, 2),
                    gallons_purchased=round(gallons, 4),
                    cost=round(gallons * station.price_per_gallon, 2),
                )
            )

    total_cost = round(sum(s.cost for s in stops), 2)
    total_gallons = round(sum(s.gallons_purchased for s in stops), 4)
    return FuelPlan(True, total_cost, total_gallons, stops)
