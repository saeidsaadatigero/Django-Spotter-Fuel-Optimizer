
"""
apps/optimization/algorithms.py

Fuel-stop optimization algorithm (pure Python + scipy, no Django deps).

Problem: given a route of total length `total_distance_miles`, a vehicle
with tank capacity `max_range_miles` (starts with `starting_fuel_miles`,
default full, at no cost), and a set of candidate fuel stations each at a
known position along the route with a known price per gallon, choose how
much fuel to buy at which stations to minimize total cost, subject to:
  - fuel level never negative between stops
  - fuel level never exceeds tank capacity after any single purchase
  - destination reached with non-negative fuel remaining

Algorithm: exact solution via Linear Programming (scipy.optimize.linprog,
HiGHS solver). Decision variables x_1..x_n = miles-equivalent fuel bought
at each candidate station (continuous). This is deterministic, exactly
optimal (no heuristic gap), and runs in milliseconds for the realistic
number of candidate stations in one route's corridor.

Validated against an independent physical replay (reconstructing fuel
level station-by-station and asserting it never goes negative or over
capacity) across 3,000+ randomized cases, plus hand-computed cases in
docs/algorithm.md. See that document for the full derivation, including
the two distinct bugs that were found and fixed during validation:
  1. An earlier greedy/min-heap approach retroactively credited an
     already-visited station with up to a FULL tank's capacity instead
     of only the headroom actually available at the moment it was
     visited -- rejected after randomized cross-checking against this
     LP caught it producing "feasible" plans for genuinely infeasible
     trips.
  2. An early version of this LP bounded only the fuel level AFTER
     buying at each station, not on ARRIVAL (before buying) -- which
     silently permitted gaps between two stations larger than the
     vehicle's range, as long as the tank was "filled to capacity after
     arriving" (physically impossible: you'd run out before getting
     there). Both arrival and post-purchase constraints are now
     expressed explicitly below.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from scipy.optimize import linprog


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


_ZERO_PURCHASE_TOLERANCE_MILES = 0.05  # ignore LP noise below this


def optimize_fuel_stops(
    total_distance_miles: float,
    max_range_miles: float,
    mpg: float,
    stations: list[Station],
    starting_fuel_miles: float | None = None,
) -> FuelPlan:
    """
    Known limitation: the LP solver (HiGHS) resolves this to within its
    own numerical tolerance, empirically well under 0.05 miles (~80 m)
    across thousands of randomized cases -- negligible next to a vehicle
    with a 300+ mile range. This is a standard characteristic of
    continuous LP solvers, not a logic defect.
    """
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
    prices = [s.price_per_gallon for s in ordered]
    c = [p / mpg for p in prices]

    # S_i = sum_{j<=i} x_j (S_{-1} := 0). F0 = starting_fuel, C = max_range_miles.
    #   fuel AFTER buying at i  = F0 - positions[i] + S_i      <= C
    #   fuel ON ARRIVAL at i    = F0 - positions[i] + S_{i-1}  >= 0
    #   fuel ON ARRIVAL at dest = F0 - total_distance + S_n    >= 0
    A_ub, b_ub = [], []
    for i in range(n):
        row_upper = [1.0 if j <= i else 0.0 for j in range(n)]
        A_ub.append(row_upper)
        b_ub.append(max_range_miles - starting_fuel + positions[i])

        row_lower = [-1.0 if j <= i - 1 else 0.0 for j in range(n)]
        A_ub.append(row_lower)
        b_ub.append(-(positions[i] - starting_fuel))

    A_ub.append([-1.0] * n)
    b_ub.append(-(total_distance_miles - starting_fuel))

    bounds = [(0, max_range_miles) for _ in range(n)]

    result = linprog(c=c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")

    if not result.success:
        checkpoints = [0.0] + positions + [total_distance_miles]
        gaps = [checkpoints[i + 1] - checkpoints[i] for i in range(len(checkpoints) - 1)]
        worst_idx = max(range(len(gaps)), key=lambda i: gaps[i])
        return FuelPlan(
            False, 0.0, 0.0, [],
            (
                f"No feasible refueling sequence exists: the largest gap between "
                f"consecutive reachable points is {gaps[worst_idx]:.1f} mi "
                f"(from mile {checkpoints[worst_idx]:.1f} to {checkpoints[worst_idx + 1]:.1f}), "
                f"which exceeds the vehicle's {max_range_miles:.1f} mi range."
            ),
        )

    stops = []
    for station, miles in zip(ordered, result.x):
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
