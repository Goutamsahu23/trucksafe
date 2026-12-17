
import logging
import math

from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from django.conf import settings
from django.core.cache import cache

from routes.constants import (
    WEATHER_FORECAST_DAYS,
    WEATHER_BATCH_SIZE,
    WEATHER_MAX_CONCURRENT_REQUESTS,
    WEATHER_COORDINATE_PRECISION,
    WEATHER_HOURLY_VARIABLES,
    WEATHER_CACHE_TIMEOUT,
)

from routes.exceptions import (
    ExternalAPIConfigurationError,
    ExternalAPIError,
    ExternalAPIRateLimitError,
    ExternalAPITimeout,
    WeatherForecastError,
)

from routes.utils.http_client import make_request

from routes.utils.conversions import (
    millimeters_to_inches,
    centimeters_to_inches,
    celsius_to_fahrenheit,
)

from routes.utils.datetime_utils import (
    ensure_utc,
    format_utc_datetime,
)


logger = logging.getLogger(__name__)


class WeatherService:

    @staticmethod
    def _coordinate_key(
        latitude: float,
        longitude: float,
    ) -> tuple[float, float]:

        return (
            round(
                latitude,
                WEATHER_COORDINATE_PRECISION,
            ),
            round(
                longitude,
                WEATHER_COORDINATE_PRECISION,
            ),
        )

    @staticmethod
    def _cache_key(
        coordinate: tuple,
    ) -> str:

        latitude, longitude = coordinate

        return (
            f"weather:v1:"
            f"{latitude:.4f}:"
            f"{longitude:.4f}:"
            f"{WEATHER_FORECAST_DAYS}"
        )

    @staticmethod
    def _parse_forecast_time(
        value: str,
    ) -> datetime:

        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        # Open-Meteo is explicitly requested
        # with timezone=GMT.
        if parsed.tzinfo is None:

            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return ensure_utc(parsed)

    @staticmethod
    def _valid_number(value) -> bool:

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )

    @classmethod
    def _normalize_forecast(
        cls,
        response: dict,
    ) -> dict:

        if not isinstance(response, dict):

            raise WeatherForecastError()

        hourly = response.get("hourly")

        units = response.get("hourly_units")

        if (
            not isinstance(hourly, dict)
            or not isinstance(units, dict)
        ):
            raise WeatherForecastError()

        expected_units = {
            "temperature_2m": {"°C"},
            "wind_speed_10m": {"mp/h", "mph"},
            "wind_gusts_10m": {"mp/h", "mph"},
            "rain": {"mm"},
            "showers": {"mm"},
            "snowfall": {"cm"},
            "weather_code": {"wmo code"},
        }

        for variable, allowed_units in (
            expected_units.items()
        ):

            if units.get(variable) not in allowed_units:

                raise WeatherForecastError(
                    f"Unexpected weather unit: {variable}"
                )

        raw_times = hourly.get("time")

        if (
            not isinstance(raw_times, list)
            or not raw_times
        ):
            raise WeatherForecastError()

        try:

            timestamps = [
                cls._parse_forecast_time(value)
                for value in raw_times
            ]

        except (ValueError, TypeError, AttributeError):

            raise WeatherForecastError() from None

        if any(
            (current - previous).total_seconds() != 3600
            for previous, current in zip(
                timestamps,
                timestamps[1:],
            )
        ):

            raise WeatherForecastError(
                "Invalid hourly forecast timeline."
            )

        values = {}

        for variable in WEATHER_HOURLY_VARIABLES:

            variable_values = hourly.get(variable)

            if (
                not isinstance(variable_values, list)
                or len(variable_values) != len(timestamps)
            ):
                raise WeatherForecastError(
                    f"Invalid forecast variable: {variable}"
                )

            values[variable] = variable_values

        return {
            "latitude": response.get("latitude"),
            "longitude": response.get("longitude"),
            "timestamps": timestamps,
            "values": values,
            "fetched_at": format_utc_datetime(
                datetime.now(timezone.utc)
            ),
        }

    @classmethod
    def _fetch_batch(
        cls,
        coordinates: list[tuple],
    ) -> dict:

        if not coordinates:
            return {}

        url = (
            f"{settings.OPEN_METEO_BASE_URL.rstrip('/')}"
            "/v1/forecast"
        )

        params = {
            "latitude": ",".join(
                str(point[0])
                for point in coordinates
            ),

            "longitude": ",".join(
                str(point[1])
                for point in coordinates
            ),

            "hourly": ",".join(
                WEATHER_HOURLY_VARIABLES
            ),

            "wind_speed_unit": "mph",

            "temperature_unit": "celsius",

            "precipitation_unit": "mm",

            "timezone": "GMT",

            "forecast_days": WEATHER_FORECAST_DAYS,
        }

        response = make_request(
            method="GET",
            url=url,
            params=params,
        )

        if isinstance(response, dict):
            response = [response]

        if (
            not isinstance(response, list)
            or len(response) != len(coordinates)
        ):
            raise WeatherForecastError(
                "Unexpected forecast response count."
            )

        forecasts = {}

        # Multi-location responses follow
        # the requested location order.
        for coordinate, item in zip(
            coordinates,
            response,
        ):

            forecasts[coordinate] = (
                cls._normalize_forecast(item)
            )

        return forecasts

    @classmethod
    def get_forecasts(
        cls,
        coordinates: list[tuple],
    ) -> dict:

        unique_coordinates = list(
            dict.fromkeys(
                cls._coordinate_key(
                    latitude,
                    longitude,
                )
                for latitude, longitude in coordinates
            )
        )

        forecasts = {}

        missing_coordinates = []

        for coordinate in unique_coordinates:

            cached = cache.get(
                cls._cache_key(coordinate)
            )

            if cached is not None:

                forecasts[coordinate] = cached

            else:

                missing_coordinates.append(
                    coordinate
                )

        if not missing_coordinates:

            return forecasts

        batches = [
            missing_coordinates[
                index:index + WEATHER_BATCH_SIZE
            ]

            for index in range(
                0,
                len(missing_coordinates),
                WEATHER_BATCH_SIZE,
            )
        ]

        failures = []
        with ThreadPoolExecutor(max_workers=WEATHER_MAX_CONCURRENT_REQUESTS) as executor:
            futures = [executor.submit(cls._fetch_batch, batch) for batch in batches]
            for batch, future in zip(batches, futures):
                try:
                    batch_forecasts = future.result()
                except (
                    ExternalAPIConfigurationError,
                    ExternalAPIError,
                    ExternalAPIRateLimitError,
                    ExternalAPITimeout,
                    WeatherForecastError,
                ) as error:
                    failures.append(error)
                    logger.warning(
                        "Weather batch unavailable: locations=%s error=%s",
                        len(batch),
                        error.default_code,
                    )
                    continue

                forecasts.update(batch_forecasts)
                for coordinate, forecast in batch_forecasts.items():
                    cache.set(
                        cls._cache_key(coordinate),
                        forecast,
                        timeout=WEATHER_CACHE_TIMEOUT,
                    )

        if not forecasts and failures:
            raise failures[0]

        logger.info(
            "Weather locations=%s cache_misses=%s batches=%s failed_batches=%s",
            len(unique_coordinates),
            len(missing_coordinates),
            len(batches),
            len(failures),
        )

        return forecasts

    @classmethod
    def _interpolate(
        cls,
        first,
        second,
        fraction: float,
    ) -> float | None:

        if not cls._valid_number(first):
            return None

        if not cls._valid_number(second):
            return None

        return first + (
            second - first
        ) * fraction

    @staticmethod
    def _unavailable_weather(
        reason: str,
    ) -> dict:

        return {
            "available": False,
            "reason": reason,
            "wind_speed_mph": None,
            "wind_gusts_mph": None,
            "rainfall_inches_per_hour": None,
            "snowfall_inches_per_hour": None,
            "temperature_celsius": None,
            "temperature_fahrenheit": None,
            "weather_code": None,
            "forecast_time": None,
            "fetched_at": None,
        }

    @classmethod
    def _nonnegative_or_none(cls, value):
        return value if cls._valid_number(value) and value >= 0 else None

    @classmethod
    def match_weather(
        cls,
        forecast: dict,
        eta: datetime,
    ) -> dict:

        eta = ensure_utc(eta)

        timestamps = forecast["timestamps"]

        values = forecast["values"]

        if (
            eta < timestamps[0]
            or eta > timestamps[-1]
        ):

            return cls._unavailable_weather(
                "ETA is outside the forecast window."
            )

        upper_index = bisect_left(
            timestamps,
            eta,
        )

        exact_match = (
            timestamps[upper_index] == eta
        )

        if exact_match:

            lower_index = upper_index

            fraction = 0.0

        else:

            lower_index = upper_index - 1

            interval_seconds = (
                timestamps[upper_index]
                - timestamps[lower_index]
            ).total_seconds()

            fraction = (
                eta - timestamps[lower_index]
            ).total_seconds() / interval_seconds

        wind_speed = cls._interpolate(
            values["wind_speed_10m"][lower_index],
            values["wind_speed_10m"][upper_index],
            fraction,
        )

        temperature = cls._interpolate(
            values["temperature_2m"][lower_index],
            values["temperature_2m"][upper_index],
            fraction,
        )

        gust_values = [
            values["wind_gusts_10m"][lower_index],
            values["wind_gusts_10m"][upper_index],
        ]

        wind_gusts = (
            max(gust_values)
            if all(
                cls._valid_number(value)
                for value in gust_values
            )
            else None
        )

        # Hourly precipitation represents the
        # preceding hour. Use the upper timestamp
        # for an ETA between forecast hours.
        precipitation_index = upper_index

        rain = values["rain"][
            precipitation_index
        ]

        showers = values["showers"][
            precipitation_index
        ]

        snowfall = values["snowfall"][
            precipitation_index
        ]

        wind_speed = cls._nonnegative_or_none(wind_speed)
        wind_gusts = cls._nonnegative_or_none(wind_gusts)
        rain = cls._nonnegative_or_none(rain)
        showers = cls._nonnegative_or_none(showers)
        snowfall = cls._nonnegative_or_none(snowfall)

        rainfall_inches = (
            millimeters_to_inches(rain + showers)
            if rain is not None and showers is not None
            else None
        )
        snowfall_inches = (
            centimeters_to_inches(snowfall) if snowfall is not None else None
        )
        complete = all(
            value is not None
            for value in (wind_speed, rainfall_inches, snowfall_inches)
        )

        nearest_index = (
            lower_index
            if fraction < 0.5
            else upper_index
        )

        weather_code = values["weather_code"][
            nearest_index
        ]

        if not cls._valid_number(weather_code):

            weather_code = None

        return {
            "available": complete,

            "reason": None if complete else "Required weather variables are missing or invalid.",

            "wind_speed_mph": wind_speed,

            "wind_gusts_mph": wind_gusts,

            "rainfall_inches_per_hour": rainfall_inches,

            "snowfall_inches_per_hour": snowfall_inches,

            "temperature_celsius": temperature,

            "temperature_fahrenheit": (
                celsius_to_fahrenheit(temperature)
                if temperature is not None
                else None
            ),

            "weather_code": weather_code,

            "forecast_time": format_utc_datetime(
                timestamps[precipitation_index]
            ),

            "fetched_at": forecast["fetched_at"],
        }

    @classmethod
    def enrich_routes(
        cls,
        routes: list[dict],
    ) -> list[dict]:

        coordinates = [
            (
                checkpoint["latitude"],
                checkpoint["longitude"],
            )

            for route in routes

            for checkpoint in route["checkpoints"]
        ]

        forecasts = cls.get_forecasts(
            coordinates
        )

        enriched_routes = []

        for route in routes:

            enriched_checkpoints = []

            available_count = 0

            for checkpoint in route["checkpoints"]:

                coordinate = cls._coordinate_key(
                    checkpoint["latitude"],
                    checkpoint["longitude"],
                )

                forecast = forecasts.get(
                    coordinate
                )

                if forecast is None:

                    weather = cls._unavailable_weather(
                        "Forecast is unavailable."
                    )

                else:

                    eta = cls._parse_forecast_time(
                        checkpoint["eta"]
                    )

                    weather = cls.match_weather(
                        forecast,
                        eta,
                    )

                if weather["available"]:

                    available_count += 1

                enriched_checkpoints.append({
                    **checkpoint,
                    "weather": weather,
                })

            total_count = len(
                enriched_checkpoints
            )

            missing_count = (
                total_count - available_count
            )

            coverage_percentage = (
                available_count / total_count * 100
                if total_count
                else 0
            )

            enriched_routes.append({
                **route,

                "checkpoints": enriched_checkpoints,

                "weather_coverage": {
                    "total_checkpoints": total_count,

                    "available_checkpoints": available_count,

                    "missing_checkpoints": missing_count,

                    "coverage_percentage": round(
                        coverage_percentage,
                        2,
                    ),

                    "complete": (
                        total_count > 0
                        and missing_count == 0
                    ),
                },
            })

        return enriched_routes
