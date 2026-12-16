
import logging

from django.db import connection, DatabaseError
from django.utils import timezone

from routes.serializers import GeocodeQuerySerializer
from routes.services.geocoding_service import GeocodingService
from routes.throttles import GeocodeRateThrottle


from routes.serializers import RouteRequestSerializer

from routes.services.routing_service import RoutingService

from routes.throttles import RouteAnalysisRateThrottle

from routes.constants import MAX_ROUTE_OPTIONS

from rest_framework.decorators import (
    api_view,
    throttle_classes,
)
from rest_framework.response import Response
from rest_framework import status


from routes.serializers import (
    CheckpointRequestSerializer,
)

from routes.services.checkpoint_service import (
    CheckpointService,
)

from routes.serializers import (
    RouteWeatherRequestSerializer,
)

from routes.services.weather_service import (
    WeatherService,
)

from routes.serializers import (
    RouteRiskRequestSerializer,
)

from routes.services.risk_service import (
    RiskService,
)

from routes.services.recommendation_service import (
    RecommendationService,
)


from routes.serializers import (
    WeatherCorridorRequestSerializer,
)

from routes.services.heatmap_service import (
    HeatmapService,
)

from routes.throttles import (
    WeatherCorridorRateThrottle,
)

logger = logging.getLogger(__name__)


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
                "timestamp": timezone.now().isoformat(),
            },
            status=status.HTTP_200_OK,
        )

    except DatabaseError:
        logger.exception("Database health check failed")

        return Response(
            {
                "status": "unhealthy",
                "service": "TruckSafe API",
                "database": "disconnected",
                "timestamp": timezone.now().isoformat(),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )




@api_view(["GET"])
@throttle_classes([GeocodeRateThrottle])
def geocode_search(request):

    serializer = GeocodeQuerySerializer(
        data=request.query_params
    )

    serializer.is_valid(raise_exception=True)

    query = serializer.validated_data["query"]
    limit = serializer.validated_data["limit"]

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




@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def generate_routes(request):

    serializer = RouteRequestSerializer(
        data=request.data
    )

    serializer.is_valid(raise_exception=True)

    origin = serializer.validated_data["origin"]

    destination = serializer.validated_data[
        "destination"
    ]

    routes = RoutingService.generate_routes(
        origin=[
            origin["longitude"],
            origin["latitude"],
        ],
        destination=[
            destination["longitude"],
            destination["latitude"],
        ],
    )

    warnings = []

    if len(routes) < MAX_ROUTE_OPTIONS:
        warnings.append(
            f"Only {len(routes)} distinct truck "
            "route(s) could be generated."
        )

    return Response(
        {
            "origin": origin,
            "destination": destination,
            "route_count": len(routes),
            "routes": routes,
            "warnings": warnings,
        },
        status=status.HTTP_200_OK,
    )



@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def generate_checkpoints(request):

    serializer = CheckpointRequestSerializer(
        data=request.data
    )

    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data

    origin = data["origin"]

    destination = data["destination"]

    departure_time = data["departure_time"]

    interval_miles = data[
        "checkpoint_interval_miles"
    ]

    routes = RoutingService.generate_routes(
        origin=[
            origin["longitude"],
            origin["latitude"],
        ],
        destination=[
            destination["longitude"],
            destination["latitude"],
        ],
    )

    enriched_routes = []

    for route in routes:

        checkpoint_data = (
            CheckpointService.generate_checkpoints(
                route=route,
                departure_time=departure_time,
                interval_miles=interval_miles,
            )
        )

        enriched_routes.append({
            **route,
            **checkpoint_data,
        })

    warnings = []

    if len(enriched_routes) < MAX_ROUTE_OPTIONS:

        warnings.append(
            f"Only {len(enriched_routes)} distinct "
            "truck route(s) could be generated."
        )

    return Response(
        {
            "origin": origin,
            "destination": destination,

            "checkpoint_interval_miles": (
                interval_miles
            ),

            "route_count": len(enriched_routes),

            "routes": enriched_routes,

            "warnings": warnings,
        },
        status=status.HTTP_200_OK,
    )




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

    origin = data["origin"]

    destination = data["destination"]

    departure_time = data["departure_time"]

    interval_miles = data[
        "checkpoint_interval_miles"
    ]

    routes = RoutingService.generate_routes(
        origin=[
            origin["longitude"],
            origin["latitude"],
        ],

        destination=[
            destination["longitude"],
            destination["latitude"],
        ],
    )

    routes_with_checkpoints = []

    for route in routes:

        checkpoint_data = (
            CheckpointService.generate_checkpoints(
                route=route,
                departure_time=departure_time,
                interval_miles=interval_miles,
            )
        )

        routes_with_checkpoints.append({
            **route,
            **checkpoint_data,
        })

    weather_routes = WeatherService.enrich_routes(
        routes_with_checkpoints
    )

    warnings = []

    if len(weather_routes) < MAX_ROUTE_OPTIONS:

        warnings.append(
            f"Only {len(weather_routes)} distinct "
            "truck route(s) could be generated."
        )

    for route in weather_routes:

        coverage = route["weather_coverage"]

        if not coverage["complete"]:

            warnings.append(
                f"{route['name']} has "
                f"{coverage['missing_checkpoints']} "
                "checkpoint(s) without valid weather data."
            )

    return Response(
        {
            "origin": origin,

            "destination": destination,

            "checkpoint_interval_miles": interval_miles,

            "route_count": len(weather_routes),

            "routes": weather_routes,

            "warnings": warnings,
        },

        status=status.HTTP_200_OK,
    )




@api_view(["POST"])
@throttle_classes([RouteAnalysisRateThrottle])
def generate_route_risk(request):

    serializer = RouteRiskRequestSerializer(
        data=request.data
    )

    serializer.is_valid(
        raise_exception=True
    )

    data = serializer.validated_data

    origin = data["origin"]

    destination = data["destination"]

    departure_time = data["departure_time"]

    interval_miles = data[
        "checkpoint_interval_miles"
    ]

    load_weight_lbs = data[
        "load_weight_lbs"
    ]

    # Step 1: Generate truck routes.

    routes = RoutingService.generate_routes(
        origin=[
            origin["longitude"],
            origin["latitude"],
        ],

        destination=[
            destination["longitude"],
            destination["latitude"],
        ],
    )

    # Step 2: Generate checkpoints and ETAs.

    routes_with_checkpoints = []

    for route in routes:

        checkpoint_data = (
            CheckpointService.generate_checkpoints(
                route=route,

                departure_time=departure_time,

                interval_miles=interval_miles,
            )
        )

        routes_with_checkpoints.append({
            **route,

            **checkpoint_data,
        })

    # Step 3: Fetch weather forecasts.

    weather_routes = WeatherService.enrich_routes(
        routes_with_checkpoints
    )

    # Step 4: Evaluate route risks.

    risk_routes = RiskService.evaluate_routes(
        routes=weather_routes,

        load_weight_lbs=load_weight_lbs,
    )

    # Step 5: Rank and recommend routes.

    result = RecommendationService.recommend_routes(
        risk_routes
    )

    evaluated_routes = result["routes"]

    recommendation = result["recommendation"]

    warnings = []

    if len(evaluated_routes) < MAX_ROUTE_OPTIONS:

        warnings.append(
            f"Only {len(evaluated_routes)} distinct "
            "truck route(s) could be generated."
        )

    for route in evaluated_routes:

        route_name = route.get(
            "name",
            route["id"],
        )

        route_recommendation = route[
            "recommendation"
        ]

        for reason in route_recommendation[
            "exclusion_reasons"
        ]:

            warnings.append(
                f"{route_name}: {reason}"
            )

    if recommendation[
        "recommended_route_id"
    ] is None:

        warnings.append(
            recommendation["explanation"]
        )

    warnings.append(
        "Recommendations are based on sampled "
        "weather forecasts and project-defined "
        "risk rules. Always verify official road "
        "conditions and weather advisories."
    )

    return Response(
        {
            "origin": origin,

            "destination": destination,

            "departure_time": (
                departure_time.isoformat()
            ),

            "checkpoint_interval_miles": (
                interval_miles
            ),

            "load_weight_lbs": load_weight_lbs,

            "route_count": len(evaluated_routes),

            "eligible_route_count": recommendation[
                "eligible_route_count"
            ],

            "recommended_route_id": recommendation[
                "recommended_route_id"
            ],

            "routes": evaluated_routes,

            "recommendation": recommendation,

            "warnings": list(
                dict.fromkeys(warnings)
            ),
        },

        status=status.HTTP_200_OK,
    )



@api_view(["POST"])
@throttle_classes([WeatherCorridorRateThrottle])
def generate_weather_corridor(request):

    serializer = WeatherCorridorRequestSerializer(
        data=request.data
    )

    serializer.is_valid(
        raise_exception=True
    )

    data = serializer.validated_data

    origin = data["origin"]

    destination = data["destination"]

    departure_time = data["departure_time"]

    load_weight_lbs = data["load_weight_lbs"]

    routes = RoutingService.generate_routes(
        origin=[
            origin["longitude"],
            origin["latitude"],
        ],

        destination=[
            destination["longitude"],
            destination["latitude"],
        ],
    )

    corridor = HeatmapService.generate_corridor(
        routes=routes,

        departure_time=departure_time,

        load_weight_lbs=load_weight_lbs,
    )

    warnings = list(
        corridor["warnings"]
    )

    if len(routes) < MAX_ROUTE_OPTIONS:

        warnings.append(
            f"Only {len(routes)} distinct "
            "truck route(s) could be generated."
        )

    return Response(
        {
            "origin": origin,

            "destination": destination,

            "route_count": len(routes),

            **corridor,

            "warnings": warnings,
        },

        status=status.HTTP_200_OK,
    )
