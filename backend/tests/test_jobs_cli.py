"""Smoke import of the documented job CLI modules (J5).

Importing each module proves it is loadable and exposes a callable ``main``
entry point without running the heavy side effects of the jobs themselves.
The safe in-memory configuration is forced by importing ``tests.support`` first.
"""

from __future__ import annotations

import importlib
import unittest

import tests.support  # noqa: F401  (forces sqlite/in-memory + disables lifespan seeding)

JOB_MODULES = [
    "collect_forecasts",
    "collect_observations",
    "compute_scores",
    "daily_pipeline",
    "seed_demo",
]


class JobCliModulesTest(unittest.TestCase):
    def test_each_job_module_exposes_a_callable_main(self) -> None:
        for name in JOB_MODULES:
            module = importlib.import_module(f"app.jobs.{name}")
            self.assertTrue(hasattr(module, "main"), f"{name}.main missing")
            self.assertTrue(callable(module.main))


if __name__ == "__main__":
    unittest.main()
