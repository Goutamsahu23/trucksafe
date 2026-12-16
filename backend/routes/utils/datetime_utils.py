
from datetime import datetime, timedelta, timezone


def ensure_utc(value: datetime) -> datetime:

    if (
        value.tzinfo is None
        or value.utcoffset() is None
    ):
        raise ValueError(
            "Datetime must include timezone information."
        )

    return value.astimezone(timezone.utc)


def calculate_eta(
    departure_time: datetime,
    elapsed_seconds: float,
) -> datetime:

    departure_time = ensure_utc(departure_time)

    if elapsed_seconds < 0:
        raise ValueError(
            "Elapsed time cannot be negative."
        )

    return departure_time + timedelta(
        seconds=elapsed_seconds
    )


def format_utc_datetime(value: datetime) -> str:

    return ensure_utc(value).isoformat().replace(
        "+00:00",
        "Z",
    )
