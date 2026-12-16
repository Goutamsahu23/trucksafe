
import math

from routes.constants import (
    RECOMMENDATION_CRITERIA,
    RECOMMENDATION_CRITERIA_LABELS,
    RECOMMENDATION_STATUS_AVAILABLE,
    RECOMMENDATION_STATUS_UNAVAILABLE,
    RECOMMENDATION_STATUS_NO_ROUTES,
)


class RecommendationService:

    @staticmethod
    def _valid_number(value) -> bool:

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        )

    @classmethod
    def _get_ranking_metrics(
        cls,
        route: dict,
    ) -> dict:

        summary = route.get("risk_summary") or {}

        risk_miles = summary.get("risk_miles") or {}

        return {
            "severe_miles": risk_miles.get("severe"),

            "high_miles": risk_miles.get("high"),

            "average_risk": summary.get("average_risk"),

            "duration_seconds": route.get(
                "duration_seconds"
            ),
        }

    @classmethod
    def _get_exclusion_reasons(
        cls,
        route: dict,
    ) -> list[str]:

        summary = route.get("risk_summary")

        if not isinstance(summary, dict):

            return [
                "Route risk summary is unavailable."
            ]

        reasons = list(
            summary.get("exclusion_reasons") or []
        )

        if not summary.get("weather_complete"):

            reasons.append(
                "Route has incomplete weather coverage."
            )

        if (
            summary.get("has_no_travel_checkpoint")
            or summary.get("has_no_travel_segment")
        ):

            reasons.append(
                "Route contains a no-travel condition."
            )

        risk_miles = summary.get("risk_miles") or {}

        no_travel_miles = risk_miles.get(
            "no_travel"
        )

        unknown_miles = risk_miles.get(
            "unknown"
        )

        if not cls._valid_number(no_travel_miles):

            reasons.append(
                "No-travel distance is unavailable."
            )

        elif no_travel_miles > 0:

            reasons.append(
                "Route contains no-travel miles."
            )

        if not cls._valid_number(unknown_miles):

            reasons.append(
                "Unknown-risk distance is unavailable."
            )

        elif unknown_miles > 0:

            reasons.append(
                "Route contains unknown-risk miles."
            )

        total_distance = summary.get(
            "total_segment_miles"
        )

        if (
            not cls._valid_number(total_distance)
            or total_distance <= 0
        ):

            reasons.append(
                "Route has no valid travel distance."
            )

        metrics = cls._get_ranking_metrics(route)

        if not all(
            cls._valid_number(value)
            for value in metrics.values()
        ):

            reasons.append(
                "Route ranking metrics are invalid."
            )

        else:

            if metrics["average_risk"] > 4:

                reasons.append(
                    "Average risk score exceeds 4."
                )

            if metrics["duration_seconds"] <= 0:

                reasons.append(
                    "Route travel duration is invalid."
                )

        if not summary.get(
            "eligible_for_recommendation"
        ) and not reasons:

            reasons.append(
                "Route failed risk eligibility checks."
            )

        # Remove duplicate reasons while preserving order.

        return list(dict.fromkeys(reasons))

    @classmethod
    def _ranking_key(
        cls,
        route: dict,
    ) -> tuple:

        metrics = cls._get_ranking_metrics(route)

        return (
            metrics["severe_miles"],

            metrics["high_miles"],

            metrics["average_risk"],

            metrics["duration_seconds"],

            # Deterministic tie-breaker only when
            # all four original criteria are equal.
            route["id"],
        )

    @classmethod
    def _find_fastest_route(
        cls,
        routes: list[dict],
    ) -> dict | None:

        valid_routes = [
            route

            for route in routes

            if (
                cls._valid_number(
                    route.get("duration_seconds")
                )

                and route["duration_seconds"] > 0
            )
        ]

        if not valid_routes:

            return None

        return min(
            valid_routes,

            key=lambda route: (
                route["duration_seconds"],
                route["id"],
            ),
        )

    @classmethod
    def _get_deciding_criterion(
        cls,
        winner: dict,
        runner_up: dict | None,
    ) -> str:

        if runner_up is None:

            return "only_eligible_route"

        winner_metrics = cls._get_ranking_metrics(
            winner
        )

        runner_metrics = cls._get_ranking_metrics(
            runner_up
        )

        for criterion in RECOMMENDATION_CRITERIA:

            if (
                winner_metrics[criterion]
                != runner_metrics[criterion]
            ):

                return criterion

        return "equal_metrics"

    @classmethod
    def _build_explanation(
        cls,
        winner: dict,
        runner_up: dict | None,
        criterion: str,
    ) -> str:

        winner_name = winner.get(
            "name",
            winner["id"],
        )

        if criterion == "only_eligible_route":

            return (
                f"{winner_name} is the only route "
                "that meets the recommendation "
                "eligibility requirements."
            )

        runner_name = runner_up.get(
            "name",
            runner_up["id"],
        )

        if criterion == "equal_metrics":

            return (
                f"{winner_name} and {runner_name} "
                "have identical ranking metrics. "
                "A deterministic route ID tie-breaker "
                "was used."
            )

        winner_metrics = cls._get_ranking_metrics(
            winner
        )

        runner_metrics = cls._get_ranking_metrics(
            runner_up
        )

        winner_value = winner_metrics[criterion]

        runner_value = runner_metrics[criterion]

        if criterion == "severe_miles":

            return (
                f"{winner_name} is preferred because "
                f"it has {winner_value:.2f} severe-risk "
                f"miles compared with "
                f"{runner_value:.2f} miles on "
                f"{runner_name}."
            )

        if criterion == "high_miles":

            return (
                f"{winner_name} and {runner_name} "
                "have equal severe-risk miles, but "
                f"{winner_name} has fewer high-risk "
                f"miles ({winner_value:.2f} versus "
                f"{runner_value:.2f})."
            )

        if criterion == "average_risk":

            return (
                f"{winner_name} and {runner_name} "
                "have equal severe and high-risk miles, "
                f"but {winner_name} has a lower "
                f"average risk score "
                f"({winner_value:.3f} versus "
                f"{runner_value:.3f})."
            )

        return (
            f"{winner_name} and {runner_name} "
            "have equal weather risk ranking metrics, "
            f"but {winner_name} has a shorter "
            "estimated travel time."
        )

    @classmethod
    def _compare_with_fastest(
        cls,
        recommended: dict,
        fastest: dict,
    ) -> dict:

        recommended_metrics = (
            cls._get_ranking_metrics(recommended)
        )

        fastest_metrics = (
            cls._get_ranking_metrics(fastest)
        )

        def difference(field):

            first = fastest_metrics[field]

            second = recommended_metrics[field]

            if not (
                cls._valid_number(first)
                and cls._valid_number(second)
            ):

                return None

            return first - second

        recommended_distance = recommended.get(
            "distance_miles"
        )

        fastest_distance = fastest.get(
            "distance_miles"
        )

        additional_distance = None

        if (
            cls._valid_number(recommended_distance)
            and cls._valid_number(fastest_distance)
        ):

            additional_distance = (
                recommended_distance
                - fastest_distance
            )

        additional_duration = (
            recommended["duration_seconds"]
            - fastest["duration_seconds"]
        )

        return {
            "fastest_route_id": fastest["id"],

            "same_as_fastest": (
                recommended["id"] == fastest["id"]
            ),

            "fastest_route_eligible": (
                not cls._get_exclusion_reasons(fastest)
            ),

            "additional_duration_seconds": (
                additional_duration
            ),

            "additional_duration_minutes": (
                additional_duration / 60
            ),

            "additional_distance_miles": (
                additional_distance
            ),

            "severe_miles_saved": difference(
                "severe_miles"
            ),

            "high_miles_saved": difference(
                "high_miles"
            ),

            "average_risk_reduction": difference(
                "average_risk"
            ),
        }

    @classmethod
    def recommend_routes(
        cls,
        routes: list[dict],
    ) -> dict:

        fastest = cls._find_fastest_route(routes)

        eligible_routes = []

        exclusions = {}

        for route in routes:

            reasons = cls._get_exclusion_reasons(
                route
            )

            exclusions[route["id"]] = reasons

            if not reasons:

                eligible_routes.append(route)

        ranked_routes = sorted(
            eligible_routes,

            key=cls._ranking_key,
        )

        winner = (
            ranked_routes[0]
            if ranked_routes
            else None
        )

        runner_up = (
            ranked_routes[1]
            if len(ranked_routes) > 1
            else None
        )

        ranks = {
            route["id"]: index

            for index, route in enumerate(
                ranked_routes,
                start=1,
            )
        }

        enriched_routes = []

        for route in routes:

            route_id = route["id"]

            eligible = route_id in ranks

            enriched_routes.append({
                **route,

                "recommendation": {
                    "eligible": eligible,

                    "rank": ranks.get(route_id),

                    "is_recommended": (
                        winner is not None
                        and route_id == winner["id"]
                    ),

                    "is_fastest": (
                        fastest is not None
                        and route_id == fastest["id"]
                    ),

                    "exclusion_reasons": (
                        exclusions[route_id]
                    ),

                    "ranking_metrics": (
                        cls._get_ranking_metrics(route)
                    ),
                },
            })

        criteria = [
            {
                "priority": index,

                "key": criterion,

                "label": (
                    RECOMMENDATION_CRITERIA_LABELS[
                        criterion
                    ]
                ),
            }

            for index, criterion in enumerate(
                RECOMMENDATION_CRITERIA,
                start=1,
            )
        ]

        recommendation = {
            "status": (
                RECOMMENDATION_STATUS_NO_ROUTES

                if not routes

                else RECOMMENDATION_STATUS_UNAVAILABLE
            ),

            "recommended_route_id": None,

            "fastest_route_id": (
                fastest["id"]
                if fastest
                else None
            ),

            "eligible_route_count": len(
                eligible_routes
            ),

            "excluded_route_count": (
                len(routes) - len(eligible_routes)
            ),

            "ranked_route_ids": [
                route["id"]
                for route in ranked_routes
            ],

            "criteria": criteria,

            "deciding_criterion": None,

            "explanation": (
                "No truck routes are available."

                if not routes

                else (
                    "No route meets the minimum "
                    "recommendation eligibility "
                    "requirements. Consider changing "
                    "the departure time or checking "
                    "updated weather and road conditions."
                )
            ),

            "comparison_with_fastest": None,
        }

        if winner is not None:

            criterion = cls._get_deciding_criterion(
                winner,
                runner_up,
            )

            recommendation.update({
                "status": (
                    RECOMMENDATION_STATUS_AVAILABLE
                ),

                "recommended_route_id": winner["id"],

                "deciding_criterion": criterion,

                "explanation": cls._build_explanation(
                    winner,
                    runner_up,
                    criterion,
                ),

                "comparison_with_fastest": (
                    cls._compare_with_fastest(
                        winner,
                        fastest,
                    )

                    if fastest

                    else None
                ),
            })

        return {
            "routes": enriched_routes,

            "recommendation": recommendation,
        }
