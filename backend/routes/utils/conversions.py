
from routes.constants import METERS_PER_MILE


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
