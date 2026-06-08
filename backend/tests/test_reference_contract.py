from __future__ import annotations

import json
import unittest
from pathlib import Path

from app.core.constants import ALL_CRITERIA, GLOBAL_WEIGHTS, HORIZONS_DAYS

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_PATH = ROOT / "config" / "benchmark.reference.json"
SQL_PATH = ROOT / "database" / "init" / "001_schema.sql"
PLAN_PATH = ROOT / ".claakecode" / "plans" / "1780903753412-e2a0eb15-plan-recommand-pour-la-page-de-benchmark-m-t-o.md"


class ReferenceContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reference = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))

    def test_reference_configuration_matches_plan_and_backend_constants(self) -> None:
        reference = self.reference

        self.assertEqual(reference["timezone"], "Europe/Paris")
        self.assertEqual(tuple(reference["forecast_horizons_days"]), HORIZONS_DAYS)
        self.assertEqual(set(reference["api_horizon_order_days"]), set(HORIZONS_DAYS))
        self.assertEqual(
            reference["score_scale"],
            {"min": 0, "max": 100, "higher_is_better": True, "not_computable_value": None},
        )
        self.assertEqual(reference["global_score_weights"], GLOBAL_WEIGHTS)
        self.assertAlmostEqual(sum(reference["global_score_weights"].values()), 1.0)
        self.assertEqual(set(reference["criteria"]), set(ALL_CRITERIA))

    def test_reference_has_representative_french_city_panel_and_official_station_mapping(self) -> None:
        cities = self.reference["cities"]
        stations = self.reference["stations"]
        station_codes = {station["code"] for station in stations}

        self.assertEqual(len(cities), 12)
        self.assertEqual(len(stations), 12)
        self.assertEqual({city["country"] for city in cities}, {"France"})
        self.assertTrue(all(city["reference_station_code"] in station_codes for city in cities))
        self.assertTrue(all(station["network"] == "Météo-France" for station in stations))
        self.assertTrue(all(station["distance_to_city_km"] >= 0 for station in stations))
        self.assertTrue(all(station["reliability_level"] in {"high", "medium", "low"} for station in stations))

        tags = {tag for city in cities for tag in city["climate_tags"]}
        self.assertTrue({"grande_ville", "côte", "montagne", "nord", "sud", "ouest", "est", "île"}.issubset(tags))

    def test_reference_sources_match_sql_seed_and_are_legally_explicit(self) -> None:
        expected_source_ids = {"meteofrance", "lachainemeteo", "weathernews", "accuweather", "openmeteo"}
        sources = self.reference["weather_sources"]

        self.assertEqual({source["id"] for source in sources}, expected_source_ids)
        for source in sources:
            self.assertGreaterEqual(source["forecast_horizon_days"], 15)
            self.assertTrue(source["website_url"].startswith("https://"))
            self.assertTrue(source["notes"])
            self.assertIn("legal_review_required", source)
            if source["id"] != "openmeteo":
                self.assertTrue(source["legal_review_required"])

    def test_reference_transparency_and_missing_data_statuses(self) -> None:
        self.assertEqual(
            set(self.reference["data_statuses"]),
            {
                "available",
                "missing_forecast",
                "missing_observation",
                "not_measured",
                "not_supported",
                "partial",
                "invalid",
            },
        )

        requirements = "\n".join(self.reference["transparency_requirements"]).lower()
        for marker in ["station", "distance", "altitude", "coverage", "confidence", "limites"]:
            self.assertIn(marker, requirements)

    def test_database_schema_contains_historical_storage_and_canonical_weather_columns(self) -> None:
        sql = SQL_PATH.read_text(encoding="utf-8")

        for table_name in [
            "weather_sources",
            "weather_stations",
            "cities",
            "forecast_runs",
            "daily_observations",
            "forecast_comparisons",
            "score_aggregates",
            "collection_logs",
        ]:
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table_name}", sql)

        for canonical_column in [
            "precipitation_expected",
            "precipitation_mm",
            "precipitation_probability_pct",
            "humidity_pct",
            "cloud_cover_pct",
            "availability_status",
            "coverage_rate",
            "confidence",
            "collected_on",
            "criterion_scores",
        ]:
            self.assertIn(canonical_column, sql)

        self.assertIn("horizon_days INTEGER NOT NULL CHECK (horizon_days IN (1,3,5,7,10,15))", sql)
        self.assertIn("CONSTRAINT uq_forecast_daily_run UNIQUE", sql)
        self.assertIn("CONSTRAINT uq_daily_observation UNIQUE", sql)

    def test_plan_and_docs_keep_core_methodology_visible(self) -> None:
        plan = PLAN_PATH.read_text(encoding="utf-8")
        scoring = (ROOT / "docs" / "scoring.md").read_text(encoding="utf-8")
        api_contract = (ROOT / "docs" / "api-contract.md").read_text(encoding="utf-8")
        operations = (ROOT / "docs" / "operations.md").read_text(encoding="utf-8")

        self.assertIn("station météo officielle la plus proche", plan)
        self.assertIn("J-15, J-10, J-7, J-5, J-3 et J-1", plan)
        self.assertIn("global_score = weighted_avg", scoring)
        self.assertIn("coverageRate", api_contract)
        self.assertIn("/api/benchmark/summary", api_contract)
        self.assertIn("python -m app.jobs.daily_pipeline", operations)


if __name__ == "__main__":
    unittest.main()
