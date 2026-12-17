
from unittest.mock import patch

import httpx
import pytest

from django.core.cache import cache
from rest_framework.test import APIClient

from routes.services.routing_service import RoutingService

from routes.utils.geometry import (
    calculate_distance_meters,
    generate_offset_waypoint,
    are_routes_duplicate,
)

from routes.utils.conversions import (
    meters_to_miles,
    format_duration,
)

from routes.constants import MAX_FALLBACK_ATTEMPTS
from routes.exceptions import RouteNotFoundError


ORIGIN = [-87.6298, 41.8781]

DESTINATION = [-83.0458, 42.3314]


def make_feature(
    coordinates,
    distance=455000,
    duration=18000,
):

    return {
        "type": "Feature",
        "geometry": {
            "type": "LineString",
            "coordinates": coordinates,
        },
        "properties": {
            "summary": {
                "distance": distance,
                "duration": duration,
            },
            "segments": [],
        },
    }


PRIMARY_FEATURE = make_feature([
    ORIGIN,
    [-85.5, 41.9],
    DESTINATION,
])


ALTERNATIVE_FEATURE = make_feature(
    [
        ORIGIN,
        [-85.5, 42.5],
        DESTINATION,
    ],
    distance=480000,
    duration=19500,
)


REQUEST_BODY = {
    "origin": {
        "label": "Chicago",
        "latitude": ORIGIN[1],
        "longitude": ORIGIN[0],
    },
    "destination": {
        "label": "Detroit",
        "latitude": DESTINATION[1],
        "longitude": DESTINATION[0],
    },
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


def test_meters_to_miles():

    assert meters_to_miles(1609.344) == pytest.approx(1)


def test_format_duration():

    assert format_duration(19800) == "5h 30m"


def test_geographic_distance():

    distance = calculate_distance_meters(
        ORIGIN,
        DESTINATION,
    )

    assert distance > 0


def test_offset_waypoint():

    waypoint = generate_offset_waypoint(
        ORIGIN,
        DESTINATION,
        offset_meters=10000,
        side=1,
    )

    assert len(waypoint) == 2

    assert -180 <= waypoint[0] <= 180

    assert -90 <= waypoint[1] <= 90


def test_duplicate_route_detection():

    coordinates = PRIMARY_FEATURE[
        "geometry"
    ]["coordinates"]

    assert are_routes_duplicate(
        coordinates,
        coordinates,
    )


def test_distinct_route_detection():

    assert not are_routes_duplicate(
        PRIMARY_FEATURE["geometry"]["coordinates"],
        ALTERNATIVE_FEATURE["geometry"]["coordinates"],
    )


@patch.object(RoutingService, "_request_routes")
def test_generate_routes(mock_request):

    mock_request.return_value = [
        PRIMARY_FEATURE,
        ALTERNATIVE_FEATURE,
    ]

    routes = RoutingService.generate_routes(
        ORIGIN,
        DESTINATION,
    )

    assert len(routes) == 2

    assert routes[0]["id"] == "route_1"

    assert routes[0]["distance_meters"] == 455000

    assert routes[0]["duration_seconds"] == 18000


@patch.object(RoutingService, "_request_routes")
def test_route_caching(mock_request):

    mock_request.return_value = [
        PRIMARY_FEATURE,
    ]

    first = RoutingService.generate_routes(
        ORIGIN,
        DESTINATION,
    )

    initial_calls = mock_request.call_count

    second = RoutingService.generate_routes(
        ORIGIN,
        DESTINATION,
    )

    assert first == second

    assert mock_request.call_count == initial_calls


@patch.object(RoutingService, "_request_routes")
def test_no_routes(mock_request):

    mock_request.return_value = []

    with pytest.raises(RouteNotFoundError):

        RoutingService.generate_routes(
            ORIGIN,
            DESTINATION,
        )


@patch.object(RoutingService, "_request_routes")
def test_fallback_request_limit(mock_request):

    mock_request.return_value = [
        PRIMARY_FEATURE,
    ]

    routes = RoutingService.generate_routes(
        ORIGIN,
        DESTINATION,
    )

    assert len(routes) == 1

    assert mock_request.call_count == 1 + MAX_FALLBACK_ATTEMPTS


@patch.object(RoutingService, "_request_routes")
def test_routing_endpoint(mock_request, client):

    mock_request.return_value = [
        PRIMARY_FEATURE,
        ALTERNATIVE_FEATURE,
    ]

    response = client.post(
        "/api/routes/generate/",
        REQUEST_BODY,
        format="json",
    )

    assert response.status_code == 200

    assert response.data["route_count"] == 2

    assert len(response.data["warnings"]) == 1


def test_identical_locations(client):

    response = client.post(
        "/api/routes/generate/",
        {
            "origin": REQUEST_BODY["origin"],
            "destination": REQUEST_BODY["origin"],
        },
        format="json",
    )

    assert response.status_code == 400


def test_invalid_coordinates(client):

    response = client.post(
        "/api/routes/generate/",
        {
            "origin": {
                "latitude": 120,
                "longitude": -87.6298,
            },
            "destination": REQUEST_BODY["destination"],
        },
        format="json",
    )

    assert response.status_code == 400


def test_missing_locations(client):

    response = client.post(
        "/api/routes/generate/",
        {},
        format="json",
    )

    assert response.status_code == 400


def test_provider_timeout_returns_gateway_timeout(client):
    with patch("httpx.Client.request", side_effect=httpx.ReadTimeout("timed out")):
        response = client.post("/api/routes/generate/", REQUEST_BODY, format="json")

    assert response.status_code == 504
    assert response.data["detail"].code == "external_api_timeout"


def test_native_rejection_and_waypoint_rejection_continue_fallback():
    request = httpx.Request("POST", "https://example.invalid")
    primary = make_feature(PRIMARY_FEATURE["geometry"]["coordinates"], distance=85000)
    alternative = make_feature(ALTERNATIVE_FEATURE["geometry"]["coordinates"], distance=93000, duration=19500)
    responses = [
        httpx.Response(200, json={"features": [primary]}, request=request),
        httpx.Response(400, request=request),
        httpx.Response(422, request=request),
        httpx.Response(200, json={"features": [alternative]}, request=request),
    ] + [
        httpx.Response(200, json={"features": []}, request=request)
        for _ in range(MAX_FALLBACK_ATTEMPTS - 2)
    ]
    with patch("httpx.Client.request", side_effect=responses) as provider:
        routes = RoutingService.generate_routes(ORIGIN, DESTINATION)

    assert len(routes) == 2
    assert provider.call_count == 2 + MAX_FALLBACK_ATTEMPTS


def test_off_center_waypoints_find_third_distinct_route(client):
    third = make_feature(
        [ORIGIN, [-85.5, 41.2], DESTINATION],
        distance=510000,
        duration=21000,
    )

    def respond(**kwargs):
        coords = kwargs["json"]["coordinates"]
        if len(coords) == 2:
            return {"features": [PRIMARY_FEATURE, ALTERNATIVE_FEATURE]}
        # Midpoint options all snap back onto existing routes. The road
        # through the western quarter is the third usable alternative.
        if coords[1][0] < -86:
            return {"features": [third]}
        return {"features": [PRIMARY_FEATURE, ALTERNATIVE_FEATURE]}

    with patch("routes.services.routing_service.make_request", side_effect=respond) as provider:
        response = client.post("/api/routes/generate/", REQUEST_BODY, format="json")

    assert response.status_code == 200
    assert response.data["route_count"] == 3
    assert response.data["warnings"] == []
    assert response.data["routes"][2]["geometry"] == third["geometry"]
    assert provider.call_count == 6
