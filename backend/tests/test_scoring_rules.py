from __future__ import annotations

import unittest

from app.services.normalization import angular_delta_deg, normalize_condition, rain_band, safe_round
from app.services.scoring import (
    clamp_score,
    compare_forecast_to_observation,
    conditions_score,
    confidence_label,
    confidence_numeric,
    numeric_optional_score,
    rain_score,
    temperature_score,
    weighted_average,
    wind_score,
)


class ScoringRulesTest(unittest.TestCase):
    def test_normalization_maps_source_labels_to_common_taxonomy(self) -> None:
        self.assertEqual(normalize_condition("Ensoleillé"), "sunny")
        self.assertEqual(normalize_condition("partly-cloudy"), "partly_cloudy")
        self.assertEqual(normalize_condition("heavy_rain"), "rain")
        self.assertEqual(normalize_condition("orage"), "storm")
        self.assertEqual(normalize_condition(None), "unknown")

    def test_rain_bands_and_wind_direction_are_local_weather_safe(self) -> None:
        self.assertEqual(rain_band(0), "dry")
        self.assertEqual(rain_band(0.2), "light")
        self.assertEqual(rain_band(2), "moderate")
        self.assertEqual(rain_band(10), "heavy")
        self.assertEqual(angular_delta_deg(350, 10), 20)
        self.assertEqual(angular_delta_deg(90, 270), 180)

    def test_weighted_average_renormalizes_missing_values(self) -> None:
        self.assertEqual(weighted_average({"temperature": 80, "rain": None}, {"temperature": 0.35, "rain": 0.35}), 80)
        self.assertIsNone(weighted_average({"temperature": None}, {"temperature": 1.0}))

    def test_temperature_score_uses_documented_absolute_error_penalty(self) -> None:
        forecast = {"temp_min_c": 10, "temp_max_c": 20, "temp_mean_c": 15, "feels_like_c": None}
        observation = {"temp_min_c": 12, "temp_max_c": 18, "temp_mean_c": 16, "feels_like_c": None}

        result = temperature_score(forecast, observation)

        self.assertAlmostEqual(result.score or 0, 77.78, places=2)
        self.assertIn("feels_like_c", result.missing_fields)
        self.assertEqual(result.details["components"]["temp_min_c"], 75)
        self.assertEqual(result.details["components"]["temp_max_c"], 75)
        self.assertEqual(result.details["components"]["temp_mean_c"], 87.5)

    def test_rain_score_separates_event_amount_and_probability(self) -> None:
        forecast = {"precipitation_expected": True, "precipitation_mm": 4.0, "precipitation_probability_pct": 80}
        observation = {"precipitation_mm": 5.0}

        result = rain_score(forecast, observation)

        self.assertAlmostEqual(result.score or 0, 91.0)
        self.assertEqual(result.details["eventCorrect"], True)
        self.assertEqual(result.details["observedBand"], "moderate")
        self.assertEqual(result.details["forecastBand"], "moderate")

    def test_wind_score_handles_direction_wraparound(self) -> None:
        forecast = {"wind_speed_kmh": 20, "wind_gust_kmh": 40, "wind_direction_deg": 350}
        observation = {"wind_speed_kmh": 24, "wind_gust_kmh": 45, "wind_direction_deg": 10}

        result = wind_score(forecast, observation)

        self.assertAlmostEqual(result.score or 0, 83.08, places=2)
        self.assertEqual(result.details["errors"]["wind_direction_deg"], 20)

    def test_compare_forecast_to_observation_preserves_missing_data_as_coverage_not_error(self) -> None:
        forecast = {
            "availability_status": "available",
            "temp_min_c": 10,
            "temp_max_c": 20,
            "precipitation_expected": True,
            "precipitation_mm": 4.0,
            "wind_speed_kmh": None,
            "condition_code": "rain",
            "missing_fields": ["wind_speed_kmh"],
        }
        observation = {
            "availability_status": "available",
            "temp_min_c": 10,
            "temp_max_c": 20,
            "precipitation_mm": 4.5,
            "wind_speed_kmh": 25,
            "condition_code": "pluie",
            "missing_fields": [],
        }

        result = compare_forecast_to_observation(forecast, observation)

        self.assertEqual(result.availability_status, "partial")
        self.assertEqual(result.coverage_rate, 0.75)
        self.assertIn("wind_speed_kmh", result.missing_fields)
        self.assertIsNotNone(result.global_score)
        self.assertIsNone(result.criterion_scores["wind"])

    def test_confidence_thresholds_match_methodology(self) -> None:
        self.assertEqual(confidence_label(30, 0.85), "high")
        self.assertEqual(confidence_label(10, 0.60), "medium")
        self.assertEqual(confidence_label(9, 0.99), "low")

    def test_numeric_confidence_is_monotonic_and_bounded(self) -> None:
        # Risk #3 decision: the string label is the source of truth; the numeric
        # value is presentational but must stay monotonic (high > medium > low)
        # and bounded in (0, 1].
        high = confidence_numeric("high", 0.9, 40)
        medium = confidence_numeric("medium", 0.9, 40)
        low = confidence_numeric("low", 0.9, 40)
        self.assertGreater(high, medium)
        self.assertGreater(medium, low)
        for value in (high, medium, low):
            self.assertGreater(value, 0.0)
            self.assertLessEqual(value, 0.99)
        # Unknown labels degrade to the low band.
        self.assertEqual(confidence_numeric("unknown", 0.0, 0), confidence_numeric("low", 0.0, 0))


