
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from django.core.cache import cache
from django.utils import timezone as django_timezone

from rest_framework.test import APIClient

from routes.services.analysis_service import (
    AnalysisService,
)

from routes.services.routing_service import (
    RoutingService,
)

from routes.services.checkpoint_service import (
    CheckpointService,
)

from routes.services.weather_service import (
    WeatherService,
)

from routes.services.risk_service import (
    RiskService,
)

from routes.services.recommendation_service import (
    RecommendationService,
)

from routes.exceptions import (
    ExternalAPITimeout,
    ExternalAPIError,
    RouteNotFoundError,
)


ORIGIN = {
    "label": "Chicago, Illinois, USA",
    "latitude": 41.8781,
    "longitude": -87.6298,
}

DESTINATION = {
    "label": "Detroit, Michigan, USA",
    "latitude": 42.3314,
    "longitude": -83.0458,
}

DEPARTURE = datetime(
    2026, 1, 1, 8, 0,
    tzinfo=timezone.utc,
)


@pytest.fixture(autouse=True)
def clear_cache():

    cache.clear()

    yield

    cache.clear()


@pytest.fixture
def client():

    return APIClient()


def make_route():

    return {
        "id": "route_1",

        "name": "Route 1",

        "distance_miles": 100,

        "distance_meters": 160934.4,

        "duration_seconds": 7200,

        "duration_formatted": "2h 0m",

        "geometry": {
            "type": "LineString",

            "coordinates": [
                [-87.6298, 41.8781],
                [-83.0458, 42.3314],
            ],
        },

        "steps": [],
    }


def make_risk_route(
    eligible=True,
    severe_miles=0,
):

    return {
        **make_route(),

        "eta_method": "route_steps",

        "checkpoints": [],

        "weather_coverage": {
            "complete": True,

            "missing_checkpoints": 0,
        },

        "risk_summary": {
            "weather_complete": True,

            "eligible_for_recommendation": eligible,

            "has_no_travel_checkpoint": (
                not eligible
            ),

            "has_no_travel_segment": (
                not eligible
            ),

            "risk_miles": {
                "low": (
                    100 - severe_miles
                    if eligible
                    else 0
                ),

                "moderate": 0,

                "high": 0,

                "severe": severe_miles,

                "no_travel": (
                    0 if eligible else 100
                ),

                "unknown": 0,
            },

            "exclusion_reasons": (
                []
                if eligible
                else [
                    "Route contains a no-travel condition."
                ]
            ),
        },

        "recommendation": {
            "exclusion_reasons": (
                []
                if eligible
                else [
                    "Route contains a no-travel condition."
                ]
            ),
        },
    }


def make_recommendation_result(
    eligible=True,
    severe_miles=0,
):

    return {
        "routes": [
            make_risk_route(
                eligible=eligible,

                severe_miles=severe_miles,
            ),
        ],

        "recommendation": {
            "recommended_route_id": (
                "route_1" if eligible else None
            ),

            "eligible_route_count": (
                1 if eligible else 0
            ),

            "explanation": (
                "Route 1 is the only eligible route."

                if eligible

                else "No eligible route was found."
            ),
        },
    }


def make_request_body():

    return {
        "origin": ORIGIN.copy(),

        "destination": DESTINATION.copy(),

        "departure_time": (
            django_timezone.now()
            + timedelta(hours=1)
        ).isoformat(),

        "checkpoint_interval_miles": 25,

        "load_weight_lbs": 45000,
    }


def make_analysis_arguments():

    return {
        "origin": ORIGIN.copy(),

        "destination": DESTINATION.copy(),

        "departure_time": DEPARTURE,

        "checkpoint_interval_miles": 25,

        "load_weight_lbs": 45000,
    }


@patch.object(
    RoutingService,
    "generate_routes",
)
def test_generate_routes(mock_routing):

    mock_routing.return_value = [
        make_route()
    ]

    result = AnalysisService.generate_routes(
        ORIGIN,
        DESTINATION,
    )

    assert len(result) == 1

    mock_routing.assert_called_once_with(
        origin=[
            -87.6298,
            41.8781,
        ],

        destination=[
            -83.0458,
            42.3314,
        ],
    )


@patch.object(
    AnalysisService,
    "generate_routes",
)
@patch.object(
    CheckpointService,
    "generate_checkpoints",
)
def test_generate_checkpoints(
    mock_checkpoints,
    mock_routes,
):

    mock_routes.return_value = [
        make_route()
    ]

    mock_checkpoints.return_value = {
        "checkpoint_count": 5,

        "checkpoints": [],

        "eta_method": "route_steps",
    }

    result = (
        AnalysisService.generate_routes_with_checkpoints(
            origin=ORIGIN,

            destination=DESTINATION,

            departure_time=DEPARTURE,

            checkpoint_interval_miles=25,
        )
    )

    assert result[0]["checkpoint_count"] == 5

    mock_checkpoints.assert_called_once()


