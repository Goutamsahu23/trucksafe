
import pytest

from routes.constants import RiskLevel

from routes.services.risk_service import RiskService

from routes.serializers import RouteRiskRequestSerializer


@pytest.mark.parametrize(
    "wind,expected",
    [
        (0, RiskLevel.LOW),
        (24.99, RiskLevel.LOW),

        (25, RiskLevel.MODERATE),
        (34.99, RiskLevel.MODERATE),

        (35, RiskLevel.HIGH),
        (44.99, RiskLevel.HIGH),

        (45, RiskLevel.SEVERE),
        (54.99, RiskLevel.SEVERE),

        (55, RiskLevel.NO_TRAVEL),
        (80, RiskLevel.NO_TRAVEL),
    ],
)
def test_wind_risk(wind, expected):

    assert RiskService.calculate_wind_risk(
        wind
    ) == expected


@pytest.mark.parametrize(
    "rain,expected",
    [
        (0, RiskLevel.LOW),
        (0.099, RiskLevel.LOW),

        (0.10, RiskLevel.MODERATE),
        (0.249, RiskLevel.MODERATE),

        (0.25, RiskLevel.HIGH),
        (0.499, RiskLevel.HIGH),

        (0.50, RiskLevel.SEVERE),
        (1.00, RiskLevel.SEVERE),

        (1.001, RiskLevel.NO_TRAVEL),
        (2.0, RiskLevel.NO_TRAVEL),
    ],
)
def test_rain_risk(rain, expected):

    assert RiskService.calculate_rain_risk(
        rain
    ) == expected


@pytest.mark.parametrize(
    "snow,expected",
    [
        (0, RiskLevel.LOW),
        (0.499, RiskLevel.LOW),

        (0.5, RiskLevel.MODERATE),
        (0.999, RiskLevel.MODERATE),

        (1.0, RiskLevel.HIGH),
        (1.999, RiskLevel.HIGH),

        (2.0, RiskLevel.SEVERE),
        (3.0, RiskLevel.SEVERE),

        (3.001, RiskLevel.NO_TRAVEL),
        (5.0, RiskLevel.NO_TRAVEL),
    ],
)
def test_snow_risk(snow, expected):

    assert RiskService.calculate_snow_risk(
        snow
    ) == expected


@pytest.mark.parametrize(
    "wind,load,expected",
    [
        (20, 50000, RiskLevel.LOW),

        (34.99, 50000, RiskLevel.LOW),

        (35, 40000, RiskLevel.LOW),

        (35, 40001, RiskLevel.SEVERE),

        (44.99, 45000, RiskLevel.SEVERE),

        (45, 30000, RiskLevel.LOW),

        (45, 30001, RiskLevel.NO_TRAVEL),

        (54.99, 35000, RiskLevel.NO_TRAVEL),

        (55, 0, RiskLevel.NO_TRAVEL),

        (55, 50000, RiskLevel.NO_TRAVEL),
    ],
)
def test_load_risk(wind, load, expected):

    assert RiskService.calculate_load_risk(
        wind,
        load,
    ) == expected


@pytest.mark.parametrize(
    "value",
    [
        -1,
        float("nan"),
        float("inf"),
        float("-inf"),
        None,
        "35",
        True,
    ],
)
def test_invalid_wind_values(value):

    with pytest.raises(ValueError):

        RiskService.calculate_wind_risk(
            value
        )


def make_weather(
    wind=10,
    rain=0,
    snow=0,
    gusts=15,
    available=True,
):

    return {
        "available": available,

        "wind_speed_mph": wind,

        "wind_gusts_mph": gusts,

        "rainfall_inches_per_hour": rain,

        "snowfall_inches_per_hour": snow,

        "weather_code": 0,
    }


def make_checkpoint(
    index,
    distance,
    segment_distance,
    weather,
):

    return {
        "id": f"cp_{index}",

        "index": index,

        "distance_miles": distance,

        "segment_distance_miles": (
            segment_distance
        ),

        "segment_distance_meters": (
            segment_distance * 1609.344
        ),

        "weather": weather,
    }


def test_all_low_risk():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(),
        20000,
    )

    assert result["level"] == "low"

    assert result["score"] == 0


def test_maximum_weather_risk():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(
            wind=35,
            rain=0.75,
            snow=0,
        ),
        20000,
    )

    assert result["level"] == "severe"

    assert result["score"] == 3


def test_load_increases_risk():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(wind=38),
        45000,
    )

    assert result["level"] == "severe"

    assert result["factors"]["wind"]["score"] == 2

    assert result["factors"]["load"]["score"] == 3


def test_load_triggers_no_travel():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(wind=48),
        35000,
    )

    assert result["level"] == "no_travel"

    assert result["no_travel"] is True


def test_rain_triggers_no_travel():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(rain=1.5),
        0,
    )

    assert result["no_travel"] is True


