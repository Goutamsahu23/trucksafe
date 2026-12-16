
from unittest.mock import patch

import pytest

from django.core.cache import cache
from rest_framework.test import APIClient

from routes.services.geocoding_service import GeocodingService
from routes.exceptions import ExternalAPIRateLimitError


MOCK_RESPONSE = {
    "type": "FeatureCollection",
    "features": [
        {
            "geometry": {
                "type": "Point",
                "coordinates": [-87.6298, 41.8781],
            },
            "properties": {
                "gid": "test:chicago",
                "name": "Chicago",
                "label": "Chicago, IL, USA",
                "country": "United States",
                "region": "Illinois",
                "confidence": 0.95,
            },
        }
    ],
}


@pytest.fixture(autouse=True)
def configure_test_environment(settings):
    settings.ORS_API_KEY = "test-api-key"

    cache.clear()

    yield

    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@patch("routes.services.geocoding_service.make_request")
def test_geocoding_success(mock_request, client):

    mock_request.return_value = MOCK_RESPONSE

    response = client.get(
        "/api/geocode/",
        {"query": "Chicago"},
    )

    assert response.status_code == 200
    assert response.data["count"] == 1

    location = response.data["results"][0]

    assert location["name"] == "Chicago"
    assert location["latitude"] == 41.8781
    assert location["longitude"] == -87.6298

    mock_request.assert_called_once()


@patch("routes.services.geocoding_service.make_request")
def test_geocoding_cache(mock_request):

    mock_request.return_value = MOCK_RESPONSE

    first_result = GeocodingService.search("Chicago")

    second_result = GeocodingService.search("chicago")

    assert first_result == second_result

    mock_request.assert_called_once()


def test_missing_query(client):

    response = client.get("/api/geocode/")

    assert response.status_code == 400


def test_short_query(client):

    response = client.get(
        "/api/geocode/",
        {"query": "NY"},
    )

    assert response.status_code == 400


def test_invalid_limit(client):

    response = client.get(
        "/api/geocode/",
        {
            "query": "Chicago",
            "limit": 100,
        },
    )

    assert response.status_code == 400


@patch("routes.services.geocoding_service.make_request")
def test_no_results(mock_request, client):

    mock_request.return_value = {
        "type": "FeatureCollection",
        "features": [],
    }

    response = client.get(
        "/api/geocode/",
        {"query": "unknown-location"},
    )

    assert response.status_code == 200
    assert response.data["count"] == 0
    assert response.data["results"] == []


@patch("routes.services.geocoding_service.make_request")
def test_external_rate_limit(mock_request, client):

    mock_request.side_effect = ExternalAPIRateLimitError()

    response = client.get(
        "/api/geocode/",
        {"query": "Chicago"},
    )

    assert response.status_code == 503
