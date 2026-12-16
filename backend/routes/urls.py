
from django.urls import path

from .views import (
    health_check,
    geocode_search,
    generate_routes,
    generate_checkpoints,
    generate_route_weather,
    generate_route_risk,
    analyze_routes,
    generate_weather_corridor,
)

app_name = "routes"

urlpatterns = [
    path(
        "health/",
        health_check,
        name="health",
    ),

    path(
        "geocode/",
        geocode_search,
        name="geocode",
    ),

    path(
        "routes/generate/",
        generate_routes,
        name="generate-routes",
    ),

    path(
        "routes/checkpoints/",
        generate_checkpoints,
        name="generate-checkpoints",
    ),

    path(
        "routes/weather/",
        generate_route_weather,
        name="generate-route-weather",
    ),

    path(
        "routes/risk/",
        generate_route_risk,
        name="generate-route-risk",
    ),

    path(
        "routes/recommend/",
        generate_route_risk,
        name="recommend-routes",
    ),

    path(
        "routes/analyze/",
        analyze_routes,
        name="analyze-routes",
    ),

    path(
        "weather/corridor/",
        generate_weather_corridor,
        name="weather-corridor",
    ),
]
