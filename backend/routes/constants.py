from enum import IntEnum


# Geocoding configuration
GEOCODE_CACHE_TIMEOUT = 60 * 60 * 24

GEOCODE_MIN_QUERY_LENGTH = 3
GEOCODE_MAX_QUERY_LENGTH = 200

GEOCODE_DEFAULT_LIMIT = 5
GEOCODE_MAX_LIMIT = 10

# Routing configuration
ROUTE_CACHE_TIMEOUT = 60 * 30

# Weather configuration
WEATHER_CACHE_TIMEOUT = 60 * 15

# Geographic conversions
METERS_PER_MILE = 1609.344

# Supported checkpoint intervals
CHECKPOINT_INTERVALS = (10, 25, 50)



# Truck routing
ROUTING_PROFILE = "driving-hgv"

MAX_ROUTE_OPTIONS = 3

ALTERNATIVE_ROUTE_MAX_DISTANCE_METERS = 100_000

ALTERNATIVE_ROUTE_WEIGHT_FACTOR = 1.6

ALTERNATIVE_ROUTE_SHARE_FACTOR = 0.6

# Alternative route fallback
MAX_FALLBACK_ATTEMPTS = 8

MAX_ROUTE_DETOUR_FACTOR = 1.6

MIN_WAYPOINT_OFFSET_METERS = 5_000

MAX_WAYPOINT_OFFSET_METERS = 50_000

WAYPOINT_OFFSET_RATIO = 0.15

# Duplicate route detection
ROUTE_OVERLAP_THRESHOLD = 0.90

ROUTE_OVERLAP_BUFFER_METERS = 500

# Routing request limits
MAX_ROUTE_DISTANCE_MILES = 2000


# Checkpoint configuration
DEFAULT_CHECKPOINT_INTERVAL = 25

MAX_CHECKPOINTS_PER_ROUTE = 250

# Departure time validation
MAX_DEPARTURE_DAYS = 5

DEPARTURE_PAST_TOLERANCE_MINUTES = 5

# Floating-point distance tolerance
DISTANCE_EPSILON_METERS = 0.01


# Weather API configuration

WEATHER_FORECAST_DAYS = 7

WEATHER_BATCH_SIZE = 25

WEATHER_MAX_CONCURRENT_REQUESTS = 3

WEATHER_COORDINATE_PRECISION = 4

WEATHER_HOURLY_VARIABLES = (
    "temperature_2m",
    "wind_speed_10m",
    "wind_gusts_10m",
    "rain",
    "showers",
    "snowfall",
    "weather_code",
)

# Weather unit conversions

MILLIMETERS_PER_INCH = 25.4

CENTIMETERS_PER_INCH = 2.54



class RiskLevel(IntEnum):

    LOW = 0

    MODERATE = 1

    HIGH = 2

    SEVERE = 3

    NO_TRAVEL = 4


RISK_LABELS = {
    RiskLevel.LOW: "low",
    RiskLevel.MODERATE: "moderate",
    RiskLevel.HIGH: "high",
    RiskLevel.SEVERE: "severe",
    RiskLevel.NO_TRAVEL: "no_travel",
}


# Wind thresholds (mph)

WIND_MODERATE_THRESHOLD = 25
WIND_HIGH_THRESHOLD = 35
WIND_SEVERE_THRESHOLD = 45
WIND_NO_TRAVEL_THRESHOLD = 55


# Rainfall thresholds (inches/hour)

RAIN_MODERATE_THRESHOLD = 0.10
RAIN_HIGH_THRESHOLD = 0.25
RAIN_SEVERE_THRESHOLD = 0.50
RAIN_NO_TRAVEL_THRESHOLD = 1.00


# Snowfall thresholds (inches/hour)

SNOW_MODERATE_THRESHOLD = 0.5
SNOW_HIGH_THRESHOLD = 1.0
SNOW_SEVERE_THRESHOLD = 2.0
SNOW_NO_TRAVEL_THRESHOLD = 3.0


# Truck load thresholds (lbs)

LOAD_NO_TRAVEL_THRESHOLD = 30000

LOAD_SEVERE_THRESHOLD = 40000


RECOMMENDATION_CRITERIA = (
    "severe_miles",
    "high_miles",
    "average_risk",
    "duration_seconds",
)

RECOMMENDATION_CRITERIA_LABELS = {
    "severe_miles": "Fewest severe-risk miles",
    "high_miles": "Fewest high-risk miles",
    "average_risk": "Lowest average risk score",
    "duration_seconds": "Shortest travel time",
}

RECOMMENDATION_STATUS_AVAILABLE = "recommended"

RECOMMENDATION_STATUS_UNAVAILABLE = "no_eligible_route"

RECOMMENDATION_STATUS_NO_ROUTES = "no_routes"


# Weather corridor configuration

HEATMAP_BUFFER_MILES = 15

HEATMAP_GRID_SPACING_MILES = 20

HEATMAP_MAX_POINTS = 100

HEATMAP_FORECAST_HOURS = 48

HEATMAP_GRID_GROWTH_FACTOR = 1.25

HEATMAP_MAX_GRID_ATTEMPTS = 20

HEATMAP_CACHE_TIMEOUT = 60 * 15


# Analysis API configuration

ANALYSIS_VERSION = "1.0.0"

ANALYSIS_SAFETY_WARNING = (
    "Recommendations are based on sampled "
    "weather forecasts and project-defined "
    "risk rules. Always verify official road "
    "conditions and weather advisories."
)

ANALYSIS_ETA_WARNING = (
    "Estimated travel times do not include "
    "mandatory rest periods, unexpected traffic, "
    "or weather-related delays."
)