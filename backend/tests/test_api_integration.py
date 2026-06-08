"""API integration tests (P0) using FastAPI TestClient + in-memory SQLite.

A deterministic demo history is seeded once for the class so every documented
endpoint is exercised against real query/filter logic, not static text.
"""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

import tests.support as support
from app.core.constants import HORIZONS_DAYS
from app.services.benchmark_service import seed_demo_history
from app.services.scoring import confidence_label, confidence_numeric


class SeededApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine, cls.Session = support.build_env()
        with cls.Session() as db:
            seed_demo_history(db, days=support.SEED_DAYS, end_date=support.SEED_END, force=True)
        cls.client = TestClient(support.app)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.close()
        support.reset_env()

    # A1 ---------------------------------------------------------------
    def test_health_reports_database_ok(self) -> None:
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["database"], "ok")
        self.assertEqual(body["service"], "weather-benchmark-api")

    # A2 ---------------------------------------------------------------
    def test_cities_list_detail_and_not_found(self) -> None:
        listing = self.client.get("/api/cities")
        self.assertEqual(listing.status_code, 200)
        cities = listing.json()
        self.assertEqual(len(cities), 12)
        self.assertIn("referenceStation", cities[0])
        self.assertIn("code", cities[0]["referenceStation"])

        detail = self.client.get("/api/cities/paris")
        self.assertEqual(detail.status_code, 200)
        paris = detail.json()
        self.assertEqual(paris["slug"], "paris")
        self.assertEqual(paris["referenceStation"]["code"], "07156")

        self.assertEqual(self.client.get("/api/cities/unknown-city").status_code, 404)

    # A3 ---------------------------------------------------------------
    def test_reference_endpoints_use_documented_camel_case(self) -> None:
        sources = self.client.get("/api/sources").json()
        self.assertEqual(len(sources), 5)
        for source in sources:
            self.assertIn("supportsHorizons", source)
            self.assertIn("supportedMetrics", source)

        stations = self.client.get("/api/stations").json()
        self.assertEqual(len(stations), 12)
        self.assertIn("availableMetrics", stations[0])

        methodology = self.client.get("/api/methodology").json()
        self.assertEqual(sorted(methodology["horizons"]), sorted(HORIZONS_DAYS))
        self.assertEqual(len(methodology["weights"]), 4)

    # A4 ---------------------------------------------------------------
    def test_benchmark_summary_exposes_rankings_and_transparency(self) -> None:
        response = self.client.get("/api/benchmark/summary")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["overallRanking"])
        self.assertEqual(len(body["horizonRankings"]), len(HORIZONS_DAYS))
        # Several reference stations carry warnings (Grenoble, Brest, Marseille...).
        self.assertTrue(body["stationWarnings"])
        for score in body["scores"]:
            self.assertIn("sampleCount", score)
            self.assertIn("coverageRate", score)
            self.assertIn("confidence", score)

    # A5 ---------------------------------------------------------------
    def test_rankings_validation_and_ordering(self) -> None:
        self.assertEqual(self.client.get("/api/rankings", params={"scope": "city"}).status_code, 400)

        response = self.client.get("/api/rankings", params={"scope": "national", "criterion": "global"})
        self.assertEqual(response.status_code, 200)
        rows = response.json()
        self.assertTrue(rows)
        self.assertEqual([row["rank"] for row in rows], list(range(1, len(rows) + 1)))
        scores = [row["score"] for row in rows if row["score"] is not None]
        self.assertEqual(scores, sorted(scores, reverse=True))
        # Risk #3 guard: numeric confidence is derived from the label band.
        for row in rows:
            self.assertAlmostEqual(
                row["confidenceScore"],
                confidence_numeric(row["confidence"], row["coverageRate"], row["sampleCount"]),
                places=2,
            )

    # A6 ---------------------------------------------------------------
    def test_scores_filtering_does_not_mix_criteria(self) -> None:
        response = self.client.get(
            "/api/scores",
            params={"sourceCode": "openmeteo", "horizonDays": 1, "criterion": "temperature"},
        )
        self.assertEqual(response.status_code, 200)
        records = response.json()
        self.assertTrue(records)
        for record in records:
            self.assertEqual(record["sourceCode"], "openmeteo")
            self.assertEqual(record["horizonDays"], 1)
            self.assertEqual(record["criterion"], "temperature")

    # A7 ---------------------------------------------------------------
    def test_score_timeseries_buckets_and_score_bounds(self) -> None:
        response = self.client.get(
            "/api/scores/timeseries",
            params={"criterion": "global", "citySlug": "paris", "bucket": "day"},
        )
        self.assertEqual(response.status_code, 200)
        rows = response.json()
        self.assertTrue(rows)
        for row in rows:
            for key in ("date", "sourceCode", "citySlug", "horizonDays", "criterion", "score"):
                self.assertIn(key, row)
            self.assertGreaterEqual(row["score"], 0.0)
            self.assertLessEqual(row["score"], 100.0)

    # A8 ---------------------------------------------------------------
    def test_granular_endpoints_and_limit_boundaries(self) -> None:
        forecasts = self.client.get("/api/forecasts", params={"citySlug": "paris", "limit": 5}).json()
        self.assertTrue(forecasts)
        self.assertLessEqual(len(forecasts), 5)
        self.assertIn("availabilityStatus", forecasts[0])

        observations = self.client.get("/api/observations", params={"citySlug": "paris"}).json()
        self.assertTrue(observations)
        self.assertEqual(observations[0]["completenessStatus"], "available")

        comparisons = self.client.get(
            "/api/comparisons", params={"citySlug": "paris", "horizonDays": 1, "limit": 3}
        ).json()
        self.assertLessEqual(len(comparisons), 3)

        self.assertEqual(self.client.get("/api/forecasts", params={"limit": 0}).status_code, 422)

    # A9 ---------------------------------------------------------------
    def test_every_score_carries_transparency_metadata(self) -> None:
        records = self.client.get("/api/scores").json()
        self.assertTrue(records)
        for record in records:
            self.assertIsInstance(record["sampleCount"], int)
            self.assertGreaterEqual(record["coverageRate"], 0.0)
            self.assertLessEqual(record["coverageRate"], 1.0)
            self.assertIn(record["confidence"], {"high", "medium", "low"})
            # Risk #3 guard: the label is the single source of truth (documented thresholds).
            self.assertEqual(
                record["confidence"],
                confidence_label(record["sampleCount"], record["coverageRate"]),
            )


class EmptyDatabaseApiTest(unittest.TestCase):
    """Risk #5 — the summary GET must stay side-effect free (no seeding on read)."""

    def setUp(self) -> None:
        self.engine, self.Session = support.build_env()
        self.client = TestClient(support.app)

    def tearDown(self) -> None:
        self.client.close()
        support.reset_env()

    def test_summary_returns_503_without_seeding_empty_database(self) -> None:
        from app.db.models import ForecastRun

        response = self.client.get("/api/benchmark/summary")
        self.assertEqual(response.status_code, 503)
        # The read path must not have written any history.
        with self.Session() as db:
            from sqlalchemy import func, select

            self.assertEqual(db.scalar(select(func.count(ForecastRun.id))), 0)


if __name__ == "__main__":
    unittest.main()
