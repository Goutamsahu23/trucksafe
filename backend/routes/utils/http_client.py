import logging

import httpx
from django.conf import settings

from routes.exceptions import (
    ExternalAPIError,
    ExternalAPITimeout,
    ExternalAPIRateLimitError,
    ExternalAPIConfigurationError,
)

logger = logging.getLogger(__name__)


def make_request(
    method: str,
    url: str,
    *,
    params: dict | None = None,
    headers: dict | None = None,
    json: dict | None = None,
) -> dict | list:

    try:
        with httpx.Client(timeout=settings.EXTERNAL_API_TIMEOUT) as client:

            response = client.request(
                method=method,
                url=url,
                params=params,
                headers=headers,
                json=json,
            )

        response.raise_for_status()

        return response.json()

    except httpx.TimeoutException:
        logger.warning("External API request timed out")

        raise ExternalAPITimeout() from None

    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code

        logger.warning(
            "External API returned status %s | Method: %s | Host: %s | Path: %s",
            status_code,
            exc.request.method,
            exc.request.url.host,
            exc.request.url.path,
        )

        if status_code == 429:
            raise ExternalAPIRateLimitError() from None

        if status_code in (401, 403):
            raise ExternalAPIConfigurationError() from None

        error = ExternalAPIError()
        error.upstream_status = status_code
        raise error from None

    except httpx.RequestError:
        logger.error("External API connection failed")

        raise ExternalAPIError() from None

    except ValueError:
        logger.error("Invalid external API JSON response")

        raise ExternalAPIError() from None
