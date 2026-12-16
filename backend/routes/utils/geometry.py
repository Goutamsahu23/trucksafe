
from pyproj import Geod, CRS, Transformer

from shapely.geometry import LineString
from shapely.ops import transform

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
) -> list[float]:

    midpoint = calculate_midpoint(
        origin,
        destination,
    )

    bearing, _, _ = GEOD.inv(
        midpoint[0],
        midpoint[1],
        destination[0],
        destination[1],
    )

    offset_bearing = bearing + (90 * side)

    longitude, latitude, _ = GEOD.fwd(
        midpoint[0],
        midpoint[1],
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
