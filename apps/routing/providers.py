
"""
apps/routing/providers.py

Real road routing via OSRM's public demo server (free, no API key).
Exactly ONE HTTP call per route request, as required.

NOTE: router.project-osrm.org is a public demo instance -- fine for this
assessment, but per OSRM's own usage policy it is not meant for
production traffic. docs/assumptions-and-limitations.md notes this and
how to swap in a self-hosted or commercial OSRM/Mapbox/ORS instance via
the OSRM_BASE_URL setting, with no other code changes (this function is
the sole integration point).
"""
import requests
from django.conf import settings
from django.core.cache import cache
from hashlib import sha256


class RoutingProviderError(Exception):
    pass


def get_route(origin_lat, origin_lon, dest_lat, dest_lon):
    """
    Returns (route_points, total_distance_miles, duration_seconds).
    route_points is a list of (lat, lon) tuples, origin to destination.
    """
    base_url = getattr(settings, "OSRM_BASE_URL", "https://router.project-osrm.org")
    if base_url == "http://router.project-osrm.org":
        base_url = "https://router.project-osrm.org"
    timeout = getattr(settings, "ROUTING_PROVIDER_TIMEOUT_SECONDS", 10)

    # OSRM coordinate order is lon,lat (GeoJSON convention) -- this is the
    # single most common integration bug with this API.
    url = f"{base_url}/route/v1/driving/{origin_lon},{origin_lat};{dest_lon},{dest_lat}"

    cache_key = "osrm:" + sha256(url.encode()).hexdigest()
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson", "steps": "false"},
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        raise RoutingProviderError(f"Routing provider request failed: {exc}") from exc

    if data.get("code") != "Ok" or not data.get("routes"):
        raise RoutingProviderError(f"Routing provider returned no route: {data.get('message', data.get('code'))}")

    route = data["routes"][0]
    distance_miles = route["distance"] / 1609.344
    duration_seconds = route["duration"]
    # GeoJSON coordinates are [lon, lat] -- convert to our (lat, lon) convention.
    coordinates = route["geometry"]["coordinates"]
    route_points = [(lat, lon) for lon, lat in coordinates]

    result = route_points, distance_miles, duration_seconds
    cache.set(cache_key, result, 3600)
    return result
