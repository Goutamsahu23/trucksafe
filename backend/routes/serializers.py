
from rest_framework import serializers

from routes.constants import MAX_ROUTE_DISTANCE_MILES

from routes.utils.geometry import calculate_distance_meters

from routes.utils.conversions import meters_to_miles

from routes.constants import (
    GEOCODE_MIN_QUERY_LENGTH,
    GEOCODE_MAX_QUERY_LENGTH,
    GEOCODE_DEFAULT_LIMIT,
    GEOCODE_MAX_LIMIT,
)


class GeocodeQuerySerializer(serializers.Serializer):

    query = serializers.CharField(
        required=True,
        min_length=GEOCODE_MIN_QUERY_LENGTH,
        max_length=GEOCODE_MAX_QUERY_LENGTH,
        trim_whitespace=True,
    )

    limit = serializers.IntegerField(
        required=False,
        default=GEOCODE_DEFAULT_LIMIT,
        min_value=1,
        max_value=GEOCODE_MAX_LIMIT,
    )

    def validate_query(self, value):
        value = " ".join(value.split())

        if len(value) < GEOCODE_MIN_QUERY_LENGTH:
            raise serializers.ValidationError(
                "Enter at least 3 characters."
            )

        return value




class LocationSerializer(serializers.Serializer):

    label = serializers.CharField(
        max_length=300,
        required=False,
        allow_blank=True,
    )

    latitude = serializers.FloatField(
        min_value=-90,
        max_value=90,
    )

    longitude = serializers.FloatField(
        min_value=-180,
        max_value=180,
    )

    def validate_latitude(self, value):

        import math

        if not math.isfinite(value):
            raise serializers.ValidationError(
                "Latitude must be finite."
            )

        return value

    def validate_longitude(self, value):

        import math

        if not math.isfinite(value):
            raise serializers.ValidationError(
                "Longitude must be finite."
            )

        return value


class RouteRequestSerializer(serializers.Serializer):

    origin = LocationSerializer()

    destination = LocationSerializer()

    def validate(self, data):

        origin = data["origin"]
        destination = data["destination"]

        origin_coordinates = [
            origin["longitude"],
            origin["latitude"],
        ]

        destination_coordinates = [
            destination["longitude"],
            destination["latitude"],
        ]

        distance = calculate_distance_meters(
            origin_coordinates,
            destination_coordinates,
        )

        if distance < 100:
            raise serializers.ValidationError(
                "Origin and destination must be "
                "at least 100 meters apart."
            )

        if (
            meters_to_miles(distance)
            > MAX_ROUTE_DISTANCE_MILES
        ):
            raise serializers.ValidationError(
                f"Straight-line distance cannot exceed "
                f"{MAX_ROUTE_DISTANCE_MILES} miles."
            )

        return data
