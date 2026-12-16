
from routes.constants import METERS_PER_MILE

from routes.constants import (
    MILLIMETERS_PER_INCH,
    CENTIMETERS_PER_INCH,
)


def meters_to_miles(meters: float) -> float:
    return meters / METERS_PER_MILE


def miles_to_meters(miles: float) -> float:
    return miles * METERS_PER_MILE


def seconds_to_minutes(seconds: float) -> float:
    return seconds / 60


def seconds_to_hours(seconds: float) -> float:
    return seconds / 3600


def format_duration(seconds: float) -> str:

    total_minutes = round(seconds / 60)

    hours, minutes = divmod(total_minutes, 60)

    return f"{hours}h {minutes}m"



def millimeters_to_inches(
    millimeters: float,
) -> float:

    return millimeters / MILLIMETERS_PER_INCH


def centimeters_to_inches(
    centimeters: float,
) -> float:

    return centimeters / CENTIMETERS_PER_INCH


def celsius_to_fahrenheit(
    celsius: float,
) -> float:

    return (celsius * 9 / 5) + 32


def kilometers_per_hour_to_mph(
    speed: float,
) -> float:

    return speed / 1.609344
