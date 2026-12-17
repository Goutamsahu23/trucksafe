
import hashlib
import json
import math
import logging

from datetime import timedelta

from django.core.cache import cache

from shapely import transform, voronoi_polygons
from shapely.geometry import MultiPoint, Point, mapping
from shapely.prepared import prep

from routes.constants import (
    HEATMAP_BUFFER_MILES,
    HEATMAP_GRID_SPACING_MILES,
    HEATMAP_MAX_POINTS,
    HEATMAP_FORECAST_HOURS,
    HEATMAP_GRID_GROWTH_FACTOR,
    HEATMAP_MAX_GRID_ATTEMPTS,
    HEATMAP_CACHE_TIMEOUT,
)

from routes.exceptions import (
    WeatherCorridorError,
)

from routes.services.weather_service import (
    WeatherService,
)

from routes.services.risk_service import (
    RiskService,
)

from routes.utils.geometry import (
    create_route_corridor,
)

from routes.utils.conversions import (
    miles_to_meters,
    meters_to_miles,
)

from routes.utils.datetime_utils import (
    ensure_utc,
    format_utc_datetime,
)


logger = logging.getLogger(__name__)


class HeatmapService:

    @staticmethod
    def _generate_cache_key(
        routes,
        departure_time,
        load_weight_lbs,
    ):

        payload = {
            "version": 2,

            "geometries": [
                route["geometry"]
                for route in routes
            ],

            "departure_time": (
                format_utc_datetime(
                    departure_time
                )
            ),

            "load_weight_lbs": load_weight_lbs,

            "buffer_miles": HEATMAP_BUFFER_MILES,

            "grid_spacing": (
                HEATMAP_GRID_SPACING_MILES
            ),

            "max_points": HEATMAP_MAX_POINTS,

            "forecast_hours": HEATMAP_FORECAST_HOURS,
        }

        serialized = json.dumps(
            payload,
            sort_keys=True,
        )

        digest = hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

        return f"heatmap:{digest}"

    @staticmethod
    def _sample_centerlines(
        projected_lines,
        spacing,
    ):

        points = []

        for line in projected_lines:

            segment_count = max(
                1,
                math.ceil(
                    line.length / spacing
                ),
            )

            for index in range(
                segment_count + 1
            ):

                distance = (
                    line.length
                    * index
                    / segment_count
                )

                point = line.interpolate(
                    distance
                )

                points.append(point)

        return points

    @staticmethod
    def _deduplicate_points(
        points,
        inverse,
    ):

        unique_points = {}

        for point in points:

            longitude, latitude = (
                inverse.transform(
                    point.x,
                    point.y,
                )
            )

            if (
                not math.isfinite(latitude)
                or not math.isfinite(longitude)
            ):

                continue

            coordinate = (
                WeatherService._coordinate_key(
                    latitude,
                    longitude,
                )
            )

            unique_points[coordinate] = (
                coordinate
            )

        return list(
            unique_points.values()
        )

    @classmethod
    def _generate_sample_points(
        cls,
        corridor,
        projected_lines,
        inverse,
    ):

        spacing = miles_to_meters(
            HEATMAP_GRID_SPACING_MILES
        )

        min_x, min_y, max_x, max_y = (
            corridor.bounds
        )

        prepared_corridor = prep(
            corridor
        )

        for _ in range(
            HEATMAP_MAX_GRID_ATTEMPTS
        ):

            points = cls._sample_centerlines(
                projected_lines,
                spacing,
            )

            x_start = (
                math.floor(min_x / spacing)
                * spacing
            )

            y_start = (
                math.floor(min_y / spacing)
                * spacing
            )

            columns = (
                math.ceil(
                    (max_x - x_start) / spacing
                ) + 1
            )

            rows = (
                math.ceil(
                    (max_y - y_start) / spacing
                ) + 1
            )

            # Avoid scanning excessively large grids.

            if columns * rows > 50000:

                spacing *= (
                    HEATMAP_GRID_GROWTH_FACTOR
                )

                continue

            for column in range(columns):

                x = x_start + column * spacing

                for row in range(rows):

                    y = y_start + row * spacing

                    point = Point(x, y)

                    if prepared_corridor.covers(
                        point
                    ):

                        points.append(point)

            coordinates = (
                cls._deduplicate_points(
                    points,
                    inverse,
                )
            )

            if (
                0 < len(coordinates)
                <= HEATMAP_MAX_POINTS
            ):

                return coordinates, spacing

            # Increase spacing and try again.

            spacing *= (
                HEATMAP_GRID_GROWTH_FACTOR
            )

        raise WeatherCorridorError(
            "Unable to sample the corridor "
            "within the maximum point limit."
        )

    @classmethod
    def _build_forecast_frames(
        cls,
        coordinates,
        forecasts,
        departure_time,
        load_weight_lbs,
    ):

        frames = []

        for hour in range(
            HEATMAP_FORECAST_HOURS + 1
        ):

            forecast_time = (
                departure_time
                + timedelta(hours=hour)
            )

            scores = []

            available_count = 0

            for coordinate in coordinates:

                forecast = forecasts.get(
                    coordinate
                )

                if forecast is None:

                    scores.append(None)

                    continue

                weather = (
                    WeatherService.match_weather(
                        forecast,
                        forecast_time,
                    )
                )

                risk = (
                    RiskService.calculate_checkpoint_risk(
                        weather=weather,
                        load_weight_lbs=load_weight_lbs,
                    )
                )

                score = risk["score"]

                scores.append(score)

                if risk["available"]:

                    available_count += 1

            missing_count = (
                len(coordinates)
                - available_count
            )

            frames.append({
                "hour": hour,

                "forecast_time": (
                    format_utc_datetime(
                        forecast_time
                    )
                ),

                "risk_scores": scores,

                "available_points": available_count,

                "missing_points": missing_count,

                "complete": (
                    missing_count == 0
                    and len(coordinates) > 0
                ),
            })

        return frames

    @classmethod
    def generate_corridor(
        cls,
        routes: list[dict],
        departure_time,
        load_weight_lbs: float,
    ) -> dict:

        if not routes:

            raise WeatherCorridorError(
                "No routes available."
            )

        departure_time = ensure_utc(
            departure_time
        )

        if (
            not isinstance(
                load_weight_lbs,
                (int, float),
            )

            or isinstance(load_weight_lbs, bool)

            or not math.isfinite(load_weight_lbs)

            or load_weight_lbs < 0
        ):

            raise WeatherCorridorError(
                "Invalid load weight."
            )

        cache_key = cls._generate_cache_key(
            routes,
            departure_time,
            load_weight_lbs,
        )

        cached = cache.get(
            cache_key
        )

        if cached is not None:

            return cached

        try:

            corridor, projected_lines, inverse = (
                create_route_corridor(
                    routes=routes,

                    buffer_meters=miles_to_meters(
                        HEATMAP_BUFFER_MILES
                    ),
                )
            )

            coordinates, spacing = (
                cls._generate_sample_points(
                    corridor,
                    projected_lines,
                    inverse,
                )
            )

        except (ValueError, TypeError, IndexError):

            raise WeatherCorridorError(
                "Invalid corridor geometry."
            ) from None

        forecasts = (
            WeatherService.get_forecasts(
                coordinates
            )
        )

        frames = cls._build_forecast_frames(
            coordinates,
            forecasts,
            departure_time,
            load_weight_lbs,
        )

        geographic_corridor = transform(corridor, inverse.transform, interleaved=False)

        projected_samples = MultiPoint([
            inverse.transform(longitude, latitude, direction="INVERSE")
            for latitude, longitude in coordinates
        ])
        if len(coordinates) == 1:
            cells = [corridor]
        else:
            diagram = voronoi_polygons(projected_samples, extend_to=corridor, ordered=True)
            cells = [cell.intersection(corridor) for cell in diagram.geoms]

        forecast_fetch_times = sorted(
            forecast["fetched_at"] for forecast in forecasts.values()
            if forecast.get("fetched_at")
        )

        warnings = []

        incomplete_frames = sum(
            not frame["complete"]
            for frame in frames
        )

        if incomplete_frames:

            warnings.append(
                f"{incomplete_frames} forecast "
                "frame(s) contain missing weather data."
            )

        if spacing > miles_to_meters(
            HEATMAP_GRID_SPACING_MILES
        ):

            warnings.append(
                "Grid spacing was increased "
                "to remain within the weather "
                "sample point limit."
            )

        warnings.append(
            "The heatmap represents sampled "
            "forecast conditions, not continuous "
            "measurements or verified road conditions."
        )

        result = {
            "departure_time": (
                format_utc_datetime(
                    departure_time
                )
            ),

            "load_weight_lbs": load_weight_lbs,

            "buffer_miles": HEATMAP_BUFFER_MILES,

            "grid_spacing_miles": round(
                meters_to_miles(spacing),
                2,
            ),

            "point_count": len(coordinates),

            "forecast_hours": (
                HEATMAP_FORECAST_HOURS
            ),

            "frame_count": len(frames),

            "corridor_geometry": mapping(
                geographic_corridor
            ),

            "cells": [
                mapping(transform(cell, inverse.transform, interleaved=False).intersection(geographic_corridor))
                for cell in cells
            ],

            "forecast_fetched_from": forecast_fetch_times[0] if forecast_fetch_times else None,
            "forecast_fetched_to": forecast_fetch_times[-1] if forecast_fetch_times else None,

            "points": [
                {
                    "id": f"heatmap_{index}",

                    "latitude": coordinate[0],

                    "longitude": coordinate[1],
                }

                for index, coordinate in enumerate(
                    coordinates
                )
            ],

            "frames": frames,

            "warnings": warnings,
        }

        cache.set(
            cache_key,
            result,
            timeout=HEATMAP_CACHE_TIMEOUT,
        )

        logger.info(
            "Generated heatmap points=%s frames=%s",
            len(coordinates),
            len(frames),
        )

        return result
