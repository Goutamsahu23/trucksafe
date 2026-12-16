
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


from datetime import timedelta

from django.utils import timezone

from django.utils.dateparse import parse_datetime

from routes.constants import (
    CHECKPOINT_INTERVALS,
    DEFAULT_CHECKPOINT_INTERVAL,
    MAX_DEPARTURE_DAYS,
    DEPARTURE_PAST_TOLERANCE_MINUTES,
)

import math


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



class TimezoneAwareDateTimeField(
    serializers.DateTimeField
):

    def to_internal_value(self, value):

        if isinstance(value, str):

            try:
                parsed = parse_datetime(value)

            except ValueError:
                raise serializers.ValidationError(
                    "Invalid departure datetime."
                ) from None

            if parsed is not None and (
                parsed.tzinfo is None
                or parsed.utcoffset() is None
            ):
                raise serializers.ValidationError(
                    "Departure time must include "
                    "a timezone offset or Z."
                )

        return super().to_internal_value(value)


class CheckpointRequestSerializer(
    RouteRequestSerializer
):

    departure_time = TimezoneAwareDateTimeField(
        required=True
    )

    checkpoint_interval_miles = (
        serializers.ChoiceField(
            choices=CHECKPOINT_INTERVALS,
            default=DEFAULT_CHECKPOINT_INTERVAL,
            required=False,
        )
    )

    def validate_departure_time(self, value):

        now = timezone.now()

        minimum_time = now - timedelta(
            minutes=DEPARTURE_PAST_TOLERANCE_MINUTES
        )

        maximum_time = now + timedelta(
            days=MAX_DEPARTURE_DAYS
        )

        if value < minimum_time:

            raise serializers.ValidationError(
                "Departure time cannot be in the past."
            )

        if value > maximum_time:

            raise serializers.ValidationError(
                f"Departure time cannot be more than "
                f"{MAX_DEPARTURE_DAYS} days in advance."
            )

        return value

class RouteWeatherRequestSerializer(
    CheckpointRequestSerializer
):
    pass



class RouteRiskRequestSerializer(
    RouteWeatherRequestSerializer
):

    load_weight_lbs = serializers.FloatField(
        required=True,
        min_value=0,
    )

    def validate_load_weight_lbs(
        self,
        value,
    ):

        if not math.isfinite(value):

            raise serializers.ValidationError(
                "Load weight must be a finite number."
            )

        return value


class WeatherCorridorRequestSerializer(
    RouteRiskRequestSerializer
):
    pass

class RouteAnalysisRequestSerializer(
    RouteRiskRequestSerializer
):
    pass