
"""apps/optimization/serializers.py"""
import json
import math
from functools import lru_cache

from django.conf import settings
from shapely.geometry import Point, shape
from rest_framework import serializers


@lru_cache(maxsize=1)
def state_boundaries():
    with (settings.BASE_DIR / "data/us-states.geojson").open() as source:
        return [shape(f["geometry"]) for f in json.load(source)["features"]]


class LatLonSerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)

    def validate(self, data):
        point = Point(data["longitude"], data["latitude"])
        if not any(state.covers(point) for state in state_boundaries()):
            raise serializers.ValidationError("Choose a location within the USA.")
        return data


class VehicleParamsSerializer(serializers.Serializer):
    mpg = serializers.FloatField(min_value=1, default=10.0)
    max_range_miles = serializers.FloatField(min_value=1, default=500.0)
    starting_fuel_miles = serializers.FloatField(min_value=0, required=False, allow_null=True)
    max_detour_miles = serializers.FloatField(min_value=0, default=15.0)

    def validate(self, data):
        if any(v is not None and not math.isfinite(v) for v in data.values()):
            raise serializers.ValidationError("Vehicle settings must be finite.")
        starting = data.get("starting_fuel_miles")
        if starting is not None and starting > data["max_range_miles"]:
            raise serializers.ValidationError("starting_fuel_miles cannot exceed max_range_miles.")
        return data


def vehicle_defaults():
    serializer = VehicleParamsSerializer(data={})
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class RouteOptimizationRequestSerializer(serializers.Serializer):
    origin = LatLonSerializer()
    destination = LatLonSerializer()
    vehicle = VehicleParamsSerializer(required=False, default=vehicle_defaults)
