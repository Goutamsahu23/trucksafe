
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from django.core.cache import cache

from routes.services.weather_service import (
    WeatherService,
)

from routes.services.risk_service import RiskService

from routes.exceptions import (
    ExternalAPITimeout,
    WeatherForecastError,
)

from routes.utils.conversions import (
    millimeters_to_inches,
    centimeters_to_inches,
    celsius_to_fahrenheit,
)


COORDINATE = (41.8781, -87.6298)


def make_forecast_response():

    return {
        "latitude": 41.88,

        "longitude": -87.62,

        "hourly_units": {
            "temperature_2m": "°C",
            "wind_speed_10m": "mp/h",
            "wind_gusts_10m": "mp/h",
            "rain": "mm",
            "showers": "mm",
            "snowfall": "cm",
            "weather_code": "wmo code",
        },

        "hourly": {
            "time": [
                "2026-01-01T08:00",
                "2026-01-01T09:00",
                "2026-01-01T10:00",
            ],

            "temperature_2m": [
                5, 7, 9
            ],

            "wind_speed_10m": [
                30, 40, 50
            ],

            "wind_gusts_10m": [
                40, 48, 60
            ],

            "rain": [
                0, 5.08, 0
            ],

            "showers": [
                0, 1.27, 0
            ],

            "snowfall": [
                0, 2.54, 0
            ],

            "weather_code": [
                0, 61, 3
            ],
        },
    }


def make_eta(hour=8, minute=30):

    return datetime(
        2026, 1, 1,
        hour, minute,
        tzinfo=timezone.utc,
    )


@pytest.fixture(autouse=True)
def clear_weather_cache():

    cache.clear()

    yield

    cache.clear()


@pytest.fixture
def forecast():

    return WeatherService._normalize_forecast(
        make_forecast_response()
    )


def test_millimeters_to_inches():

    assert millimeters_to_inches(
        25.4
    ) == pytest.approx(1)


def test_centimeters_to_inches():

    assert centimeters_to_inches(
        2.54
    ) == pytest.approx(1)


def test_celsius_to_fahrenheit():

    assert celsius_to_fahrenheit(
        0
    ) == 32


def test_normalize_forecast(forecast):

    assert len(
        forecast["timestamps"]
    ) == 3

    assert forecast["timestamps"][0].tzinfo == (
        timezone.utc
    )


