
from copy import deepcopy

import pytest

from routes.services.recommendation_service import (
    RecommendationService,
)


def make_route(
    route_id="route_1",
    severe=0,
    high=0,
    average=0,
    duration=18000,
    distance=250,
    no_travel=0,
    unknown=0,
    weather_complete=True,
    eligible=True,
):

    return {
        "id": route_id,

        "name": route_id,

        "distance_miles": distance,

        "duration_seconds": duration,

        "risk_summary": {
            "risk_miles": {
                "severe": severe,

                "high": high,

                "no_travel": no_travel,

                "unknown": unknown,
            },

            "average_risk": average,

            "total_segment_miles": distance,

            "weather_complete": weather_complete,

            "has_no_travel_checkpoint": (
                no_travel > 0
            ),

            "has_no_travel_segment": (
                no_travel > 0
            ),

            "eligible_for_recommendation": eligible,

            "exclusion_reasons": [],
        },
    }


def test_fewest_severe_miles_priority():

    routes = [
        make_route(
            "route_1",
            severe=20,
            high=0,
            average=0.4,
            duration=10000,
        ),

        make_route(
            "route_2",
            severe=0,
            high=50,
            average=1.5,
            duration=20000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    recommendation = result["recommendation"]

    assert recommendation[
        "recommended_route_id"
    ] == "route_2"

    assert recommendation[
        "deciding_criterion"
    ] == "severe_miles"


def test_fewest_high_miles_priority():

    routes = [
        make_route(
            "route_1",
            severe=0,
            high=40,
            average=0.8,
            duration=10000,
        ),

        make_route(
            "route_2",
            severe=0,
            high=10,
            average=1.2,
            duration=20000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_2"

    assert result["recommendation"][
        "deciding_criterion"
    ] == "high_miles"


def test_lowest_average_risk_priority():

    routes = [
        make_route(
            "route_1",
            average=1.2,
            duration=10000,
        ),

        make_route(
            "route_2",
            average=0.5,
            duration=20000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_2"

    assert result["recommendation"][
        "deciding_criterion"
    ] == "average_risk"


def test_shortest_duration_priority():

    routes = [
        make_route(
            "route_1",
            duration=20000,
        ),

        make_route(
            "route_2",
            duration=10000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_2"

    assert result["recommendation"][
        "deciding_criterion"
    ] == "duration_seconds"


def test_no_travel_route_excluded():

    routes = [
        make_route(
            "route_1",
            duration=10000,
            no_travel=10,
            eligible=False,
        ),

        make_route(
            "route_2",
            duration=20000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_2"

    assert result["routes"][0]["recommendation"][
        "rank"
    ] is None

    assert result["routes"][0]["recommendation"][
        "eligible"
    ] is False


def test_incomplete_weather_excluded():

    routes = [
        make_route(
            "route_1",
            average=None,
            weather_complete=False,
            unknown=25,
            eligible=False,
        ),

        make_route("route_2"),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_2"

    assert result["recommendation"][
        "excluded_route_count"
    ] == 1


def test_no_eligible_routes():

    routes = [
        make_route(
            "route_1",
            no_travel=10,
            eligible=False,
        ),

        make_route(
            "route_2",
            weather_complete=False,
            eligible=False,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    recommendation = result["recommendation"]

    assert recommendation["status"] == (
        "no_eligible_route"
    )

    assert recommendation[
        "recommended_route_id"
    ] is None

    assert recommendation[
        "eligible_route_count"
    ] == 0

    assert recommendation[
        "comparison_with_fastest"
    ] is None


def test_empty_routes():

    result = RecommendationService.recommend_routes(
        []
    )

    assert result["routes"] == []

    assert result["recommendation"][
        "status"
    ] == "no_routes"

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


def test_only_one_eligible_route():

    result = RecommendationService.recommend_routes(
        [make_route()]
    )

    assert result["recommendation"][
        "deciding_criterion"
    ] == "only_eligible_route"

    assert result["routes"][0]["recommendation"][
        "rank"
    ] == 1


def test_deterministic_tie_breaker():

    routes = [
        make_route("route_2"),

        make_route("route_1"),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] == "route_1"

    assert result["recommendation"][
        "deciding_criterion"
    ] == "equal_metrics"


def test_ranked_route_ids():

    routes = [
        make_route(
            "route_1",
            severe=30,
        ),

        make_route(
            "route_2",
            severe=0,
        ),

        make_route(
            "route_3",
            severe=50,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert result["recommendation"][
        "ranked_route_ids"
    ] == [
        "route_2",
        "route_1",
        "route_3",
    ]

    assert [
        route["recommendation"]["rank"]

        for route in result["routes"]
    ] == [2, 1, 3]


def test_preserves_original_route_order():

    routes = [
        make_route(
            "route_1",
            severe=20,
        ),

        make_route(
            "route_2",
            severe=0,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    assert [
        route["id"]
        for route in result["routes"]
    ] == ["route_1", "route_2"]


def test_fastest_route_comparison():

    routes = [
        make_route(
            "route_1",
            severe=50,
            high=60,
            average=1.90,
            duration=17400,
            distance=260,
        ),

        make_route(
            "route_2",
            severe=0,
            high=20,
            average=0.85,
            duration=20400,
            distance=310,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    comparison = result["recommendation"][
        "comparison_with_fastest"
    ]

    assert comparison[
        "additional_duration_minutes"
    ] == 50

    assert comparison[
        "additional_distance_miles"
    ] == 50

    assert comparison[
        "severe_miles_saved"
    ] == 50

    assert comparison[
        "high_miles_saved"
    ] == 40

    assert comparison[
        "average_risk_reduction"
    ] == pytest.approx(1.05)


def test_fastest_route_also_recommended():

    routes = [
        make_route(
            "route_1",
            duration=10000,
        ),

        make_route(
            "route_2",
            duration=20000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    comparison = result["recommendation"][
        "comparison_with_fastest"
    ]

    assert comparison["same_as_fastest"] is True

    assert comparison[
        "additional_duration_seconds"
    ] == 0


def test_fastest_route_can_be_excluded():

    routes = [
        make_route(
            "route_1",
            duration=10000,
            no_travel=20,
            eligible=False,
        ),

        make_route(
            "route_2",
            duration=20000,
        ),
    ]

    result = RecommendationService.recommend_routes(
        routes
    )

    recommendation = result["recommendation"]

    assert recommendation[
        "fastest_route_id"
    ] == "route_1"

    assert recommendation[
        "recommended_route_id"
    ] == "route_2"

    assert recommendation[
        "comparison_with_fastest"
    ]["fastest_route_eligible"] is False


@pytest.mark.parametrize(
    "average",
    [
        None,
        -1,
        5,
        float("nan"),
        float("inf"),
    ],
)
def test_invalid_average_risk(average):

    result = RecommendationService.recommend_routes(
        [make_route(average=average)]
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


@pytest.mark.parametrize(
    "duration",
    [
        0,
        -100,
        None,
        float("nan"),
    ],
)
def test_invalid_duration(duration):

    result = RecommendationService.recommend_routes(
        [make_route(duration=duration)]
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


def test_missing_risk_summary():

    route = {
        "id": "route_1",
        "duration_seconds": 10000,
    }

    result = RecommendationService.recommend_routes(
        [route]
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


def test_zero_distance_excluded():

    result = RecommendationService.recommend_routes(
        [make_route(distance=0)]
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


def test_no_travel_flag_overrides_eligibility():

    route = make_route(eligible=True)

    route["risk_summary"][
        "has_no_travel_checkpoint"
    ] = True

    result = RecommendationService.recommend_routes(
        [route]
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


def test_unknown_miles_override_eligibility():

    route = make_route(
        unknown=10,
        eligible=True,
    )

    result = RecommendationService.recommend_routes(
        [route]
    )

    assert result["recommendation"][
        "recommended_route_id"
    ] is None


def test_input_routes_not_modified():

    routes = [
        make_route("route_1"),

        make_route("route_2"),
    ]

    original = deepcopy(routes)

    RecommendationService.recommend_routes(
        routes
    )

    assert routes == original


def test_explanation_names_all_weather_tied_routes():
    routes = [
        make_route(route_id="route_1", duration=1000),
        make_route(route_id="route_2", duration=1200),
        make_route(route_id="route_3", duration=1300),
        make_route(route_id="route_4", severe=1),
    ]

    result = RecommendationService.recommend_routes(routes)["recommendation"]

    assert result["deciding_criterion"] == "duration_seconds"
    assert all(route["id"] in result["explanation"] for route in routes[:3])
    assert routes[3]["id"] not in result["explanation"]
