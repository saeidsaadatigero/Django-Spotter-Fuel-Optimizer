
"""
apps/optimization/corridor.py

Projects candidate fuel stations onto a route's geometry (a polyline of
(lat, lon) points, as returned by the routing provider) to determine how
far along the route each sits (position_miles) and how far off-route a
detour to it would be (detour_miles). Vectorized with numpy: a typical
OSRM route has hundreds to a few thousand geometry points, a corridor
query returns tens to low hundreds of candidate stations -- a full
pairwise distance matrix is still sub-second.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

EARTH_RADIUS_MILES = 3958.8


@dataclass
class ProjectedStation:
    station_id: str
    position_miles: float
    detour_miles: float


def _haversine_miles(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    c = 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    return EARTH_RADIUS_MILES * c


def cumulative_route_distances_miles(route_points: list[tuple[float, float]]) -> np.ndarray:
    if len(route_points) < 2:
        return np.zeros(len(route_points))
    pts = np.asarray(route_points, dtype=float)
    seg_lengths = _haversine_miles(pts[:-1, 0], pts[:-1, 1], pts[1:, 0], pts[1:, 1])
    return np.concatenate([[0.0], np.cumsum(seg_lengths)])


def project_stations_onto_route(
    route_points: list[tuple[float, float]],
    stations: list[tuple[str, float, float]],  # (id, lat, lon)
    max_detour_miles: float,
) -> list[ProjectedStation]:
    if not route_points or not stations:
        return []

    route_arr = np.asarray(route_points, dtype=float)
    cum = cumulative_route_distances_miles(route_points)

    station_ids = [s[0] for s in stations]
    station_lats = np.array([s[1] for s in stations])
    station_lons = np.array([s[2] for s in stations])

    dists = _haversine_miles(
        route_arr[:, 0:1], route_arr[:, 1:2],
        station_lats[np.newaxis, :], station_lons[np.newaxis, :],
    )

    nearest_idx = np.argmin(dists, axis=0)
    nearest_dist = dists[nearest_idx, np.arange(len(stations))]
    nearest_position = cum[nearest_idx]

    results = []
    for i, station_id in enumerate(station_ids):
        detour = float(nearest_dist[i])
        if detour <= max_detour_miles:
            results.append(
                ProjectedStation(
                    station_id=station_id,
                    position_miles=float(nearest_position[i]),
                    detour_miles=round(detour, 3),
                )
            )
    return results
