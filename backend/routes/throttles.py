
from rest_framework.throttling import AnonRateThrottle


class GeocodeRateThrottle(AnonRateThrottle):
    scope = "geocode"


class RouteAnalysisRateThrottle(AnonRateThrottle):
    scope = "route_analysis"


class WeatherCorridorRateThrottle(AnonRateThrottle):
    scope = "weather_corridor"
