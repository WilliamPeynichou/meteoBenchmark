from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTES_PATH = ROOT / "backend" / "app" / "api" / "routes.py"
MAIN_PATH = ROOT / "backend" / "app" / "main.py"
JOBS_DIR = ROOT / "backend" / "app" / "jobs"
DOCS = [
    ROOT / "README.md",
    ROOT / "docs" / "api-contract.md",
    ROOT / "docs" / "operations.md",
]


class ApiAndJobsContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.routes = ROUTES_PATH.read_text(encoding="utf-8")
        cls.main = MAIN_PATH.read_text(encoding="utf-8")
        cls.docs = "\n".join(path.read_text(encoding="utf-8") for path in DOCS)

    def test_fastapi_app_is_exposed_at_documented_import_path(self) -> None:
        self.assertIn("app = FastAPI(", self.main)
        self.assertIn("app.include_router(router)", self.main)
        self.assertIn("CORSMiddleware", self.main)
        self.assertIn("Base.metadata.create_all", self.main)
        self.assertIn("upsert_reference_data", self.main)
        self.assertIn("seed_demo_history", self.main)

    def test_api_router_uses_expected_prefix_and_public_routes(self) -> None:
        self.assertIn('router = APIRouter(prefix="/api")', self.routes)
        for route in [
            '"/health"',
            '"/cities"',
            '"/cities/{slug}"',
            '"/sources"',
            '"/stations"',
            '"/methodology"',
            '"/benchmark/summary"',
            '"/rankings"',
            '"/scores"',
            '"/scores/timeseries"',
            '"/forecasts"',
            '"/observations"',
            '"/comparisons"',
        ]:
            self.assertIn(route, self.routes)

    def test_api_router_exposes_documented_internal_jobs(self) -> None:
        for route in [
            '"/jobs/collect-forecasts"',
            '"/jobs/collect-observations"',
            '"/jobs/compute-scores"',
            '"/jobs/daily-pipeline"',
            '"/jobs/seed-demo"',
        ]:
            self.assertIn(route, self.routes)

    def test_documented_cli_job_modules_exist_and_delegate_to_services(self) -> None:
        expected_modules = {
            "collect_forecasts.py": "collect_forecasts_for_targets",
            "collect_observations.py": "collect_observations_for_dates",
            "compute_scores.py": "compute_comparisons_for_dates",
            "daily_pipeline.py": "collect_forecasts_for_targets",
            "seed_demo.py": "seed_demo_history",
        }
        for filename, service_marker in expected_modules.items():
            path = JOBS_DIR / filename
            self.assertTrue(path.exists(), f"{filename} must exist")
            content = path.read_text(encoding="utf-8")
            self.assertIn("def main()", content)
            self.assertIn("SessionLocal", content)
            self.assertIn(service_marker, content)

    def test_documentation_references_executable_job_modules(self) -> None:
        for command in [
            "python -m app.jobs.collect_forecasts",
            "python -m app.jobs.collect_observations",
            "python -m app.jobs.compute_scores",
            "python -m app.jobs.daily_pipeline",
        ]:
            self.assertIn(command, self.docs)


if __name__ == "__main__":
    unittest.main()
