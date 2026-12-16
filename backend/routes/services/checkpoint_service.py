
import logging
import math

from bisect import bisect_left
from datetime import datetime

from routes.constants import (
    CHECKPOINT_INTERVALS,
    DEFAULT_CHECKPOINT_INTERVAL,
    MAX_CHECKPOINTS_PER_ROUTE,
    DISTANCE_EPSILON_METERS,
)

from routes.exceptions import (
    CheckpointGenerationError,
)

from routes.utils.conversions import (
    miles_to_meters,
    meters_to_miles,
)

from routes.utils.geometry import (
    calculate_cumulative_distances,
    get_coordinate_at_distance,
)

from routes.utils.datetime_utils import (
    ensure_utc,
    calculate_eta,
    format_utc_datetime,
)


logger = logging.getLogger(__name__)


class CheckpointService:

    @staticmethod
    def _generate_target_distances(
        total_distance: float,
        interval_miles: int,
    ) -> list[float]:

        interval_meters = miles_to_meters(
            interval_miles
        )

        checkpoint_count = (
            math.ceil(
                total_distance / interval_meters
            ) + 1
        )

        if checkpoint_count > MAX_CHECKPOINTS_PER_ROUTE:
            raise CheckpointGenerationError(
                "Too many checkpoints. "
                "Select a larger checkpoint interval."
            )

        targets = [0.0]

        current_distance = interval_meters

        while (
            current_distance
            < total_distance - DISTANCE_EPSILON_METERS
        ):

            targets.append(current_distance)

            current_distance += interval_meters

        targets.append(total_distance)

        return targets

    @staticmethod
    def _build_time_profile(
        route: dict,
        cumulative_distances: list[float],
    ) -> list[tuple[float, float]] | None:

        steps = route.get("steps", [])

        if not steps:
            return None

        total_duration = route["duration_seconds"]

        geometry_distance = cumulative_distances[-1]

        last_index = len(cumulative_distances) - 1

        profile = [(0.0, 0.0)]

        elapsed_seconds = 0.0

        previous_end = 0

        for step in steps:

            way_points = step.get("way_points", [])

            duration = step.get(
                "duration_seconds"
            )

            if (
                not isinstance(way_points, (list, tuple))
                or len(way_points) != 2
                or not isinstance(duration, (int, float))
                or not math.isfinite(duration)
                or duration < 0
            ):
                return None

            start_index, end_index = way_points

            if (
                type(start_index) is not int
                or type(end_index) is not int
                or start_index != previous_end
                or start_index < 0
                or end_index < start_index
                or end_index > last_index
            ):
                return None

            start_distance = cumulative_distances[
                start_index
            ]

            end_distance = cumulative_distances[
                end_index
            ]

            # Zero-distance arrival or maneuver steps
            if end_distance == start_distance:

                if duration > 0:
                    return None

                previous_end = end_index
                continue

            elapsed_seconds += duration

            profile.append((
                end_distance,
                elapsed_seconds,
            ))

            previous_end = end_index

        # Ensure steps cover the entire geometry.
        if previous_end != last_index:
            return None

        if (
            len(profile) < 2
            or elapsed_seconds <= 0
        ):
            return None

        if abs(
            profile[-1][0] - geometry_distance
        ) > DISTANCE_EPSILON_METERS:
            return None

        # Reject materially inconsistent step durations.
        duration_ratio = (
            total_duration / elapsed_seconds
        )

        if not 0.95 <= duration_ratio <= 1.05:
            return None

        # Correct minor provider rounding differences.
        return [
            (
                distance,
                elapsed * duration_ratio,
            )
            for distance, elapsed in profile
        ]

    @staticmethod
    def _estimate_elapsed_seconds(
        target_geometry_distance: float,
        total_geometry_distance: float,
        total_duration: float,
        time_profile: list | None,
        profile_distances: list | None,
    ) -> float:

        if target_geometry_distance <= 0:
            return 0.0

        if (
            target_geometry_distance
            >= total_geometry_distance
        ):
            return total_duration

        # Fallback: distance-proportional ETA
        if not time_profile:

            fraction = (
                target_geometry_distance
                / total_geometry_distance
            )

            return fraction * total_duration

        end_index = bisect_left(
            profile_distances,
            target_geometry_distance,
        )

        start_index = end_index - 1

        start_distance, start_time = time_profile[
            start_index
        ]

        end_distance, end_time = time_profile[
            end_index
        ]

        distance_difference = (
            end_distance - start_distance
        )

        if distance_difference <= 0:
            return end_time

        fraction = (
            target_geometry_distance - start_distance
        ) / distance_difference

        return start_time + (
            fraction * (end_time - start_time)
        )

    @classmethod
    def generate_checkpoints(
        cls,
        route: dict,
        departure_time: datetime,
        interval_miles: int = DEFAULT_CHECKPOINT_INTERVAL,
    ) -> dict:

        if interval_miles not in CHECKPOINT_INTERVALS:
            raise CheckpointGenerationError(
                "Checkpoint interval must be "
                "10, 25 or 50 miles."
            )

        departure_time = ensure_utc(
            departure_time
        )

        coordinates = route.get(
            "geometry", {}
        ).get("coordinates", [])

        total_distance = route.get(
            "distance_meters", 0
        )

        total_duration = route.get(
            "duration_seconds", 0
        )

        if (
            not math.isfinite(total_distance)
            or not math.isfinite(total_duration)
            or total_distance <= 0
            or total_duration <= 0
        ):
            raise CheckpointGenerationError(
                "Invalid route distance or duration."
            )

        try:
            cumulative_distances = (
                calculate_cumulative_distances(
                    coordinates
                )
            )

        except (ValueError, TypeError, IndexError):
            raise CheckpointGenerationError(
                "Invalid route geometry."
            ) from None

        total_geometry_distance = (
            cumulative_distances[-1]
        )

        if total_geometry_distance <= 0:
            raise CheckpointGenerationError(
                "Route geometry has zero distance."
            )

        targets = cls._generate_target_distances(
            total_distance,
            interval_miles,
        )

        time_profile = cls._build_time_profile(
            route,
            cumulative_distances,
        )

        profile_distances = (
            [point[0] for point in time_profile]
            if time_profile
            else None
        )

        eta_method = (
            "route_steps"
            if time_profile
            else "distance_proportional"
        )

        checkpoints = []

        previous_distance = 0.0

        for index, target_distance in enumerate(targets):

            # Map provider-reported route distance
            # onto measured geometry distance.
            geometry_target = (
                target_distance / total_distance
            ) * total_geometry_distance

            longitude, latitude = (
                get_coordinate_at_distance(
                    coordinates,
                    cumulative_distances,
                    geometry_target,
                )
            )

            elapsed_seconds = (
                cls._estimate_elapsed_seconds(
                    target_geometry_distance=geometry_target,
                    total_geometry_distance=total_geometry_distance,
                    total_duration=total_duration,
                    time_profile=time_profile,
                    profile_distances=profile_distances,
                )
            )

            eta = calculate_eta(
                departure_time,
                elapsed_seconds,
            )

            if index == 0:
                checkpoint_type = "origin"

            elif index == len(targets) - 1:
                checkpoint_type = "destination"

            else:
                checkpoint_type = "intermediate"

            segment_distance = (
                target_distance - previous_distance
            )

            checkpoints.append({
                "id": f"{route['id']}_cp_{index}",
                "index": index,
                "type": checkpoint_type,

                "latitude": latitude,
                "longitude": longitude,

                "distance_meters": target_distance,

                "distance_miles": round(
                    meters_to_miles(target_distance),
                    4,
                ),

                "segment_distance_meters": (
                    segment_distance
                ),

                "segment_distance_miles": round(
                    meters_to_miles(segment_distance),
                    4,
                ),

                "elapsed_seconds": round(
                    elapsed_seconds,
                    3,
                ),

                "eta": format_utc_datetime(eta),
            })

            previous_distance = target_distance

        logger.info(
            "Generated %s checkpoints for %s using %s",
            len(checkpoints),
            route["id"],
            eta_method,
        )

        return {
            "checkpoint_interval_miles": interval_miles,

            "checkpoint_count": len(checkpoints),

            "eta_method": eta_method,

            "departure_time": format_utc_datetime(
                departure_time
            ),

            "arrival_time": checkpoints[-1]["eta"],

            "checkpoints": checkpoints,
        }