@patch.object(
    AnalysisService,
    "generate_routes_with_checkpoints",
)
@patch.object(
    WeatherService,
    "enrich_routes",
)
def test_generate_weather(
    mock_weather,
    mock_checkpoints,
):

    checkpoint_routes = [
        make_route()
    ]

    mock_checkpoints.return_value = (
        checkpoint_routes
    )

    mock_weather.return_value = [
        {
            **make_route(),

            "weather_coverage": {
                "complete": True,
            },
        },
    ]

    result = (
        AnalysisService.generate_routes_with_weather(
            origin=ORIGIN,

            destination=DESTINATION,

            departure_time=DEPARTURE,

            checkpoint_interval_miles=25,
        )
    )

    assert result[0]["weather_coverage"][
        "complete"
    ] is True

    mock_weather.assert_called_once_with(
        checkpoint_routes
    )


@patch.object(
    AnalysisService,
    "generate_routes_with_weather",
)
@patch.object(
    RiskService,
    "evaluate_routes",
)
def test_generate_risk(
    mock_risk,
    mock_weather,
):

    weather_routes = [
        make_route()
    ]

    mock_weather.return_value = (
        weather_routes
    )

    mock_risk.return_value = [
        make_risk_route()
    ]

    result = (
        AnalysisService.generate_routes_with_risk(
            **make_analysis_arguments()
        )
    )

    assert result[0]["risk_summary"][
        "eligible_for_recommendation"
    ] is True

    mock_risk.assert_called_once_with(
        routes=weather_routes,

        load_weight_lbs=45000,
    )


@patch.object(
    AnalysisService,
    "generate_routes_with_risk",
)
@patch.object(
    RecommendationService,
    "recommend_routes",
)
def test_complete_analysis(
    mock_recommendation,
    mock_risk,
):

    risk_routes = [
        make_risk_route()
    ]

    mock_risk.return_value = risk_routes

    mock_recommendation.return_value = (
        make_recommendation_result()
    )

    result = AnalysisService.analyze(
        **make_analysis_arguments()
    )

    assert result["route_count"] == 1

    assert result["eligible_route_count"] == 1

    assert result["recommended_route_id"] == (
        "route_1"
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_1"

    assert result["metadata"][
        "analysis_version"
    ] == "1.0.0"

    mock_recommendation.assert_called_once_with(
        risk_routes
    )


@patch.object(
    AnalysisService,
    "generate_routes_with_risk",
)
@patch.object(
    RecommendationService,
    "recommend_routes",
)
def test_no_eligible_route(
    mock_recommendation,
    mock_risk,
):

    mock_risk.return_value = [
        make_risk_route(
            eligible=False
        )
    ]

    mock_recommendation.return_value = (
        make_recommendation_result(
            eligible=False
        )
    )

    result = AnalysisService.analyze(
        **make_analysis_arguments()
    )

    assert result["recommended_route_id"] is None

    assert result["eligible_route_count"] == 0

    assert result["route_count"] == 1

    assert (
        "No eligible route was found."
        in result["warnings"]
    )


@patch.object(
    AnalysisService,
    "generate_routes_with_risk",
)
@patch.object(
    RecommendationService,
    "recommend_routes",
)
def test_severe_risk_warning(
    mock_recommendation,
    mock_risk,
):

    mock_risk.return_value = [
        make_risk_route(
            severe_miles=25
        )
    ]

    mock_recommendation.return_value = (
        make_recommendation_result(
            severe_miles=25
        )
    )

    result = AnalysisService.analyze(
        **make_analysis_arguments()
    )

    assert any(
        "severe-risk" in warning

        for warning in result["warnings"]
    )


def test_route_count_warning():

    warnings = (
        AnalysisService.get_route_count_warnings(
            [make_route()]
        )
    )

    assert len(warnings) == 1

    assert "Only 1" in warnings[0]


def test_weather_coverage_warning():

    route = {
        **make_route(),

        "weather_coverage": {
            "complete": False,

            "missing_checkpoints": 3,
        },
    }

    warnings = AnalysisService.get_weather_warnings(
        [route]
    )

    assert len(warnings) == 1

    assert "3 checkpoint(s)" in warnings[0]


def test_proportional_eta_warning():

    route = {
        **make_route(),

        "eta_method": "distance_proportional",
    }

    warnings = AnalysisService.get_weather_warnings(
        [route]
    )

    assert len(warnings) == 1

    assert "distance-proportional" in warnings[0]


@patch.object(
    AnalysisService,
    "generate_routes_with_risk",
)
@patch.object(
    RecommendationService,
    "recommend_routes",
)
def test_duplicate_warnings_removed(
    mock_recommendation,
    mock_risk,
):

    mock_risk.return_value = [
        make_risk_route()
    ]

    recommendation_result = (
        make_recommendation_result()
    )

    recommendation_result["warnings"] = [
        "Repeated warning",

        "Repeated warning",
    ]

    mock_recommendation.return_value = (
        recommendation_result
    )

    result = AnalysisService.analyze(
        **make_analysis_arguments()
    )

    assert result["warnings"].count(
        "Repeated warning"
    ) == 1


@patch.object(
    AnalysisService,
    "analyze",
)
def test_analysis_endpoint(
    mock_analysis,
    client,
):

    mock_analysis.return_value = {
        "route_count": 1,

        "recommended_route_id": "route_1",

        "eligible_route_count": 1,

        **make_recommendation_result(),
        "routes": [{"geometry": {"type": "LineString", "coordinates": [[-87, 41], [-86, 42]]}}],
    }

    response = client.post(
        "/api/routes/analyze/",

        make_request_body(),

        format="json",
    )

    assert response.status_code == 200

    assert response.data[
        "recommended_route_id"
    ] == "route_1"

    mock_analysis.assert_called_once()


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/routes/risk/",
        "/api/routes/recommend/",
        "/api/routes/analyze/",
    ],
)
@patch.object(
    AnalysisService,
    "analyze",
)
def test_compatible_endpoints(
    mock_analysis,
    endpoint,
    client,
):

    mock_analysis.return_value = {
        "routes": [],
        "recommended_route_id": "route_1",
    }

    response = client.post(
        endpoint,

        make_request_body(),

        format="json",
    )

    assert response.status_code == 200

    assert response.data[
        "recommended_route_id"
    ] == "route_1"


