
"""apps/optimization/serializers.py"""
from rest_framework import serializers


class LatLonSerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)


class VehicleParamsSerializer(serializers.Serializer):
    mpg = serializers.FloatField(min_value=1, default=10.0)
    max_range_miles = serializers.FloatField(min_value=1, default=500.0)
    starting_fuel_miles = serializers.FloatField(min_value=0, required=False, allow_null=True)
    max_detour_miles = serializers.FloatField(min_value=0, default=15.0)

    def validate(self, data):
        starting = data.get("starting_fuel_miles")
        if starting is not None and starting > data["max_range_miles"]:
            raise serializers.ValidationError("starting_fuel_miles cannot exceed max_range_miles.")
        return data


class RouteOptimizationRequestSerializer(serializers.Serializer):
    origin = LatLonSerializer()
    destination = LatLonSerializer()
    vehicle = VehicleParamsSerializer(required=False, default=dict)
