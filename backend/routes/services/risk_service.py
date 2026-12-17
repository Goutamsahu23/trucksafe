
import math

from routes.constants import (
    RiskLevel,
    RISK_LABELS,

    WIND_MODERATE_THRESHOLD,
    WIND_HIGH_THRESHOLD,
    WIND_SEVERE_THRESHOLD,
    WIND_NO_TRAVEL_THRESHOLD,

    RAIN_MODERATE_THRESHOLD,
    RAIN_HIGH_THRESHOLD,
    RAIN_SEVERE_THRESHOLD,
    RAIN_NO_TRAVEL_THRESHOLD,

    SNOW_MODERATE_THRESHOLD,
    SNOW_HIGH_THRESHOLD,
    SNOW_SEVERE_THRESHOLD,
    SNOW_NO_TRAVEL_THRESHOLD,

    LOAD_NO_TRAVEL_THRESHOLD,
    LOAD_SEVERE_THRESHOLD,
)


class RiskService:

    @staticmethod
    def _valid_number(value) -> bool:

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        )

    @classmethod
    def _validate_number(
        cls,
        value,
        field_name: str,
    ):

        if not cls._valid_number(value):

            raise ValueError(
                f"{field_name} must be a finite "
                "non-negative number."
            )

    @classmethod
    def calculate_wind_risk(
        cls,
        wind_speed_mph: float,
    ) -> RiskLevel:

        cls._validate_number(
            wind_speed_mph,
            "Wind speed",
        )

        if wind_speed_mph >= WIND_NO_TRAVEL_THRESHOLD:

            return RiskLevel.NO_TRAVEL

        if wind_speed_mph >= WIND_SEVERE_THRESHOLD:

            return RiskLevel.SEVERE

        if wind_speed_mph >= WIND_HIGH_THRESHOLD:

            return RiskLevel.HIGH

        if wind_speed_mph >= WIND_MODERATE_THRESHOLD:

            return RiskLevel.MODERATE

        return RiskLevel.LOW

    @classmethod
    def calculate_rain_risk(
        cls,
        rainfall: float,
    ) -> RiskLevel:

        cls._validate_number(
            rainfall,
            "Rainfall",
        )

        if rainfall > RAIN_NO_TRAVEL_THRESHOLD:

            return RiskLevel.NO_TRAVEL

        if rainfall >= RAIN_SEVERE_THRESHOLD:

            return RiskLevel.SEVERE

        if rainfall >= RAIN_HIGH_THRESHOLD:

            return RiskLevel.HIGH

        if rainfall >= RAIN_MODERATE_THRESHOLD:

            return RiskLevel.MODERATE

        return RiskLevel.LOW

    @classmethod
    def calculate_snow_risk(
        cls,
        snowfall: float,
    ) -> RiskLevel:

        cls._validate_number(
            snowfall,
            "Snowfall",
        )

        if snowfall > SNOW_NO_TRAVEL_THRESHOLD:

            return RiskLevel.NO_TRAVEL

        if snowfall >= SNOW_SEVERE_THRESHOLD:

            return RiskLevel.SEVERE

        if snowfall >= SNOW_HIGH_THRESHOLD:

            return RiskLevel.HIGH

        if snowfall >= SNOW_MODERATE_THRESHOLD:

            return RiskLevel.MODERATE

        return RiskLevel.LOW

    @classmethod
    def calculate_load_risk(
        cls,
        wind_speed_mph: float,
        load_weight_lbs: float,
    ) -> RiskLevel:

        cls._validate_number(
            wind_speed_mph,
            "Wind speed",
        )

        cls._validate_number(
            load_weight_lbs,
            "Load weight",
        )

        if wind_speed_mph >= WIND_NO_TRAVEL_THRESHOLD:

            return RiskLevel.NO_TRAVEL

        if (
            wind_speed_mph >= WIND_SEVERE_THRESHOLD
            and load_weight_lbs > LOAD_NO_TRAVEL_THRESHOLD
        ):

            return RiskLevel.NO_TRAVEL

        if (
            WIND_HIGH_THRESHOLD
            <= wind_speed_mph
            < WIND_SEVERE_THRESHOLD

            and load_weight_lbs > LOAD_SEVERE_THRESHOLD
        ):

            return RiskLevel.SEVERE

        return RiskLevel.LOW

    @staticmethod
    def _serialize_risk(
        risk: RiskLevel,
    ) -> dict:

        return {
            "level": RISK_LABELS[risk],
            "score": int(risk),
        }

    @staticmethod
    def _unknown_risk(
        reason: str,
    ) -> dict:

        return {
            "available": False,

            "level": "unknown",

            "score": None,

            "factors": {
                "wind": None,
                "rain": None,
                "snow": None,
                "load": None,
            },

            "reasons": [reason],

            "warnings": [],

            "no_travel": False,
        }

    @classmethod
    def calculate_checkpoint_risk(
        cls,
        weather: dict,
        load_weight_lbs: float,
    ) -> dict:

        cls._validate_number(
            load_weight_lbs,
            "Load weight",
        )

        weather = weather or {}
        wind = weather.get("wind_speed_mph")
        rain = weather.get("rainfall_inches_per_hour")
        snow = weather.get("snowfall_inches_per_hour")
        gusts = weather.get("wind_gusts_mph")

        complete = weather.get("available") and all(
            cls._valid_number(value) for value in (wind, rain, snow)
        )
        if not complete:
            risk = cls._unknown_risk(
                weather.get("reason") or "Required weather values are missing or invalid."
            )
            known_hazards = []
            if cls._valid_number(wind) and cls.calculate_load_risk(
                wind, load_weight_lbs
            ) == RiskLevel.NO_TRAVEL:
                known_hazards.append(f"Wind of {wind:.2f} mph with this cargo triggers No Travel.")
            if cls._valid_number(rain) and cls.calculate_rain_risk(rain) == RiskLevel.NO_TRAVEL:
                known_hazards.append(f"Rainfall of {rain:.3f} in/hr triggers No Travel.")
            if cls._valid_number(snow) and cls.calculate_snow_risk(snow) == RiskLevel.NO_TRAVEL:
                known_hazards.append(f"Snowfall of {snow:.3f} in/hr triggers No Travel.")
            if known_hazards:
                risk.update(level="no_travel", score=int(RiskLevel.NO_TRAVEL), no_travel=True)
                risk["reasons"].extend(known_hazards)
            return risk

        wind_risk = cls.calculate_wind_risk(wind)

        rain_risk = cls.calculate_rain_risk(rain)

        snow_risk = cls.calculate_snow_risk(snow)

        load_risk = cls.calculate_load_risk(
            wind,
            load_weight_lbs,
        )

        final_risk = max(
            wind_risk,
            rain_risk,
            snow_risk,
            load_risk,
        )

        reasons = []

        warnings = []

        if wind_risk > RiskLevel.LOW:

            reasons.append(
                f"Wind speed of {wind:.2f} mph "
                f"produces {RISK_LABELS[wind_risk]} risk."
            )

        if rain_risk > RiskLevel.LOW:

            reasons.append(
                f"Rainfall of {rain:.3f} in/hr "
                f"produces {RISK_LABELS[rain_risk]} risk."
            )

        if snow_risk > RiskLevel.LOW:

            reasons.append(
                f"Snowfall of {snow:.3f} in/hr "
                f"produces {RISK_LABELS[snow_risk]} risk."
            )

        if load_risk > wind_risk:

            reasons.append(
                f"Load weight of {load_weight_lbs:,.0f} lbs "
                f"combined with wind of {wind:.2f} mph "
                f"increases risk to "
                f"{RISK_LABELS[load_risk]}."
            )

        if not reasons:

            reasons.append(
                "All evaluated weather factors "
                "are within the low-risk thresholds."
            )

        # Gusts are informational warnings.
        # Sustained wind determines formal wind risk.

        if cls._valid_number(gusts):

            gust_risk = cls.calculate_wind_risk(
                gusts
            )

            if gust_risk > wind_risk:

                warnings.append(
                    f"Wind gusts may reach {gusts:.2f} mph, "
                    f"corresponding to "
                    f"{RISK_LABELS[gust_risk]} wind risk."
                )

        # Weather codes are additional advisory signals.

        weather_code = weather.get("weather_code")

        if weather_code in (45, 48):

            warnings.append(
                "Fog may reduce road visibility."
            )

        if weather_code in (56, 57, 66, 67):

            warnings.append(
                "Freezing precipitation may cause "
                "hazardous road conditions."
            )

        if weather_code in (95, 96, 99):

            warnings.append(
                "Thunderstorm conditions are forecast."
            )

        return {
            "available": True,

            "level": RISK_LABELS[final_risk],

            "score": int(final_risk),

            "factors": {
                "wind": cls._serialize_risk(
                    wind_risk
                ),

                "rain": cls._serialize_risk(
                    rain_risk
                ),

                "snow": cls._serialize_risk(
                    snow_risk
                ),

                "load": cls._serialize_risk(
                    load_risk
                ),
            },

            "reasons": reasons,

            "warnings": warnings,

            "no_travel": (
                final_risk == RiskLevel.NO_TRAVEL
            ),
        }

    @staticmethod
    def calculate_segment_risk(
        start_checkpoint: dict,
        end_checkpoint: dict,
    ) -> dict:

        start_risk = start_checkpoint["risk"]

        end_risk = end_checkpoint["risk"]

        distance_miles = end_checkpoint[
            "segment_distance_miles"
        ]

        distance_meters = end_checkpoint[
            "segment_distance_meters"
        ]

        start_score = start_risk["score"]

        end_score = end_risk["score"]

        # A known no-travel condition takes priority,
        # even when the other checkpoint is unknown.

        if (
            start_score == RiskLevel.NO_TRAVEL
            or end_score == RiskLevel.NO_TRAVEL
        ):

            level = "no_travel"

            score = int(RiskLevel.NO_TRAVEL)

        elif (
            start_score is None
            or end_score is None
        ):

            level = "unknown"

            score = None

        else:

            score = max(
                start_score,
                end_score,
            )

            level = RISK_LABELS[
                RiskLevel(score)
            ]

        return {
            "id": (
                f"{start_checkpoint['id']}"
                f"__{end_checkpoint['id']}"
            ),

            "start_checkpoint_id": (
                start_checkpoint["id"]
            ),

            "end_checkpoint_id": (
                end_checkpoint["id"]
            ),

            "start_distance_miles": (
                start_checkpoint["distance_miles"]
            ),

            "end_distance_miles": (
                end_checkpoint["distance_miles"]
            ),

            "distance_miles": distance_miles,

            "distance_meters": distance_meters,

            "risk_level": level,

            "risk_score": score,

            "weather_complete": (
                start_risk["available"]
                and end_risk["available"]
            ),
        }

    @classmethod
    def summarize_route_risk(
        cls,
        checkpoints: list[dict],
        segments: list[dict],
    ) -> dict:

        risk_miles = {
            "low": 0.0,

            "moderate": 0.0,

            "high": 0.0,

            "severe": 0.0,

            "no_travel": 0.0,

            "unknown": 0.0,
        }

        total_distance = 0.0

        weighted_risk = 0.0

        known_distance = 0.0

        for segment in segments:

            distance = segment["distance_miles"]

            cls._validate_number(
                distance,
                "Segment distance",
            )

            level = segment["risk_level"]

            score = segment["risk_score"]

            risk_miles[level] += distance

            total_distance += distance

            if score is not None:

                weighted_risk += distance * score

                known_distance += distance

        checkpoint_scores = [
            checkpoint["risk"]["score"]

            for checkpoint in checkpoints

            if checkpoint["risk"]["score"] is not None
        ]

        unknown_checkpoint_count = sum(
            not checkpoint["risk"]["available"]

            for checkpoint in checkpoints
        )

        has_no_travel_checkpoint = any(
            checkpoint["risk"]["no_travel"]

            for checkpoint in checkpoints
        )

        has_no_travel_segment = any(
            segment["risk_level"] == "no_travel"

            for segment in segments
        )

        weather_complete = (
            len(checkpoints) >= 2
            and unknown_checkpoint_count == 0
            and all(
                segment["weather_complete"]

                for segment in segments
            )
        )

        average_risk = (
            weighted_risk / total_distance

            if (
                total_distance > 0
                and weather_complete
            )

            else None
        )

        known_average_risk = (
            weighted_risk / known_distance

            if known_distance > 0

            else None
        )

        maximum_risk = (
            max(checkpoint_scores)

            if checkpoint_scores

            else None
        )

        risk_percentages = {
            level: (
                distance / total_distance * 100

                if total_distance > 0

                else 0.0
            )

            for level, distance in risk_miles.items()
        }

        exclusion_reasons = []

        if (
            has_no_travel_checkpoint
            or has_no_travel_segment
        ):

            exclusion_reasons.append(
                "Route contains a no-travel condition."
            )

        if not weather_complete:

            exclusion_reasons.append(
                "Route has incomplete weather coverage."
            )

        if total_distance <= 0:

            exclusion_reasons.append(
                "Route has no valid travel distance."
            )

        return {
            "risk_miles": risk_miles,

            "risk_percentages": risk_percentages,

            "total_segment_miles": total_distance,

            "average_risk": average_risk,

            "known_average_risk": known_average_risk,

            "maximum_risk_score": maximum_risk,

            "maximum_risk_level": (
                RISK_LABELS[RiskLevel(maximum_risk)]

                if maximum_risk is not None

                else "unknown"
            ),

            "unknown_checkpoint_count": (
                unknown_checkpoint_count
            ),

            "has_no_travel_checkpoint": (
                has_no_travel_checkpoint
            ),

            "has_no_travel_segment": (
                has_no_travel_segment
            ),

            "weather_complete": weather_complete,

            "eligible_for_recommendation": (
                not exclusion_reasons
            ),

            "exclusion_reasons": exclusion_reasons,
        }

    @classmethod
    def evaluate_route(
        cls,
        route: dict,
        load_weight_lbs: float,
    ) -> dict:

        cls._validate_number(
            load_weight_lbs,
            "Load weight",
        )

        checkpoints = []

        for checkpoint in route["checkpoints"]:

            risk = cls.calculate_checkpoint_risk(
                weather=checkpoint.get("weather"),

                load_weight_lbs=load_weight_lbs,
            )

            checkpoints.append({
                **checkpoint,

                "risk": risk,
            })

        segments = [
            cls.calculate_segment_risk(
                start_checkpoint,
                end_checkpoint,
            )

            for start_checkpoint, end_checkpoint in zip(
                checkpoints,
                checkpoints[1:],
            )
        ]

        summary = cls.summarize_route_risk(
            checkpoints,
            segments,
        )

        return {
            **route,

            "checkpoints": checkpoints,

            "risk_segments": segments,

            "risk_summary": summary,
        }

    @classmethod
    def evaluate_routes(
        cls,
        routes: list[dict],
        load_weight_lbs: float,
    ) -> list[dict]:

        cls._validate_number(
            load_weight_lbs,
            "Load weight",
        )

        return [
            cls.evaluate_route(
                route,
                load_weight_lbs,
            )

            for route in routes
        ]
