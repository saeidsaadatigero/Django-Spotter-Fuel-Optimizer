
"""apps/optimization/views.py -- the main endpoint the job posting asked for."""
from uuid import uuid4

from django.core.cache import caches
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.fuel.models import FuelStation
from apps.routing.providers import RoutingProviderError, get_route

from .algorithms import Station, optimize_fuel_stops
from .corridor import project_stations_onto_route
from .serializers import RouteOptimizationRequestSerializer

_BBOX_PADDING_DEGREES = 1.0  # index-friendly pre-filter; precise filtering is the detour check below


class RouteFuelOptimizationView(APIView):
    """
    POST /api/v1/routes/optimize-fuel/

    Takes an origin and destination (both in the USA), returns the route
    (for mapping), the optimal sequence of fuel stops given fuel prices
    and the vehicle's range, and the total money spent on fuel.
    """

    @extend_schema(request=RouteOptimizationRequestSerializer, responses={200: dict})
    def post(self, request):
        serializer = RouteOptimizationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        origin = data["origin"]
        destination = data["destination"]
        vehicle = data["vehicle"]
        mpg = vehicle["mpg"]
        max_range_miles = vehicle["max_range_miles"]
        starting_fuel_miles = vehicle.get("starting_fuel_miles")
        max_detour_miles = vehicle["max_detour_miles"]

        try:
            route_points, total_distance_miles, duration_seconds = get_route(
                origin["latitude"], origin["longitude"],
                destination["latitude"], destination["longitude"],
            )
        except RoutingProviderError as exc:
            return Response(
                {"status": "error", "data": None, "message": "Routing provider unavailable.", "errors": {"detail": str(exc)}},
                status=502,
            )

        lats = [p[0] for p in route_points]
        lons = [p[1] for p in route_points]
        candidates = FuelStation.objects.filter(
            geocoding_status=FuelStation.GEOCODING_SUCCESS,
            latitude__gte=min(lats) - _BBOX_PADDING_DEGREES,
            latitude__lte=max(lats) + _BBOX_PADDING_DEGREES,
            longitude__gte=min(lons) - _BBOX_PADDING_DEGREES,
            longitude__lte=max(lons) + _BBOX_PADDING_DEGREES,
        ).prefetch_related("prices")

        candidate_tuples = []
        price_by_id, name_by_id, locations = {}, {}, {}
        for s in candidates:
            latest_price = s.prices.first()  # FuelPrice.Meta.ordering = ["-id"]
            if latest_price is not None:
                candidate_tuples.append((str(s.id), s.latitude, s.longitude))
                price_by_id[str(s.id)] = float(latest_price.price_per_gallon)
                locations[str(s.id)] = [s.latitude, s.longitude]
                name_by_id[str(s.id)] = s.name

        projected = project_stations_onto_route(route_points, candidate_tuples, max_detour_miles, total_distance_miles)
        access_by_id = {p.station_id: p.detour_miles for p in projected}
        algo_stations = [
            Station(id=p.station_id, position_miles=p.position_miles,
                    price_per_gallon=price_by_id[p.station_id], detour_miles=p.detour_miles)
            for p in projected
        ]

        plan = optimize_fuel_stops(
            total_distance_miles, max_range_miles, mpg, algo_stations,
            starting_fuel_miles=starting_fuel_miles,
        )

        if not plan.feasible:
            return Response(
                {
                    "status": "error",
                    "data": {"route": {"distance_miles": round(total_distance_miles, 2)}},
                    "message": "No feasible refueling plan exists for this trip.",
                    "errors": {"reason": plan.reason},
                },
                status=422,
            )

        fuel_stops = [
            {
                "station_id": s.station_id,
                "coordinates": locations[s.station_id],
                "station_name": name_by_id.get(s.station_id),
                "estimated_access_miles": access_by_id[s.station_id],
                "position_miles": round(s.position_miles, 2),
                "price_per_gallon": s.price_per_gallon,
                "gallons_purchased": s.gallons_purchased,
                "cost": s.cost,
            }
            for s in plan.stops
        ]

        map_id = uuid4()
        caches["maps"].set(str(map_id), {"route": route_points, "stops": fuel_stops}, 86400)
        return Response(
            {
                "status": "success",
                "data": {
                    "route": {
                        "distance_miles": round(total_distance_miles, 2),
                        "duration_minutes": round(duration_seconds / 60, 1),
                        "geometry": route_points,
                    },
                    "map_url": request.build_absolute_uri(reverse("route-map", args=[map_id])),
                    "fuel_stops": fuel_stops,
                    "total_fuel_cost": plan.total_cost,
                    "total_gallons_purchased": plan.total_gallons_purchased,
                },
                "message": "ok",
                "errors": None,
            }
        )


def route_map(request, map_id):
    trip = caches["maps"].get(str(map_id))
    if trip is None:
        raise Http404("This trip map has expired.")
    return render(request, "optimization/map.html", {"trip": trip})
