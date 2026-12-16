
from rest_framework import serializers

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
