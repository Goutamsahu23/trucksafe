
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from django.core.cache import cache
from django.utils import timezone as django_timezone

from rest_framework.test import APIClient

from shapely.geometry import Point

from routes.constants import (
    HEATMAP_MAX_POINTS,
    HEATMAP_FORECAST_HOURS,
)

from routes.exceptions import (
    WeatherCorridorError,
)

from routes.services.heatmap_service import (
    HeatmapService,
)

from routes.services.weather_service import (
    WeatherService,
)

from routes.services.routing_service import (
    RoutingService,
)

from routes.utils.geometry import (
    create_route_corridor,
)


DEPARTURE = datetime(
    2026, 1, 1, 8, 0,
    tzinfo=timezone.utc,
)


@pytest.fixture(autouse=True)
def clear_cache():

    cache.clear()

    yield

    cache.clear()


def make_route():

    return {
        "id": "route_1",

        "name": "Route 1",

        "geometry": {
            "type": "LineString",

            "coordinates": [
                [-87.6298, 41.8781],
                [-86.5000, 42.0000],
                [-85.0000, 42.1000],
                [-83.0458, 42.3314],
            ],
        },
    }


def make_weather(
    wind=10,
    rain=0,
    snow=0,
):

    return {
        "available": True,

        "wind_speed_mph": wind,

        "wind_gusts_mph": wind + 5,

        "rainfall_inches_per_hour": rain,

        "snowfall_inches_per_hour": snow,

        "weather_code": 0,
    }


def mock_forecasts(coordinates):

    return {
        coordinate: {"mock": True}

        for coordinate in coordinates
    }


def test_create_corridor():

    corridor, lines, inverse = (
        create_route_corridor(
            [make_route()],
            15000,
        )
    )

    assert not corridor.is_empty

    assert corridor.is_valid

    assert corridor.area > 0

    assert len(lines) == 1


def test_corridor_contains_route():

    corridor, lines, inverse = (
        create_route_corridor(
            [make_route()],
            15000,
        )
    )

    assert corridor.covers(lines[0])


def test_generate_sample_points():

    corridor, lines, inverse = (
        create_route_corridor(
            [make_route()],
            15000,
        )
    )

    points, spacing = (
        HeatmapService._generate_sample_points(
            corridor,
            lines,
            inverse,
        )
    )

    assert 0 < len(points) <= HEATMAP_MAX_POINTS

    assert spacing > 0

    assert len(points) == len(set(points))


def test_valid_coordinates():

    corridor, lines, inverse = (
        create_route_corridor(
            [make_route()],
            15000,
        )
    )

    points, _ = (
        HeatmapService._generate_sample_points(
            corridor,
            lines,
            inverse,
        )
    )

    for latitude, longitude in points:

        assert -90 <= latitude <= 90

        assert -180 <= longitude <= 180


def test_adaptive_grid_spacing(monkeypatch):

    monkeypatch.setattr(
        "routes.services.heatmap_service.HEATMAP_MAX_POINTS",
        20,
    )

    corridor, lines, inverse = (
        create_route_corridor(
            [make_route()],
            25000,
        )
    )

    points, spacing = (
        HeatmapService._generate_sample_points(
            corridor,
            lines,
            inverse,
        )
    )

    assert len(points) <= 20


@patch.object(
    WeatherService,
    "get_forecasts",
    side_effect=mock_forecasts,
)
@patch.object(
    WeatherService,
    "match_weather",
    return_value=make_weather(),
)
def test_generate_corridor(
    mock_weather,
    mock_get_forecasts,
):

    result = HeatmapService.generate_corridor(
        routes=[make_route()],

        departure_time=DEPARTURE,

        load_weight_lbs=20000,
    )

    from shapely.geometry import shape

    boundary = shape(result["corridor_geometry"])
    assert len(result["cells"]) == len(result["points"])
    assert all(shape(cell).difference(boundary).area < 1e-12 for cell in result["cells"])

    assert result["frame_count"] == 49

    assert result["forecast_hours"] == 48

    assert result["point_count"] <= 100

    assert len(result["frames"]) == 49

    assert mock_get_forecasts.call_count == 1


@patch.object(
    WeatherService,
    "get_forecasts",
    side_effect=mock_forecasts,
)
@patch.object(
    WeatherService,
    "match_weather",
    return_value=make_weather(),
)
def test_forecast_frame_scores(
    mock_weather,
    mock_get_forecasts,
):

    result = HeatmapService.generate_corridor(
        [make_route()],
        DEPARTURE,
        20000,
    )

    for frame in result["frames"]:

        assert len(frame["risk_scores"]) == (
            result["point_count"]
        )

        assert all(
            score == 0

            for score in frame["risk_scores"]
        )

        assert frame["complete"] is True