def test_snow_triggers_no_travel():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(snow=4),
        0,
    )

    assert result["no_travel"] is True


def test_missing_weather():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(available=False),
        20000,
    )

    assert result["level"] == "unknown"

    assert result["score"] is None


def test_invalid_weather_value():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(wind=None),
        20000,
    )

    assert result["available"] is False


def test_gust_warning():

    result = RiskService.calculate_checkpoint_risk(
        make_weather(
            wind=20,
            gusts=48,
        ),
        20000,
    )

    assert result["level"] == "low"

    assert len(result["warnings"]) == 1


def test_negative_load():

    with pytest.raises(ValueError):

        RiskService.calculate_checkpoint_risk(
            make_weather(),
            -100,
        )


def test_route_segment_risk():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(wind=10),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(wind=30),
            ),

            make_checkpoint(
                2, 50, 25,
                make_weather(wind=40),
            ),

            make_checkpoint(
                3, 75, 25,
                make_weather(wind=48),
            ),

            make_checkpoint(
                4, 100, 25,
                make_weather(wind=10),
            ),
        ],
    }

    result = RiskService.evaluate_route(
        route,
        20000,
    )

    segments = result["risk_segments"]

    assert len(segments) == 4

    assert [
        segment["risk_score"]
        for segment in segments
    ] == [1, 2, 3, 3]

    summary = result["risk_summary"]

    assert summary["risk_miles"]["moderate"] == 25

    assert summary["risk_miles"]["high"] == 25

    assert summary["risk_miles"]["severe"] == 50

    assert summary["average_risk"] == (
        pytest.approx(2.25)
    )


def test_distance_weighted_average():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(wind=10),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(wind=10),
            ),

            make_checkpoint(
                2, 30, 5,
                make_weather(wind=48),
            ),
        ],
    }

    result = RiskService.evaluate_route(
        route,
        20000,
    )

    summary = result["risk_summary"]

    assert summary["average_risk"] == (
        pytest.approx(0.5)
    )

    assert summary["risk_miles"]["low"] == 25

    assert summary["risk_miles"]["severe"] == 5


def test_no_travel_route_exclusion():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(wind=60),
            ),
        ],
    }

    result = RiskService.evaluate_route(
        route,
        20000,
    )

    summary = result["risk_summary"]

    assert summary["eligible_for_recommendation"] is False

    assert summary["has_no_travel_checkpoint"] is True

    assert summary["risk_miles"]["no_travel"] == 25


def test_unknown_weather_route_exclusion():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(available=False),
            ),
        ],
    }

    result = RiskService.evaluate_route(
        route,
        20000,
    )

    summary = result["risk_summary"]

    assert summary["eligible_for_recommendation"] is False

    assert summary["average_risk"] is None

    assert summary["risk_miles"]["unknown"] == 25


def test_no_travel_takes_priority_over_unknown():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(wind=60),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(available=False),
            ),
        ],
    }

    result = RiskService.evaluate_route(
        route,
        20000,
    )

    summary = result["risk_summary"]

    assert summary["risk_miles"]["no_travel"] == 25

    assert summary["weather_complete"] is False

    assert summary["eligible_for_recommendation"] is False


def test_empty_route_exclusion():

    result = RiskService.evaluate_route(
        {
            "id": "route_1",
            "checkpoints": [],
        },
        20000,
    )

    summary = result["risk_summary"]

    assert summary["average_risk"] is None

    assert summary["eligible_for_recommendation"] is False


def test_risk_percentages():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(),
            ),

            make_checkpoint(
                2, 100, 75,
                make_weather(wind=35),
            ),
        ],
    }

    result = RiskService.evaluate_route(
        route,
        20000,
    )

    percentages = result[
        "risk_summary"
    ]["risk_percentages"]

    assert percentages["low"] == 25

    assert percentages["high"] == 75

    assert sum(
        percentages.values()
    ) == pytest.approx(100)


def test_evaluate_multiple_routes():

    route = {
        "id": "route_1",

        "checkpoints": [
            make_checkpoint(
                0, 0, 0,
                make_weather(),
            ),

            make_checkpoint(
                1, 25, 25,
                make_weather(),
            ),
        ],
    }

    results = RiskService.evaluate_routes(
        [route, {**route, "id": "route_2"}],
        20000,
    )

    assert len(results) == 2

    assert all(
        result["risk_summary"][
            "eligible_for_recommendation"
        ]

        for result in results
    )


@pytest.mark.parametrize(
    "value",
    [-1, float("nan"), float("inf")],
)
def test_invalid_load_serializer(value):

    serializer = RouteRiskRequestSerializer()

    field = serializer.fields["load_weight_lbs"]

    from rest_framework.exceptions import ValidationError

    with pytest.raises(ValidationError):

        validated = field.run_validation(value)

        serializer.validate_load_weight_lbs(
            validated
        )
