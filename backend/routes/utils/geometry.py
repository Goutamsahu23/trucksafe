
from pyproj import Geod, CRS, Transformer

from shapely.geometry import LineString, Point
from shapely.ops import transform,  unary_union

from bisect import bisect_left
import math

from routes.constants import (
    ROUTE_OVERLAP_BUFFER_METERS,
    ROUTE_OVERLAP_THRESHOLD,
)


GEOD = Geod(ellps="WGS84")


def calculate_distance_meters(
    origin: list[float],
    destination: list[float],
) -> float:

    _, _, distance = GEOD.inv(
        origin[0],
        origin[1],
        destination[0],
        destination[1],
    )

    return distance


def calculate_midpoint(
    origin: list[float],
    destination: list[float],
) -> list[float]:

    midpoint = GEOD.npts(
        origin[0],
        origin[1],
        destination[0],
        destination[1],
        1,
    )[0]

    return list(midpoint)


def generate_offset_waypoint(
    origin: list[float],
    destination: list[float],
    offset_meters: float,
    side: int,
    *,
    fraction: float = 0.5,
) -> list[float]:

    course, _, distance = GEOD.inv(*origin, *destination)
    anchor_lon, anchor_lat, _ = GEOD.fwd(*origin, course, distance * fraction)
    bearing, _, _ = GEOD.inv(
        anchor_lon,
        anchor_lat,
        destination[0],
        destination[1],
    )

    offset_bearing = bearing + (90 * side)

    longitude, latitude, _ = GEOD.fwd(
        anchor_lon,
        anchor_lat,
        offset_bearing,
        offset_meters,
    )

    return [longitude, latitude]


def calculate_route_overlap(
    first_coordinates: list,
    second_coordinates: list,
) -> float:

    if (
        len(first_coordinates) < 2
        or len(second_coordinates) < 2
    ):
        return 0.0

    first_line = LineString(first_coordinates)
    second_line = LineString(second_coordinates)

    midpoint = first_line.interpolate(
        0.5,
        normalized=True,
    )

    local_crs = CRS.from_proj4(
        f"+proj=aeqd "
        f"+lat_0={midpoint.y} "
        f"+lon_0={midpoint.x} "
        f"+datum=WGS84 +units=m +no_defs"
    )

    transformer = Transformer.from_crs(
        "EPSG:4326",
        local_crs,
        always_xy=True,
    )

    first_projected = transform(
        transformer.transform,
        first_line,
    )

    second_projected = transform(
        transformer.transform,
        second_line,
    )

    if (
        first_projected.length == 0
        or second_projected.length == 0
    ):
        return 0.0

    first_overlap = first_projected.intersection(
        second_projected.buffer(
            ROUTE_OVERLAP_BUFFER_METERS
        )
    ).length / first_projected.length

    second_overlap = second_projected.intersection(
        first_projected.buffer(
            ROUTE_OVERLAP_BUFFER_METERS
        )
    ).length / second_projected.length

    return min(first_overlap, second_overlap)


def are_routes_duplicate(
    first_coordinates: list,
    second_coordinates: list,
) -> bool:

    overlap = calculate_route_overlap(
        first_coordinates,
        second_coordinates,
    )

    return overlap >= ROUTE_OVERLAP_THRESHOLD




def calculate_cumulative_distances(
    coordinates: list,
) -> list[float]:

    if len(coordinates) < 2:
        raise ValueError(
            "Route geometry requires at least two points."
        )

    for coordinate in coordinates:

        if len(coordinate) < 2:
            raise ValueError("Invalid route coordinate.")

        longitude, latitude = coordinate[:2]

        if (
            not math.isfinite(longitude)
            or not math.isfinite(latitude)
            or not -180 <= longitude <= 180
            or not -90 <= latitude <= 90
        ):
            raise ValueError("Invalid route coordinate.")

    cumulative_distances = [0.0]

    for index in range(1, len(coordinates)):

        segment_distance = calculate_distance_meters(
            coordinates[index - 1],
            coordinates[index],
        )

        cumulative_distances.append(
            cumulative_distances[-1]
            + segment_distance
        )

    return cumulative_distances


def interpolate_coordinate(
    start: list,
    end: list,
    fraction: float,
) -> list[float]:

    if fraction <= 0:
        return list(start[:2])

    if fraction >= 1:
        return list(end[:2])

    bearing, _, distance = GEOD.inv(
        start[0],
        start[1],
        end[0],
        end[1],
    )

    if distance == 0:
        return list(start[:2])

    longitude, latitude, _ = GEOD.fwd(
        start[0],
        start[1],
        bearing,
        distance * fraction,
    )

    return [longitude, latitude]


def get_coordinate_at_distance(
    coordinates: list,
    cumulative_distances: list[float],
    target_distance: float,
) -> list[float]:

    total_distance = cumulative_distances[-1]

    if target_distance <= 0:
        return list(coordinates[0][:2])

    if target_distance >= total_distance:
        return list(coordinates[-1][:2])

    end_index = bisect_left(
        cumulative_distances,
        target_distance,
    )

    start_index = end_index - 1

    start_distance = cumulative_distances[
        start_index
    ]

    end_distance = cumulative_distances[
        end_index
    ]

    segment_distance = (
        end_distance - start_distance
    )

    if segment_distance <= 0:
        return list(coordinates[end_index][:2])

    fraction = (
        target_distance - start_distance
    ) / segment_distance

    return interpolate_coordinate(
        coordinates[start_index],
        coordinates[end_index],
        fraction,
    )




def create_local_transformers(
    longitude: float,
    latitude: float,
):

    geographic_crs = CRS.from_epsg(4326)

    projected_crs = CRS.from_proj4(
        f"+proj=aeqd "
        f"+lat_0={latitude} "
        f"+lon_0={longitude} "
        "+datum=WGS84 "
        "+units=m "
        "+no_defs"
    )

    forward = Transformer.from_crs(
        geographic_crs,
        projected_crs,
        always_xy=True,
    )

    inverse = Transformer.from_crs(
        projected_crs,
        geographic_crs,
        always_xy=True,
    )

    return forward, inverse


def create_route_corridor(
    routes: list[dict],
    buffer_meters: float,
):

    if not routes:
        raise ValueError("No routes provided.")

    route_lines = []

    for route in routes:

        coordinates = route.get(
            "geometry", {}
        ).get("coordinates", [])

        if len(coordinates) < 2:

            raise ValueError(
                "Invalid route geometry."
            )

        line = LineString(coordinates)

        if line.is_empty or line.length == 0:

            raise ValueError(
                "Route geometry has zero length."
            )

        route_lines.append(line)

    combined_lines = unary_union(
        route_lines
    )

    center = combined_lines.centroid

    forward, inverse = (
        create_local_transformers(
            longitude=center.x,
            latitude=center.y,
        )
    )

    projected_lines = [
        transform(
            forward.transform,
            line,
        )

        for line in route_lines
    ]

    corridor = unary_union([
        line.buffer(buffer_meters)

        for line in projected_lines
    ])

    if corridor.is_empty:

        raise ValueError(
            "Unable to generate route corridor."
        )

    return (
        corridor,
        projected_lines,
        inverse,
    )
