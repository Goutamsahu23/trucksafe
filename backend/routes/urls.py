from django.urls import path

from .views import (
    health_check,
    geocode_search,
    generate_routes,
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
]