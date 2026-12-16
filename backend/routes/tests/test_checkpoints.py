
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from django.utils import timezone as django_timezone

from rest_framework.test import APIClient

from routes.services.checkpoint_service import (
    CheckpointService,
)

from routes.services.routing_service import (
    RoutingService,
)

from routes.utils.geometry import (
    calculate_cumulative_distances,
    get_coordinate_at_distance,
)

from routes.utils.datetime_utils import (
    ensure_utc,
    calculate_eta,
)

from routes.utils.conversions import (
    miles_to_meters,
)

from routes.exceptions import (
    CheckpointGenerationError,
)


DEPARTURE = datetime(
    2026, 1, 1, 8, 0,
    tzinfo=timezone.utc,
)


def make_route(
    distance_miles=115,
    duration_seconds=8280,
    steps=None,
):

    return {
        "id": "route_1",
        "name": "Route 1",

        "distance_meters": miles_to_meters(
            distance_miles
        ),

        "distance_miles": distance_miles,

        "duration_seconds": duration_seconds,

        "geometry": {
            "type": "LineString",
            "coordinates": [
                [-87.6298, 41.8781],
                [-86.6298, 41.8781],
                [-85.6298, 41.8781],
            ],
        },

        "steps": steps or [],
    }


def test_cumulative_distances():

    coordinates = [
        [-87.6298, 41.8781],
        [-86.6298, 41.8781],
        [-85.6298, 41.8781],
    ]

    distances = calculate_cumulative_distances(
        coordinates
    )

    assert len(distances) == 3

    assert distances[0] == 0

    assert distances[2] > distances[1] > 0


def test_coordinate_interpolation():

    coordinates = [
        [-87.6298, 41.8781],
        [-86.6298, 41.8781],
    ]

    distances = calculate_cumulative_distances(
        coordinates
    )

    midpoint = get_coordinate_at_distance(
        coordinates,
        distances,
        distances[-1] / 2,
    )

    assert midpoint[0] == pytest.approx(
        -87.1298,
        abs=0.001,
    )


def test_25_mile_checkpoints():

    result = CheckpointService.generate_checkpoints(
        make_route(),
        DEPARTURE,
        25,
    )

    assert result["checkpoint_count"] == 6

    distances = [
        point["distance_miles"]
        for point in result["checkpoints"]
    ]

    assert distances == [
        0, 25, 50, 75, 100, 115
    ]


def test_10_mile_checkpoints():

    result = CheckpointService.generate_checkpoints(
        make_route(),
        DEPARTURE,
        10,
    )

    assert result["checkpoint_count"] == 13


def test_50_mile_checkpoints():

    result = CheckpointService.generate_checkpoints(
        make_route(),
        DEPARTURE,
        50,
    )

    assert result["checkpoint_count"] == 4


def test_short_route():

    result = CheckpointService.generate_checkpoints(
        make_route(distance_miles=5),
        DEPARTURE,
        25,
    )

    assert result["checkpoint_count"] == 2


def test_exact_interval_multiple():

    result = CheckpointService.generate_checkpoints(
        make_route(distance_miles=100),
        DEPARTURE,
        25,
    )

    assert result["checkpoint_count"] == 5

    assert result["checkpoints"][-1][
        "distance_miles"
    ] == 100


def test_origin_and_destination():

    route = make_route()

    result = CheckpointService.generate_checkpoints(
        route,
        DEPARTURE,
        25,
    )

    checkpoints = result["checkpoints"]

    origin = checkpoints[0]

    destination = checkpoints[-1]

    coordinates = route["geometry"]["coordinates"]

    assert origin["type"] == "origin"

    assert destination["type"] == "destination"

    assert origin["longitude"] == coordinates[0][0]

    assert origin["latitude"] == coordinates[0][1]

    assert destination["longitude"] == coordinates[-1][0]

    assert destination["latitude"] == coordinates[-1][1]


def test_segment_distances():

    result = CheckpointService.generate_checkpoints(
        make_route(),
        DEPARTURE,
        25,
    )

    segments = [
        point["segment_distance_miles"]
        for point in result["checkpoints"]
    ]

    assert segments == [
        0, 25, 25, 25, 25, 15
    ]

    assert sum(segments) == pytest.approx(115)


