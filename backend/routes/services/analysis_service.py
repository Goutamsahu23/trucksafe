
import logging

from datetime import datetime

from time import perf_counter

from django.utils import timezone

from routes.constants import (
    ANALYSIS_VERSION,
    ANALYSIS_SAFETY_WARNING,
    ANALYSIS_ETA_WARNING,
    MAX_ROUTE_OPTIONS,
)

from routes.services.routing_service import (
    RoutingService,
)

from routes.services.checkpoint_service import (
    CheckpointService,
)

from routes.services.weather_service import (
    WeatherService,
)

from routes.services.risk_service import (
    RiskService,
)

from routes.services.recommendation_service import (
    RecommendationService,
)

from routes.utils.datetime_utils import (
    ensure_utc,
    format_utc_datetime,
)


logger = logging.getLogger(__name__)


class AnalysisService:

    @staticmethod
    def generate_routes(
        origin: dict,
        destination: dict,
    ) -> list[dict]:

        return RoutingService.generate_routes(
            origin=[
                origin["longitude"],
                origin["latitude"],
            ],

            destination=[
                destination["longitude"],
                destination["latitude"],
            ],
        )

    @classmethod
    def generate_routes_with_checkpoints(
        cls,
        origin: dict,
        destination: dict,
        departure_time: datetime,
        checkpoint_interval_miles: int,
    ) -> list[dict]:

        departure_time = ensure_utc(
            departure_time
        )

        routes = cls.generate_routes(
            origin=origin,

            destination=destination,
        )

        enriched_routes = []

        for route in routes:

            checkpoint_data = (
                CheckpointService.generate_checkpoints(
                    route=route,

                    departure_time=departure_time,

                    interval_miles=(
                        checkpoint_interval_miles
                    ),
                )
            )

            enriched_routes.append({
                **route,
                **checkpoint_data,
            })

        return enriched_routes

    @classmethod
    def generate_routes_with_weather(
        cls,
        origin: dict,
        destination: dict,
        departure_time: datetime,
        checkpoint_interval_miles: int,
    ) -> list[dict]:

        routes = (
            cls.generate_routes_with_checkpoints(
                origin=origin,

                destination=destination,

                departure_time=departure_time,

                checkpoint_interval_miles=(
                    checkpoint_interval_miles
                ),
            )
        )

        return WeatherService.enrich_routes(
            routes
        )

    @classmethod
    def generate_routes_with_risk(
        cls,
        origin: dict,
        destination: dict,
        departure_time: datetime,
        checkpoint_interval_miles: int,
        load_weight_lbs: float,
    ) -> list[dict]:

        routes = (
            cls.generate_routes_with_weather(
                origin=origin,

                destination=destination,

                departure_time=departure_time,

                checkpoint_interval_miles=(
                    checkpoint_interval_miles
                ),
            )
        )

        return RiskService.evaluate_routes(
            routes=routes,

            load_weight_lbs=load_weight_lbs,
        )

    @staticmethod
    def get_route_count_warnings(
        routes: list[dict],
    ) -> list[str]:

        if len(routes) < MAX_ROUTE_OPTIONS:

            return [
                f"Only {len(routes)} distinct "
                "truck route(s) could be generated."
            ]

        return []

    @classmethod
    def get_weather_warnings(
        cls,
        routes: list[dict],
    ) -> list[str]:

        warnings = []

        for route in routes:

            route_name = route.get(
                "name",
                route.get("id", "Route"),
            )

            coverage = route.get(
                "weather_coverage"
            )

            if coverage is not None:

                if not coverage["complete"]:

                    missing_count = coverage[
                        "missing_checkpoints"
                    ]

                    warnings.append(
                        f"{route_name} has "
                        f"{missing_count} checkpoint(s) "
                        "without valid weather data."
                    )

            if route.get("eta_method") == (
                "distance_proportional"
            ):

                warnings.append(
                    f"{route_name} uses "
                    "distance-proportional ETA "
                    "estimation."
                )

        return warnings

    @classmethod
    def get_risk_warnings(
        cls,
        routes: list[dict],
    ) -> list[str]:

        warnings = []

        for route in routes:

            route_name = route.get(
                "name",
                route.get("id", "Route"),
            )

            route_recommendation = route.get(
                "recommendation",
                {},
            )

            reasons = route_recommendation.get(
                "exclusion_reasons",
                [],
            )

            # Fall back to the existing risk summary.

            if not reasons:

                reasons = route.get(
                    "risk_summary",
                    {},
                ).get(
                    "exclusion_reasons",
                    [],
                )

            for reason in reasons:

                warnings.append(
                    f"{route_name}: {reason}"
                )

        return warnings

    @classmethod
    def analyze(
        cls,
        origin: dict,
        destination: dict,
        departure_time: datetime,
        checkpoint_interval_miles: int,
        load_weight_lbs: float,
    ) -> dict:

        started_at = perf_counter()

        departure_time = ensure_utc(
            departure_time
        )

        # Step 1: Routing, checkpoints,
        # weather and risk calculation.

        risk_routes = (
            cls.generate_routes_with_risk(
                origin=origin,

                destination=destination,

                departure_time=departure_time,

                checkpoint_interval_miles=(
                    checkpoint_interval_miles
                ),

                load_weight_lbs=load_weight_lbs,
            )
        )

        # Step 2: Route recommendation.
        # Preserve our nested response contract.

        result = (
            RecommendationService.recommend_routes(
                risk_routes
            )
        )

        evaluated_routes = result["routes"]

        recommendation = result[
            "recommendation"
        ]

        recommended_route_id = recommendation[
            "recommended_route_id"
        ]

        eligible_route_count = recommendation[
            "eligible_route_count"
        ]

        # Step 3: Aggregate warnings.

        warnings = []

        warnings.extend(
            cls.get_route_count_warnings(
                evaluated_routes
            )
        )

        warnings.extend(
            cls.get_weather_warnings(
                evaluated_routes
            )
        )

        warnings.extend(
            cls.get_risk_warnings(
                evaluated_routes
            )
        )

        if recommended_route_id is None:

            warnings.append(
                recommendation.get("explanation")
                or "No eligible route was found."
            )

        else:

            selected_route = next(
                (
                    route
                    for route in evaluated_routes

                    if route["id"]
                    == recommended_route_id
                ),

                None,
            )

            if selected_route is not None:

                risk_miles = selected_route[
                    "risk_summary"
                ]["risk_miles"]

                if risk_miles["severe"] > 0:

                    warnings.append(
                        "The recommended route "
                        "still contains severe-risk "
                        "segments."
                    )

                if risk_miles["high"] > 0:

                    warnings.append(
                        "The recommended route "
                        "contains high-risk segments."
                    )

        warnings.extend(
            result.get("warnings") or []
        )

        warnings.extend(
            recommendation.get("warnings") or []
        )

        warnings.extend([
            ANALYSIS_SAFETY_WARNING,

            ANALYSIS_ETA_WARNING,
        ])

        # Remove duplicate warnings.

        warnings = list(
            dict.fromkeys(warnings)
        )

        processing_time_ms = round(
            (perf_counter() - started_at) * 1000
        )

        logger.info(
            "Route analysis completed: "
            "routes=%s eligible=%s "
            "recommended=%s duration_ms=%s",

            len(evaluated_routes),

            eligible_route_count,

            recommended_route_id,

            processing_time_ms,
        )

        return {
            "origin": origin,

            "destination": destination,

            "departure_time": (
                format_utc_datetime(
                    departure_time
                )
            ),

            "checkpoint_interval_miles": (
                checkpoint_interval_miles
            ),

            "load_weight_lbs": load_weight_lbs,

            "route_count": len(
                evaluated_routes
            ),

            "eligible_route_count": (
                eligible_route_count
            ),

            "recommended_route_id": (
                recommended_route_id
            ),

            "routes": evaluated_routes,

            "recommendation": recommendation,

            "warnings": warnings,

            "metadata": {
                "analysis_version": (
                    ANALYSIS_VERSION
                ),

                "generated_at": (
                    format_utc_datetime(
                        timezone.now()
                    )
                ),

                "processing_time_ms": (
                    processing_time_ms
                ),
            },
        }
