
# Fuel Optimization Algorithm

## Problem
Given a route of length D miles, a vehicle with tank capacity R miles
(starts with F0 <= R miles of fuel, free), and candidate stations each at
a known position along the route with a known price, choose how much
fuel to buy at which stations to minimize total cost, never running the
tank negative or over capacity, and arriving at the destination with
fuel >= 0.

## Approach: Linear Programming (scipy.optimize.linprog, HiGHS)
Decision variables x_1..x_n = miles-equivalent fuel bought at station i
(sorted by position). Let S_i = sum_{j<=i} x_j.

- Fuel AFTER buying at station i = F0 - position_i + S_i <= R
- Fuel ON ARRIVAL at station i (before buying) = F0 - position_i + S_{i-1} >= 0
- Fuel on arrival at destination = F0 - D + S_n >= 0

Minimize sum(x_i * price_i / mpg).

## Why LP, not a hand-rolled greedy
A greedy/min-heap approach was tried first and rejected: randomized
testing (300 cases) against this same LP formulation caught it
retroactively crediting an already-passed station with up to a FULL
tank's capacity, instead of only the headroom actually available when
it was visited -- producing "feasible" plans for trips that were
actually impossible. The LP has no equivalent failure mode because the
headroom constraint is structural, not procedural.

## Validation
- 3,000+ randomized cases (varying distance, range, mpg, station count)
  replayed step-by-step independently (reconstructing real fuel level at
  each station) -- zero physical violations at a realistic tolerance
  (<0.05 mi, i.e. under ~80 m, attributable to LP solver floating point).
- Hand-computed case: two stations (mile 200 @ $2/gal, mile 600 @
  $5/gal), 900-mile trip, 500-mile range. Optimal: fill COMPLETELY at
  the cheap station (buy 200mi worth, reaching mile 600 with 0 fuel),
  then buy the remaining 200mi worth at the expensive station. Total:
  (200/10*2) + (200/10*5) = 40 + 100 = $140.00 -- matches LP exactly.
  A naive "buy only the bare minimum at each stop" strategy gives $170,
  proving the algorithm is genuinely minimizing cost, not just finding
  *a* feasible plan.

## Corridor projection (apps/optimization/corridor.py)
Each candidate station is projected onto the route's geometry (returned
by OSRM) via nearest-point search using the haversine formula,
vectorized with numpy. `detour_miles` is the straight-line distance from
that nearest route point to the station; stations beyond
`max_detour_miles` are excluded before the LP ever sees them.

## Known assumptions
- Vehicle starts with `starting_fuel_miles` (default: full tank) --
  configurable per the job posting's "vehicle has a maximum range of 500
  miles" framing.
- "Current price" per station = the most recently inserted `FuelPrice`
  row (no effective-date column exists in the source data).
- `detour_miles` is straight-line distance from the route, not an actual
  road-network detour distance (would require per-candidate routing
  calls, violating the "minimize calls to the routing API" requirement).
