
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