def test_wind_interpolation(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather["available"] is True

    assert weather["wind_speed_mph"] == (
        pytest.approx(35)
    )


def test_temperature_interpolation(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather["temperature_celsius"] == (
        pytest.approx(6)
    )


def test_conservative_wind_gusts(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather["wind_gusts_mph"] == 48


def test_rain_and_showers_conversion(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather[
        "rainfall_inches_per_hour"
    ] == pytest.approx(0.25)


def test_snowfall_conversion(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather[
        "snowfall_inches_per_hour"
    ] == pytest.approx(1)


def test_exact_forecast_hour(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(9, 0),
    )

    assert weather["wind_speed_mph"] == 40

    assert weather["wind_gusts_mph"] == 48


def test_outside_forecast_window(forecast):

    weather = WeatherService.match_weather(
        forecast,
        make_eta(12, 0),
    )

    assert weather["available"] is False

    assert weather["wind_speed_mph"] is None


def test_missing_weather_value(forecast):

    forecast["values"]["wind_speed_10m"][1] = None

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather["available"] is False


def test_negative_precipitation(forecast):

    forecast["values"]["rain"][1] = -1

    weather = WeatherService.match_weather(
        forecast,
        make_eta(),
    )

    assert weather["available"] is False


def test_invalid_weather_units():

    response = make_forecast_response()

    response["hourly_units"][
        "wind_speed_10m"
    ] = "km/h"

    with pytest.raises(WeatherForecastError):

        WeatherService._normalize_forecast(
            response
        )


def test_invalid_hourly_array():

    response = make_forecast_response()

    response["hourly"]["rain"] = [0]

    with pytest.raises(WeatherForecastError):

        WeatherService._normalize_forecast(
            response
        )


@patch(
    "routes.services.weather_service.make_request"
)
def test_single_location_request(mock_request):

    mock_request.return_value = (
        make_forecast_response()
    )

    forecasts = WeatherService.get_forecasts(
        [COORDINATE]
    )

    assert COORDINATE in forecasts

    assert mock_request.call_count == 1


@patch(
    "routes.services.weather_service.make_request"
)
def test_multiple_location_request(mock_request):

    second_coordinate = (
        42.3314, -83.0458
    )

    mock_request.return_value = [
        make_forecast_response(),
        make_forecast_response(),
    ]

    forecasts = WeatherService.get_forecasts([
        COORDINATE,
        second_coordinate,
    ])

    assert len(forecasts) == 2

    assert mock_request.call_count == 1


@patch(
    "routes.services.weather_service.make_request"
)
def test_coordinate_deduplication(mock_request):

    mock_request.return_value = (
        make_forecast_response()
    )

    forecasts = WeatherService.get_forecasts([
        COORDINATE,
        COORDINATE,
        COORDINATE,
    ])

    assert len(forecasts) == 1

    assert mock_request.call_count == 1


@patch(
    "routes.services.weather_service.make_request"
)
def test_weather_caching(mock_request):

    mock_request.return_value = (
        make_forecast_response()
    )

    first = WeatherService.get_forecasts(
        [COORDINATE]
    )

    second = WeatherService.get_forecasts(
        [COORDINATE]
    )

    assert first == second

    assert mock_request.call_count == 1


@patch(
    "routes.services.weather_service.make_request"
)
def test_batch_size(mock_request):

    def fake_response(**kwargs):

        count = len(
            kwargs["params"]["latitude"].split(",")
        )

        responses = [
            make_forecast_response()
            for _ in range(count)
        ]

        return (
            responses[0]
            if count == 1
            else responses
        )

    mock_request.side_effect = fake_response

    coordinates = [
        (40 + index * 0.01, -87.0)
        for index in range(51)
    ]

    forecasts = WeatherService.get_forecasts(
        coordinates
    )

    assert len(forecasts) == 51

    assert mock_request.call_count == 3


@patch.object(
    WeatherService,
    "get_forecasts",
)
def test_route_weather_enrichment(
    mock_forecasts,
    forecast,
):

    mock_forecasts.return_value = {
        COORDINATE: forecast
    }

    routes = [{
        "id": "route_1",

        "checkpoints": [{
            "id": "route_1_cp_0",
            "latitude": COORDINATE[0],
            "longitude": COORDINATE[1],
            "eta": "2026-01-01T08:30:00Z",
        }],
    }]

    result = WeatherService.enrich_routes(
        routes
    )

    assert result[0]["checkpoints"][0][
        "weather"
    ]["available"] is True

    assert result[0]["weather_coverage"][
        "complete"
    ] is True


@patch.object(
    WeatherService,
    "get_forecasts",
)
def test_missing_weather_coverage(
    mock_forecasts,
):

    mock_forecasts.return_value = {}

    routes = [{
        "id": "route_1",

        "checkpoints": [{
            "id": "route_1_cp_0",
            "latitude": COORDINATE[0],
            "longitude": COORDINATE[1],
            "eta": "2026-01-01T08:30:00Z",
        }],
    }]

    result = WeatherService.enrich_routes(
        routes
    )

    coverage = result[0]["weather_coverage"]

    assert coverage["complete"] is False

    assert coverage["missing_checkpoints"] == 1

    assert coverage["coverage_percentage"] == 0


@pytest.mark.parametrize("missing, complete", [("rain", False), ("wind_gusts_10m", True)])
def test_known_no_travel_survives_missing_weather(forecast, missing, complete):
    forecast["values"]["wind_speed_10m"] = [55, 55, 55]
    forecast["values"][missing] = [None, None, None]
    weather = WeatherService.match_weather(forecast, make_eta())

    risk = RiskService.calculate_checkpoint_risk(weather, 20000)

    assert risk["level"] == "no_travel"
    assert risk["available"] is complete
    assert risk["no_travel"]


def test_failed_batch_keeps_successful_data_and_retries_only_missing_locations(monkeypatch):
    monkeypatch.setattr("routes.services.weather_service.WEATHER_BATCH_SIZE", 1)
    coordinates = [(41.0, -87.0), (42.0, -87.0), (43.0, -87.0)]
    failing_latitude = 42.0

    def respond(**request):
        latitude = float(request["params"]["latitude"])
        if latitude == failing_latitude:
            raise ExternalAPITimeout()
        return make_forecast_response()

    route = {
        "id": "route_1",
        "checkpoints": [
            {"id": str(lat), "latitude": lat, "longitude": lon, "eta": "2026-01-01T08:30:00Z"}
            for lat, lon in coordinates
        ],
    }
    with patch("routes.services.weather_service.make_request", side_effect=respond) as provider:
        result = WeatherService.enrich_routes([route])[0]
        assert [cp["weather"]["available"] for cp in result["checkpoints"]] == [True, False, True]
        assert result["weather_coverage"]["available_checkpoints"] == 2
        assert not result["weather_coverage"]["complete"]
        assert provider.call_count == 3

        provider.reset_mock()
        cached = WeatherService.get_forecasts(coordinates)
        assert set(cached) == {coordinates[0], coordinates[2]}
        assert provider.call_count == 1

        provider.reset_mock()
        failing_latitude = None
        assert set(WeatherService.get_forecasts(coordinates)) == set(coordinates)
        assert provider.call_count == 1


def test_total_batch_failure_preserves_provider_error():
    with patch.object(WeatherService, "_fetch_batch", side_effect=ExternalAPITimeout()):
        with pytest.raises(ExternalAPITimeout):
            WeatherService.get_forecasts([COORDINATE])
