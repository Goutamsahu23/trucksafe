
import hashlib
import json
import logging
import math

from django.conf import settings
from django.core.cache import cache

from routes.constants import (
    ROUTING_PROFILE,
    ROUTE_CACHE_TIMEOUT,
    MAX_ROUTE_OPTIONS,
    ALTERNATIVE_ROUTE_MAX_DISTANCE_METERS,
    ALTERNATIVE_ROUTE_WEIGHT_FACTOR,
    ALTERNATIVE_ROUTE_SHARE_FACTOR,
    MAX_FALLBACK_ATTEMPTS,
    MAX_ROUTE_DETOUR_FACTOR,
    MIN_WAYPOINT_OFFSET_METERS,
    MAX_WAYPOINT_OFFSET_METERS,
    WAYPOINT_OFFSET_RATIO,
)

from routes.exceptions import (
    ExternalAPIError,
    ExternalAPIConfigurationError,
    RouteNotFoundError,
)

from routes.utils.http_client import make_request

from routes.utils.conversions import (
    meters_to_miles,
    format_duration,
)

from routes.utils.geometry import (
    calculate_distance_meters,
    generate_offset_waypoint,
    are_routes_duplicate,
)


logger = logging.getLogger(__name__)


class RoutingService:

    @staticmethod
    def _generate_cache_key(
        origin: list,
        destination: list,
    ) -> str:

        payload = {
            "origin": origin,
            "destination": destination,
            "profile": ROUTING_PROFILE,
            "version": 2,
        }

        raw_key = json.dumps(
            payload,
            sort_keys=True,
        )

        hashed_key = hashlib.sha256(
            raw_key.encode("utf-8")
        ).hexdigest()

        return f"routing:{hashed_key}"

    @staticmethod
    def _request_routes(
        coordinates: list,
        alternatives: bool = False,
        radiuses: list | None = None,
    ) -> list:

        if not settings.ORS_API_KEY:
            raise ExternalAPIConfigurationError()

        url = (
            f"{settings.ORS_BASE_URL.rstrip('/')}"
            f"/openrouteservice/v2/directions/"
            f"{ROUTING_PROFILE}/geojson"
        )

        headers = {
            "Authorization": settings.ORS_API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/geo+json",
        }

        payload = {
            "coordinates": coordinates,
            "instructions": True,
            "units": "m",
        }

        if alternatives:
            payload["alternative_routes"] = {
                "target_count": MAX_ROUTE_OPTIONS,
                "weight_factor": (
                    ALTERNATIVE_ROUTE_WEIGHT_FACTOR
                ),
                "share_factor": (
                    ALTERNATIVE_ROUTE_SHARE_FACTOR
                ),
            }

        if radiuses is not None:
            payload["radiuses"] = radiuses

        response = make_request(
            method="POST",
            url=url,
            headers=headers,
            json=payload,
        )

        if not isinstance(response, dict):
            raise ExternalAPIError()

        features = response.get("features")

        if not isinstance(features, list):
            raise ExternalAPIError()

        return features

    @staticmethod
    def _normalize_feature(
        feature: dict,
    ) -> dict | None:

        geometry = feature.get("geometry", {})
        properties = feature.get("properties", {})

        coordinates = geometry.get(
            "coordinates",
            [],
        )

        summary = properties.get("summary", {})

        distance = summary.get("distance")
        duration = summary.get("duration")

        if geometry.get("type") != "LineString":
            return None

        if len(coordinates) < 2:
            return None

        if not isinstance(distance, (int, float)):
            return None

        if not isinstance(duration, (int, float)):
            return None

        if (
            not math.isfinite(distance)
            or not math.isfinite(duration)
            or distance <= 0
            or duration <= 0
        ):
            return None

        steps = []

        for segment in properties.get("segments", []):
            for step in segment.get("steps", []):

                steps.append({
                    "distance_meters": step.get(
                        "distance", 0
                    ),
                    "duration_seconds": step.get(
                        "duration", 0
                    ),
                    "instruction": step.get(
                        "instruction", ""
                    ),
                    "name": step.get("name", ""),
                    "way_points": step.get(
                        "way_points", []
                    ),
                })

        return {
            "distance_meters": distance,
            "distance_miles": round(
                meters_to_miles(distance), 2
            ),
            "duration_seconds": duration,
            "duration_formatted": format_duration(
                duration
            ),
            "geometry": {
                "type": "LineString",
                "coordinates": coordinates,
            },
            "steps": steps,
        }

    @classmethod
    def _add_unique_routes(
        cls,
        routes: list,
        features: list,
        primary_distance: float | None = None,
    ) -> None:

        for feature in features:

            if len(routes) >= MAX_ROUTE_OPTIONS:
                break

            route = cls._normalize_feature(feature)

            if route is None:
                continue

            if primary_distance is not None:
                maximum_distance = (
                    primary_distance
                    * MAX_ROUTE_DETOUR_FACTOR
                )

                if (
                    route["distance_meters"]
                    > maximum_distance
                ):
                    continue

            is_duplicate = any(
                are_routes_duplicate(
                    existing["geometry"]["coordinates"],
                    route["geometry"]["coordinates"],
                )
                for existing in routes
            )

            if not is_duplicate:
                routes.append(route)

    @staticmethod
    def _is_rejected_request(error) -> bool:

        return getattr(
            error,
            "upstream_status",
            None,
        ) in (400, 404, 422)

    @classmethod
    def _generate_fallback_routes(
        cls,
        origin: list,
        destination: list,
        routes: list,
    ) -> None:

        direct_distance = calculate_distance_meters(
            origin,
            destination,
        )

        base_offset = min(
            MAX_WAYPOINT_OFFSET_METERS,
            max(
                MIN_WAYPOINT_OFFSET_METERS,
                direct_distance * WAYPOINT_OFFSET_RATIO,
            ),
        )

        # Try midpoint alternatives first, then look for roads that
        # diverge earlier or later in the trip.
        attempts = [
            (0.5, 1, 1.0),
            (0.5, -1, 1.0),
            (0.5, 1, 0.5),
            (0.5, -1, 0.5),
            (0.25, 1, 1.0),
            (0.25, -1, 1.0),
            (0.75, 1, 1.0),
            (0.75, -1, 1.0),
        ]

        primary_distance = routes[0]["distance_meters"]

        for fraction, side, multiplier in attempts[
            :MAX_FALLBACK_ATTEMPTS
        ]:

            if len(routes) >= MAX_ROUTE_OPTIONS:
                break

            waypoint = generate_offset_waypoint(
                origin=origin,
                destination=destination,
                offset_meters=base_offset * multiplier,
                side=side,
                fraction=fraction,
            )

            try:
                features = cls._request_routes(
                    coordinates=[
                        origin,
                        waypoint,
                        destination,
                    ],
                    radiuses=[1000, 5000, 1000],
                )

                cls._add_unique_routes(
                    routes=routes,
                    features=features,
                    primary_distance=primary_distance,
                )

            except ExternalAPIError as error:

                if not cls._is_rejected_request(error):
                    raise

                logger.warning(
                    "Fallback waypoint rejected"
                )

    @classmethod
    def generate_routes(
        cls,
        origin: list,
        destination: list,
    ) -> list:

        cache_key = cls._generate_cache_key(
            origin,
            destination,
        )

        cached_routes = cache.get(cache_key)

        if cached_routes is not None:
            logger.debug("Routing cache hit")
            return cached_routes

        routes = []

        # 1. Generate the primary truck route
        try:
            primary_features = cls._request_routes(
                coordinates=[origin, destination],
            )

        except ExternalAPIError as error:

            if getattr(
                error,
                "upstream_status",
                None,
            ) == 404:
                raise RouteNotFoundError() from None

            raise

        cls._add_unique_routes(
            routes,
            primary_features,
        )

        if not routes:
            raise RouteNotFoundError()

        primary_distance = routes[0]["distance_meters"]

        # 2. Try native alternative routes
        if (
            primary_distance
            <= ALTERNATIVE_ROUTE_MAX_DISTANCE_METERS
            and len(routes) < MAX_ROUTE_OPTIONS
        ):

            try:
                alternative_features = cls._request_routes(
                    coordinates=[origin, destination],
                    alternatives=True,
                )

                cls._add_unique_routes(
                    routes,
                    alternative_features,
                    primary_distance,
                )

            except ExternalAPIError as error:

                if not cls._is_rejected_request(error):
                    raise

                logger.warning(
                    "Native alternative routing rejected"
                )

        # 3. Generate waypoint-based alternatives
        if len(routes) < MAX_ROUTE_OPTIONS:

            cls._generate_fallback_routes(
                origin,
                destination,
                routes,
            )

        # 4. Sort by estimated travel duration
        routes.sort(
            key=lambda route: route["duration_seconds"]
        )

        # 5. Assign route identifiers
        for index, route in enumerate(routes, start=1):

            route["id"] = f"route_{index}"
            route["name"] = f"Route {index}"

        # 6. Cache normalized routes
        cache.set(
            cache_key,
            routes,
            timeout=ROUTE_CACHE_TIMEOUT,
        )

        logger.info(
            "Generated %s unique truck routes",
            len(routes),
        )

        return routes
