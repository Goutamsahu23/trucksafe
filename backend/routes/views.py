
import logging
from datetime import datetime, timedelta

from django.core import signing
from django.db import connection, DatabaseError
from django.utils import timezone

from rest_framework.decorators import (
    api_view,
    throttle_classes,
)

from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError

from routes.utils.datetime_utils import ensure_utc, format_utc_datetime

from routes.serializers import (
    GeocodeQuerySerializer,
    RouteRequestSerializer,
    CheckpointRequestSerializer,
    RouteWeatherRequestSerializer,
    RouteAnalysisRequestSerializer,
    WeatherCorridorRequestSerializer,
)

from routes.throttles import (
    GeocodeRateThrottle,
    RouteAnalysisRateThrottle,
    WeatherCorridorRateThrottle,
)

from routes.services.geocoding_service import (
    GeocodingService,
)

from routes.services.analysis_service import (
    AnalysisService,
)

from routes.services.heatmap_service import (
    HeatmapService,
)


logger = logging.getLogger(__name__)
CORRIDOR_SNAPSHOT_SALT = "trucksafe.weather-corridor.v1"
CORRIDOR_SNAPSHOT_MAX_AGE = timedelta(days=8)


# Health check API

@api_view(["GET"])
@throttle_classes([])
def health_check(request):

    try:

        with connection.cursor() as cursor:

            cursor.execute("SELECT 1")

            cursor.fetchone()

        return Response(
            {
                "status": "healthy",

                "service": "TruckSafe API",

                "version": "1.0.0",

                "database": "connected",

                "timestamp": (
                    timezone.now().isoformat()
                ),
            },

            status=status.HTTP_200_OK,
        )

    except DatabaseError:

        logger.exception(
            "Database health check failed"
        )

        return Response(
            {
                "status": "unhealthy",

                "service": "TruckSafe API",

                "database": "disconnected",

                "timestamp": (
                    timezone.now().isoformat()
                ),
            },

            status=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
        )


# Geocoding API

@api_view(["GET"])
@throttle_classes([GeocodeRateThrottle])
def geocode_search(request):

    serializer = GeocodeQuerySerializer(
        data=request.query_params
    )

    serializer.is_valid(
        raise_exception=True
    )

    query = serializer.validated_data[
        "query"
    ]

    limit = serializer.validated_data[
        "limit"
    ]

    results = GeocodingService.search(
        query=query,

        limit=limit,
    )

    return Response(
        {
            "query": query,

            "count": len(results),

            "results": results,
        },

        status=status.HTTP_200_OK,
    )


# Truck routing API

@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def generate_routes(request):

    serializer = RouteRequestSerializer(
        data=request.data
    )

    serializer.is_valid(
        raise_exception=True
    )

    data = serializer.validated_data

    routes = AnalysisService.generate_routes(
        origin=data["origin"],

        destination=data["destination"],
    )

    return Response(
        {
            "origin": data["origin"],

            "destination": data["destination"],

            "route_count": len(routes),

            "routes": routes,

            "warnings": (
                AnalysisService.get_route_count_warnings(
                    routes
                )
            ),
        },

        status=status.HTTP_200_OK,
    )


# Checkpoint generation API

@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def generate_checkpoints(request):

    serializer = CheckpointRequestSerializer(
        data=request.data
    )

    serializer.is_valid(
        raise_exception=True
    )

    data = serializer.validated_data

    routes = (
        AnalysisService.generate_routes_with_checkpoints(
            origin=data["origin"],

            destination=data["destination"],

            departure_time=data[
                "departure_time"
            ],

            checkpoint_interval_miles=data[
                "checkpoint_interval_miles"
            ],
        )
    )

    return Response(
        {
            "origin": data["origin"],

            "destination": data["destination"],

            "checkpoint_interval_miles": data[
                "checkpoint_interval_miles"
            ],

            "route_count": len(routes),

            "routes": routes,

            "warnings": (
                AnalysisService.get_route_count_warnings(
                    routes
                )
            ),
        },

        status=status.HTTP_200_OK,
    )


# Route weather API

@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def generate_route_weather(request):

    serializer = RouteWeatherRequestSerializer(
        data=request.data
    )

    serializer.is_valid(
        raise_exception=True
    )

    data = serializer.validated_data

    routes = (
        AnalysisService.generate_routes_with_weather(
            origin=data["origin"],

            destination=data["destination"],

            departure_time=data[
                "departure_time"
            ],

            checkpoint_interval_miles=data[
                "checkpoint_interval_miles"
            ],
        )
    )

    warnings = (
        AnalysisService.get_route_count_warnings(
            routes
        )
    )

    warnings.extend(
        AnalysisService.get_weather_warnings(
            routes
        )
    )

    return Response(
        {
            "origin": data["origin"],

            "destination": data["destination"],

            "checkpoint_interval_miles": data[
                "checkpoint_interval_miles"
            ],

            "route_count": len(routes),

            "routes": routes,

            "warnings": warnings,
        },

        status=status.HTTP_200_OK,
    )


# Complete route analysis API

@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def analyze_routes(request):

    serializer = RouteAnalysisRequestSerializer(
        data=request.data
    )

    serializer.is_valid(
        raise_exception=True
    )

    data = serializer.validated_data
    result = AnalysisService.analyze(**data)
    result["corridor_snapshot"] = signing.dumps(
        {
            "origin": data["origin"],
            "destination": data["destination"],
            "departure_time": format_utc_datetime(data["departure_time"]),
            "load_weight_lbs": data["load_weight_lbs"],
            "routes": [{"geometry": route["geometry"]} for route in result["routes"]],
        },
        salt=CORRIDOR_SNAPSHOT_SALT,
        compress=True,
    )

    return Response(
        result,

        status=status.HTTP_200_OK,
    )


# Backward-compatible view name.
# Existing risk and recommendation URLs
# will continue to work.

generate_route_risk = analyze_routes


# Weather corridor API

@api_view(["POST"])
@throttle_classes([WeatherCorridorRateThrottle])
def generate_weather_corridor(request):

    if isinstance(request.data, dict) and "snapshot" in request.data:
        token = request.data["snapshot"]
        if not isinstance(token, str) or not token:
            raise ValidationError({"snapshot": "Provide a valid route analysis snapshot."})
        try:
            data = signing.loads(
                token, salt=CORRIDOR_SNAPSHOT_SALT, max_age=CORRIDOR_SNAPSHOT_MAX_AGE
            )
        except signing.BadSignature:
            raise ValidationError({"snapshot": "Route analysis expired or is invalid. Analyze the trip again."}) from None
        data["departure_time"] = ensure_utc(datetime.fromisoformat(data["departure_time"]))
        routes = data["routes"]
    else:
        # Existing clients can still request an independent corridor.
        serializer = WeatherCorridorRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        routes = AnalysisService.generate_routes(
            origin=data["origin"], destination=data["destination"]
        )

    corridor = HeatmapService.generate_corridor(
        routes=routes,

        departure_time=data[
            "departure_time"
        ],

        load_weight_lbs=data[
            "load_weight_lbs"
        ],
    )

    warnings = list(
        corridor["warnings"]
    )

    warnings.extend(
        AnalysisService.get_route_count_warnings(
            routes
        )
    )

    return Response(
        {
            "origin": data["origin"],

            "destination": data["destination"],

            "route_count": len(routes),

            **corridor,

            "warnings": list(
                dict.fromkeys(warnings)
            ),
        },

        status=status.HTTP_200_OK,
    )