@pytest.mark.parametrize(
    "field,value",
    [
        ("load_weight_lbs", -100),

        ("checkpoint_interval_miles", 15),

        (
            "departure_time",
            "2020-01-01T08:00:00Z",
        ),

        (
            "departure_time",
            "2026-01-01T08:00:00",
        ),
    ],
)
def test_invalid_analysis_inputs(
    field,
    value,
    client,
):

    body = make_request_body()

    body[field] = value

    response = client.post(
        "/api/routes/analyze/",

        body,

        format="json",
    )

    assert response.status_code == 400


def test_missing_load_weight(client):

    body = make_request_body()

    del body["load_weight_lbs"]

    response = client.post(
        "/api/routes/analyze/",

        body,

        format="json",
    )

    assert response.status_code == 400


def test_identical_locations(client):

    body = make_request_body()

    body["destination"] = body["origin"]

    response = client.post(
        "/api/routes/analyze/",

        body,

        format="json",
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "exception_class,expected_status",
    [
        (ExternalAPITimeout, 504),

        (ExternalAPIError, 502),

        (RouteNotFoundError, 404),
    ],
)
def test_upstream_error_handling(
    exception_class,
    expected_status,
    client,
):

    with patch.object(
        RoutingService,
        "generate_routes",

        side_effect=exception_class(),
    ):

        response = client.post(
            "/api/routes/analyze/",

            make_request_body(),

            format="json",
        )

    assert response.status_code == expected_status


def test_corridor_uses_snapshot_after_departure(client):
    body = make_request_body()
    geometry = make_route()["geometry"]
    with patch.object(AnalysisService, "analyze", return_value={"routes": [{"geometry": geometry}]}):
        analysis = client.post("/api/routes/analyze/", body, format="json")
    snapshot = analysis.data["corridor_snapshot"]

    with (
        patch("routes.serializers.timezone.now", return_value=datetime.now(timezone.utc) + timedelta(days=2)),
        patch.object(AnalysisService, "generate_routes") as reroute,
        patch("routes.views.HeatmapService.generate_corridor", return_value={"warnings": []}) as corridor,
    ):
        response = client.post("/api/weather/corridor/", {"snapshot": snapshot}, format="json")
        invalid = client.post("/api/weather/corridor/", {"snapshot": snapshot + "x"}, format="json")

    assert response.status_code == 200
    assert invalid.status_code == 400
    reroute.assert_not_called()
    assert corridor.call_args.kwargs["routes"] == [{"geometry": geometry}]