@patch.object(
    WeatherService,
    "get_forecasts",
    side_effect=mock_forecasts,
)
@patch.object(
    WeatherService,
    "match_weather",
    return_value=make_weather(wind=48),
)
def test_load_weight_affects_heatmap(
    mock_weather,
    mock_get_forecasts,
):

    result = HeatmapService.generate_corridor(
        [make_route()],
        DEPARTURE,
        35000,
    )

    for frame in result["frames"]:

        assert all(
            score == 4

            for score in frame["risk_scores"]
        )


@patch.object(
    WeatherService,
    "get_forecasts",
    return_value={},
)
def test_missing_weather(
    mock_get_forecasts,
):

    result = HeatmapService.generate_corridor(
        [make_route()],
        DEPARTURE,
        20000,
    )

    for frame in result["frames"]:

        assert frame["complete"] is False

        assert frame["available_points"] == 0

        assert frame["missing_points"] == (
            result["point_count"]
        )

        assert all(
            score is None

            for score in frame["risk_scores"]
        )


@patch.object(
    WeatherService,
    "get_forecasts",
    side_effect=mock_forecasts,
)
@patch.object(
    WeatherService,
    "match_weather",
    return_value=make_weather(),
)
def test_forecast_timeline(
    mock_weather,
    mock_get_forecasts,
):

    result = HeatmapService.generate_corridor(
        [make_route()],
        DEPARTURE,
        20000,
    )

    frames = result["frames"]

    assert frames[0]["hour"] == 0

    assert frames[-1]["hour"] == (
        HEATMAP_FORECAST_HOURS
    )

    assert frames[0]["forecast_time"] == (
        "2026-01-01T08:00:00Z"
    )

    assert frames[-1]["forecast_time"] == (
        "2026-01-03T08:00:00Z"
    )


@patch.object(
    WeatherService,
    "get_forecasts",
    side_effect=mock_forecasts,
)
@patch.object(
    WeatherService,
    "match_weather",
    return_value=make_weather(),
)
def test_corridor_caching(
    mock_weather,
    mock_get_forecasts,
):

    first = HeatmapService.generate_corridor(
        [make_route()],
        DEPARTURE,
        20000,
    )

    second = HeatmapService.generate_corridor(
        [make_route()],
        DEPARTURE,
        20000,
    )

    assert first == second

    assert mock_get_forecasts.call_count == 1


def test_no_routes():

    with pytest.raises(
        WeatherCorridorError
    ):

        HeatmapService.generate_corridor(
            [],
            DEPARTURE,
            20000,
        )


def test_invalid_geometry():

    route = make_route()

    route["geometry"]["coordinates"] = []

    with pytest.raises(
        WeatherCorridorError
    ):

        HeatmapService.generate_corridor(
            [route],
            DEPARTURE,
            20000,
        )


def test_invalid_load_weight():

    with pytest.raises(
        WeatherCorridorError
    ):

        HeatmapService.generate_corridor(
            [make_route()],
            DEPARTURE,
            -100,
        )


def make_request_body():

    return {
        "origin": {
            "latitude": 41.8781,
            "longitude": -87.6298,
        },

        "destination": {
            "latitude": 42.3314,
            "longitude": -83.0458,
        },

        "departure_time": (
            django_timezone.now()
            + timedelta(hours=1)
        ).isoformat(),

        "checkpoint_interval_miles": 25,

        "load_weight_lbs": 20000,
    }


@patch.object(
    RoutingService,
    "generate_routes",
    return_value=[make_route()],
)
@patch.object(
    WeatherService,
    "get_forecasts",
    side_effect=mock_forecasts,
)
@patch.object(
    WeatherService,
    "match_weather",
    return_value=make_weather(),
)
def test_weather_corridor_endpoint(
    mock_weather,
    mock_get_forecasts,
    mock_routing,
):

    client = APIClient()

    response = client.post(
        "/api/weather/corridor/",
        make_request_body(),
        format="json",
    )

    assert response.status_code == 200

    assert response.data["frame_count"] == 49

    assert response.data["route_count"] == 1

    assert response.data["point_count"] <= 100


def test_invalid_load_endpoint():

    client = APIClient()

    body = make_request_body()

    body["load_weight_lbs"] = -1000

    response = client.post(
        "/api/weather/corridor/",
        body,
        format="json",
    )

    assert response.status_code == 400