class ScoringFormulaCoverageTest(unittest.TestCase):
    """P1 5.1 — explicit coverage of documented scoring formulas and edge cases."""

    # U1 -----------------------------------------------------------------
    def test_temperature_absolute_error_penalty_curve(self) -> None:
        for error, expected in [(0, 100.0), (2, 75.0), (4, 50.0), (8, 0.0), (10, 0.0)]:
            result = temperature_score({"temp_min_c": 10 + error}, {"temp_min_c": 10})
            self.assertEqual(result.score, expected)

    # U3 -----------------------------------------------------------------
    def test_rain_event_three_branches(self) -> None:
        correct = rain_score({"precipitation_expected": True, "precipitation_mm": 5.0}, {"precipitation_mm": 5.0})
        wrong_real_rain = rain_score({"precipitation_expected": False, "precipitation_mm": 0.0}, {"precipitation_mm": 5.0})
        wrong_drizzle = rain_score({"precipitation_expected": True, "precipitation_mm": 1.0}, {"precipitation_mm": 0.0})
        self.assertEqual(correct.details["components"]["event"], 100.0)
        self.assertEqual(wrong_real_rain.details["components"]["event"], 0.0)
        self.assertEqual(wrong_drizzle.details["components"]["event"], 60.0)

    # U4 -----------------------------------------------------------------
    def test_rain_renormalizes_when_probability_absent(self) -> None:
        result = rain_score({"precipitation_expected": True, "precipitation_mm": 2.0}, {"precipitation_mm": 2.0})
        self.assertEqual(result.score, 100.0)
        self.assertIn("precipitation_probability_pct", result.missing_fields)
        self.assertIsNone(result.details["components"]["probability"])

    # U6 -----------------------------------------------------------------
    def test_wind_renormalizes_when_direction_absent(self) -> None:
        result = wind_score({"wind_speed_kmh": 20, "wind_gust_kmh": 40}, {"wind_speed_kmh": 20, "wind_gust_kmh": 40})
        self.assertEqual(result.score, 100.0)
        self.assertIn("wind_direction_deg", result.missing_fields)

    # U7 -----------------------------------------------------------------
    def test_conditions_matrix_including_overcast(self) -> None:
        cases = [
            (("sunny", "sunny"), 100.0),
            (("partly_cloudy", "cloudy"), 65.0),
            (("cloudy", "overcast"), 65.0),
            (("overcast", "fog"), 65.0),
            (("rain", "storm"), 65.0),
            (("cloudy", "rain"), 35.0),
            (("overcast", "rain"), 35.0),
            (("snow", "rain"), 35.0),
            (("sunny", "rain"), 0.0),
        ]
        for (forecast, observed), expected in cases:
            result = conditions_score({"condition_code": forecast}, {"condition_code": observed})
            self.assertEqual(result.score, expected, msg=f"{forecast} vs {observed}")

    # U8 -----------------------------------------------------------------
    def test_conditions_normalizes_french_labels_before_scoring(self) -> None:
        result = conditions_score({"condition_code": "couvert"}, {"condition_code": "pluie"})
        self.assertEqual(result.details["forecast"], "overcast")
        self.assertEqual(result.details["observed"], "rain")
        self.assertEqual(result.score, 35.0)

    def test_conditions_unknown_is_missing_not_zero(self) -> None:
        result = conditions_score({"condition_code": None}, {"condition_code": "rain"})
        self.assertIsNone(result.score)
        self.assertIn("condition_code_forecast", result.missing_fields)

    # U9 -----------------------------------------------------------------
    def test_missing_statuses_short_circuit_without_penalty(self) -> None:
        missing_forecast = compare_forecast_to_observation(
            {"availability_status": "missing_forecast"}, {"availability_status": "available"}
        )
        self.assertEqual(missing_forecast.availability_status, "missing_forecast")
        self.assertIsNone(missing_forecast.global_score)
        self.assertEqual(missing_forecast.coverage_rate, 0.0)

        not_measured = compare_forecast_to_observation(
            {"availability_status": "available"}, {"availability_status": "not_measured"}
        )
        self.assertEqual(not_measured.availability_status, "missing_observation")
        self.assertIsNone(not_measured.global_score)

    # U12 ----------------------------------------------------------------
    def test_clamp_and_safe_round_guard_against_out_of_range_values(self) -> None:
        self.assertEqual(clamp_score(150), 100.0)
        self.assertEqual(clamp_score(-5), 0.0)
        self.assertEqual(clamp_score(42.123), 42.12)
        self.assertIsNone(safe_round(float("nan")))
        self.assertIsNone(safe_round(float("inf")))

    # U13 ----------------------------------------------------------------
    def test_numeric_optional_score_present_and_missing(self) -> None:
        present = numeric_optional_score({"humidity_pct": 70}, {"humidity_pct": 60}, "humidity_pct", 2.0)
        self.assertEqual(present.score, 80.0)
        missing = numeric_optional_score({"humidity_pct": None}, {"humidity_pct": 60}, "humidity_pct", 2.0, label="humidity")
        self.assertIsNone(missing.score)
        self.assertIn("humidity", missing.missing_fields)


if __name__ == "__main__":
    unittest.main()