def test_proportional_eta():

    result = CheckpointService.generate_checkpoints(
        make_route(
            distance_miles=100,
            duration_seconds=7200,
        ),
        DEPARTURE,
        25,
    )

    assert result["eta_method"] == (
        "distance_proportional"
    )

    assert result["checkpoints"][1]["eta"] == (
        "2026-01-01T08:30:00Z"
    )

    assert result["arrival_time"] == (
        "2026-01-01T10:00:00Z"
    )


def test_route_step_eta():

    steps = [
        {
            "way_points": [0, 1],
            "duration_seconds": 3600,
        },
        {
            "way_points": [1, 2],
            "duration_seconds": 1800,
        },
    ]

    route = make_route(
        distance_miles=100,
        duration_seconds=5400,
        steps=steps,
    )

    result = CheckpointService.generate_checkpoints(
        route,
        DEPARTURE,
        50,
    )

    assert result["eta_method"] == "route_steps"

    midpoint = result["checkpoints"][1]

    assert midpoint["elapsed_seconds"] == (
        pytest.approx(3600, abs=1)
    )

    assert result["arrival_time"] == (
        "2026-01-01T09:30:00Z"
    )


def test_invalid_steps_fallback():

    route = make_route(
        steps=[
            {
                "way_points": [0, 999],
                "duration_seconds": 8280,
            }
        ]
    )

    result = CheckpointService.generate_checkpoints(
        route,
        DEPARTURE,
        25,
    )

    assert result["eta_method"] == (
        "distance_proportional"
    )


def test_invalid_interval():

    with pytest.raises(CheckpointGenerationError):

        CheckpointService.generate_checkpoints(
            make_route(),
            DEPARTURE,
            15,
        )


def test_invalid_geometry():

    route = make_route()

    route["geometry"]["coordinates"] = []

    with pytest.raises(CheckpointGenerationError):

        CheckpointService.generate_checkpoints(
            route,
            DEPARTURE,
            25,
        )


def test_maximum_checkpoint_limit():

    with pytest.raises(CheckpointGenerationError):

        CheckpointService.generate_checkpoints(
            make_route(distance_miles=3000),
            DEPARTURE,
            10,
        )


def test_timezone_conversion():

    local_time = datetime(
        2026, 1, 1, 8, 0,
        tzinfo=timezone(
            timedelta(hours=-6)
        ),
    )

    utc_time = ensure_utc(local_time)

    assert utc_time.hour == 14


def test_naive_datetime_rejected():

    with pytest.raises(ValueError):

        ensure_utc(
            datetime(2026, 1, 1, 8, 0)
        )


def test_eta_crosses_midnight():

    departure = datetime(
        2026, 1, 1, 23, 0,
        tzinfo=timezone.utc,
    )

    eta = calculate_eta(
        departure,
        7200,
    )

    assert eta.day == 2

    assert eta.hour == 1


def make_request_body():

    departure = (
        django_timezone.now()
        + timedelta(hours=1)
    )

    return {
        "origin": {
            "latitude": 41.8781,
            "longitude": -87.6298,
        },

        "destination": {
            "latitude": 42.3314,
            "longitude": -83.0458,
        },

        "departure_time": departure.isoformat(),

        "checkpoint_interval_miles": 25,
    }


@patch.object(RoutingService, "generate_routes")
def test_checkpoint_endpoint(mock_routing):

    mock_routing.return_value = [
        make_route()
    ]

    client = APIClient()

    response = client.post(
        "/api/routes/checkpoints/",
        make_request_body(),
        format="json",
    )

    assert response.status_code == 200

    assert response.data["route_count"] == 1

    assert response.data["routes"][0][
        "checkpoint_count"
    ] == 6


def test_past_departure_rejected():

    client = APIClient()

    body = make_request_body()

    body["departure_time"] = (
        "2020-01-01T08:00:00Z"
    )

    response = client.post(
        "/api/routes/checkpoints/",
        body,
        format="json",
    )

    assert response.status_code == 400


def test_invalid_interval_endpoint():

    client = APIClient()

    body = make_request_body()

    body["checkpoint_interval_miles"] = 15

    response = client.post(
        "/api/routes/checkpoints/",
        body,
        format="json",
    )

    assert response.status_code == 400
