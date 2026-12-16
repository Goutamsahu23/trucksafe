from django.urls import path

from .views import (
    health_check,
    geocode_search,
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
]