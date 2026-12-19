"""Project station locations to full-resolution OSRM geometry using a spherical KD-tree."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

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
    total_distance_miles: float | None = None,
) -> list[ProjectedStation]:
    if not route_points or not stations:
        return []

    route_arr = np.asarray(route_points, dtype=float)
    cum = cumulative_route_distances_miles(route_points)

    station_ids = [s[0] for s in stations]
    station_lats = np.array([s[1] for s in stations])
    station_lons = np.array([s[2] for s in stations])

    # Nearest geometry vertex on the unit sphere, without a route-by-station matrix.
    def unit_vectors(lat, lon):
        lat, lon = np.radians(lat), np.radians(lon)
        return np.column_stack((np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)))

    tree = cKDTree(unit_vectors(route_arr[:, 0], route_arr[:, 1]))
    chord, nearest_idx = tree.query(unit_vectors(station_lats, station_lons))
    nearest_dist = 2 * EARTH_RADIUS_MILES * np.arcsin(np.clip(chord / 2, 0, 1))
    if total_distance_miles is not None and cum[-1] > 0:
        cum *= total_distance_miles / cum[-1]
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
