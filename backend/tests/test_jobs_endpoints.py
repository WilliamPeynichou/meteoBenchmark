"""Job endpoint integration tests (P0).

Each test uses a fresh in-memory database and drives the documented
`/api/jobs/*` routes through the FastAPI TestClient.
"""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

import tests.support as support


class JobEndpointsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine, self.Session = support.build_env()
        self.client = TestClient(support.app)

    def tearDown(self) -> None:
        self.client.close()
        support.reset_env()

    # J1 ---------------------------------------------------------------
    def test_seed_demo_endpoint_generates_history(self) -> None:
        response = self.client.post("/api/jobs/seed-demo", params={"days": 2, "force": True})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreater(body["forecasts"], 0)
        self.assertGreater(body["observations"], 0)
        self.assertGreater(body["comparisons"], 0)

        # days boundary is validated by FastAPI (ge=1, le=120).
        self.assertEqual(self.client.post("/api/jobs/seed-demo", params={"days": 0}).status_code, 422)

    # J2 ---------------------------------------------------------------
    def test_collect_forecasts_endpoint_returns_counts(self) -> None:
        response = self.client.post("/api/jobs/collect-forecasts", json={"targetDate": "auto"})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreater(body["forecasts"], 0)
        self.assertTrue(body["targetDates"])

    # J3 ---------------------------------------------------------------
    def test_collect_observations_endpoint_respects_city_filter(self) -> None:
        response = self.client.post(
            "/api/jobs/collect-observations",
            json={"date": "2026-06-06", "citySlugs": ["paris"]},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["observations"], 1)
        self.assertEqual(body["cities"], ["paris"])

    # J4 ---------------------------------------------------------------
    def test_compute_scores_and_daily_pipeline_shapes(self) -> None:
        compute = self.client.post("/api/jobs/compute-scores", json={"date": "2026-06-06"})
        self.assertEqual(compute.status_code, 200)
        self.assertIn("comparisons", compute.json())

        pipeline = self.client.post("/api/jobs/daily-pipeline")
        self.assertEqual(pipeline.status_code, 200)
        body = pipeline.json()
        for key in ("observations", "comparisons", "forecasts"):
            self.assertIn(key, body)


if __name__ == "__main__":
    unittest.main()
