import hashlib
import logging

from django.conf import settings
from django.core.cache import cache

from routes.constants import (
    GEOCODE_CACHE_TIMEOUT,
    GEOCODE_DEFAULT_LIMIT,
)

from routes.exceptions import (
    ExternalAPIConfigurationError,
    ExternalAPIError,
)

from routes.utils.http_client import make_request

logger = logging.getLogger(__name__)


class GeocodingService:

    @staticmethod
    def _generate_cache_key(
        query: str,
        limit: int,
    ) -> str:

        normalized_query = " ".join(query.lower().split())

        raw_key = f"{normalized_query}:{limit}"

        hashed_key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

        return f"geocode:{hashed_key}"

    @staticmethod
    def _normalize_feature(feature: dict) -> dict | None:

        geometry = feature.get("geometry", {})
        properties = feature.get("properties", {})

        coordinates = geometry.get("coordinates", [])

        if geometry.get("type") != "Point":
            return None

        if len(coordinates) < 2:
            return None

        longitude, latitude = coordinates[:2]

        return {
            "id": properties.get("gid"),
            "name": properties.get("name", ""),
            "label": properties.get("label", ""),
            "latitude": latitude,
            "longitude": longitude,
            "country": properties.get("country"),
            "region": properties.get("region"),
            "locality": properties.get("locality"),
            "postal_code": properties.get("postalcode"),
            "confidence": properties.get("confidence"),
        }

    @classmethod
    def search(
        cls,
        query: str,
        limit: int = GEOCODE_DEFAULT_LIMIT,
    ) -> list[dict]:

        query = " ".join(query.split())

        cache_key = cls._generate_cache_key(
            query,
            limit,
        )

        cached_results = cache.get(cache_key)

        if cached_results is not None:
            logger.debug("Geocoding cache hit")
            return cached_results

        if not settings.ORS_API_KEY:
            raise ExternalAPIConfigurationError()

        url = (
            f"{settings.ORS_BASE_URL.rstrip('/')}"
            "/pelias/v1/search"
)

        params = {
            "api_key": settings.ORS_API_KEY,
            "text": query,
            "size": limit,
        }

        response = make_request(
            method="GET",
            url=url,
            params=params,
        )

        if not isinstance(response, dict):
            raise ExternalAPIError()

        features = response.get("features")

        if not isinstance(features, list):
            raise ExternalAPIError()

        results = []

        for feature in features:
            normalized = cls._normalize_feature(feature)

            if normalized is not None:
                results.append(normalized)

        results = results[:limit]

        cache.set(
            cache_key,
            results,
            timeout=GEOCODE_CACHE_TIMEOUT,
        )

        logger.info(
            "Geocoding completed with %s results",
            len(results),
        )

        return results
