
from rest_framework.exceptions import APIException


class ExternalAPIError(APIException):
    status_code = 502
    default_detail = "An external service request failed."
    default_code = "external_api_error"


class ExternalAPITimeout(APIException):
    status_code = 504
    default_detail = "An external service took too long to respond."
    default_code = "external_api_timeout"


class ExternalAPIRateLimitError(APIException):
    status_code = 503
    default_detail = (
        "External service request limit reached. "
        "Please try again later."
    )
    default_code = "external_api_rate_limit"


class ExternalAPIConfigurationError(APIException):
    status_code = 503
    default_detail = "External service is not configured correctly."
    default_code = "external_api_configuration_error"


class RouteNotFoundError(APIException):
    status_code = 404
    default_detail = (
        "No suitable truck route could be found "
        "between the selected locations."
    )
    default_code = "route_not_found"


class CheckpointGenerationError(APIException):
    status_code = 422

    default_detail = (
        "Unable to generate checkpoints "
        "for the selected route."
    )

    default_code = "checkpoint_generation_error"    


class WeatherForecastError(APIException):

    status_code = 502

    default_detail = (
        "Unable to retrieve valid weather forecast data."
    )

    default_code = "weather_forecast_error"



class WeatherCorridorError(APIException):

    status_code = 422

    default_detail = (
        "Unable to generate the weather corridor."
    )

    default_code = "weather_corridor_error"