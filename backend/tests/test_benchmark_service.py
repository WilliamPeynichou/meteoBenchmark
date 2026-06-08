"""Service-layer tests for benchmark_service (P0).

These run against an isolated in-memory SQLite database and exercise the
deterministic generators, idempotent upserts and the multi-dimension score
aggregation that were previously untested at runtime.
"""

from __future__ import annotations

import unittest
from datetime import date
from statistics import fmean

from sqlalchemy import func, select

import tests.support as support
from app.db.models import City, DailyObservation, ForecastRun, ScoreAggregate, WeatherSource
from app.services.benchmark_service import (
    compute_comparisons_for_dates,
    compute_score_aggregates,
    deterministic_noise,
    generate_forecast_values,
    generate_observation_values,
    seed_demo_history,
    upsert_forecast,
    upsert_observation,
    upsert_reference_data,
)
from app.services.scoring import confidence_label


def _get_city(db, slug: str) -> City:
    return db.scalar(select(City).where(City.slug == slug))


def _get_source(db, code: str) -> WeatherSource:
    return db.scalar(select(WeatherSource).where(WeatherSource.code == code))


class DeterministicGeneratorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine, self.Session = support.build_env()

    def tearDown(self) -> None:
        support.reset_env()

    # S1 ---------------------------------------------------------------
    def test_deterministic_noise_is_stable_and_bounded(self) -> None:
        first = deterministic_noise("paris", date(2026, 6, 7), "temp", scale=5.0)
        second = deterministic_noise("paris", date(2026, 6, 7), "temp", scale=5.0)
        self.assertEqual(first, second)
        self.assertLessEqual(abs(first), 5.0)
        self.assertNotEqual(
            deterministic_noise("paris", 1, scale=5.0),
            deterministic_noise("lyon", 1, scale=5.0),
        )

    # S2 ---------------------------------------------------------------
    def test_generate_observation_values_is_reproducible_and_physically_bounded(self) -> None:
        with self.Session() as db:
            upsert_reference_data(db)
            city = _get_city(db, "paris")
            first = generate_observation_values(city, support.SEED_END)
            second = generate_observation_values(city, support.SEED_END)

        self.assertEqual(first, second)
        self.assertGreaterEqual(first["humidity_pct"], 35.0)
        self.assertLessEqual(first["humidity_pct"], 100.0)
        self.assertGreaterEqual(first["uv_index"], 0.0)
        self.assertLessEqual(first["uv_index"], 10.0)
        self.assertGreaterEqual(first["visibility_km"], 1.0)
        self.assertGreaterEqual(first["temp_max_c"], first["temp_min_c"])
        self.assertIn(first["condition_code"], {"sunny", "partly_cloudy", "cloudy", "fog", "rain", "storm", "snow", "mixed"})

    # S3 ---------------------------------------------------------------
    def test_generate_forecast_values_respects_source_supported_metrics(self) -> None:
        with self.Session() as db:
            upsert_reference_data(db)
            city = _get_city(db, "paris")
            with_humidity = generate_forecast_values(_get_source(db, "meteofrance"), city, support.SEED_END, 1)
            without_humidity = generate_forecast_values(_get_source(db, "weathernews"), city, support.SEED_END, 1)
            with_cloud = generate_forecast_values(_get_source(db, "openmeteo"), city, support.SEED_END, 1)

        self.assertIsNotNone(with_humidity["humidity_pct"])
        self.assertIsNotNone(with_humidity["pressure_hpa"])
        self.assertIsNone(without_humidity["humidity_pct"])
        self.assertIsNone(without_humidity["cloud_cover_pct"])
        self.assertIsNotNone(with_cloud["cloud_cover_pct"])
        # Visibility/UV are never emitted by the demo forecast collector.
        self.assertIsNone(with_humidity["visibility_km"])
        self.assertIsNone(with_humidity["uv_index"])


class UpsertIdempotencyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine, self.Session = support.build_env()

    def tearDown(self) -> None:
        support.reset_env()

    # S4 ---------------------------------------------------------------
    def test_observation_and_forecast_upserts_are_idempotent(self) -> None:
        with self.Session() as db:
            upsert_reference_data(db)
            city = _get_city(db, "paris")
            source = _get_source(db, "openmeteo")
            target = support.SEED_END

            first_obs = upsert_observation(db, city, target)
            db.flush()
            second_obs = upsert_observation(db, city, target)
            db.flush()
            self.assertEqual(first_obs.id, second_obs.id)

            first_fc = upsert_forecast(db, source, city, target, 1)
            db.flush()
            second_fc = upsert_forecast(db, source, city, target, 1)
            db.flush()
            self.assertEqual(first_fc.id, second_fc.id)
            db.commit()

            self.assertEqual(db.scalar(select(func.count(DailyObservation.id))), 1)
            self.assertEqual(db.scalar(select(func.count(ForecastRun.id))), 1)


class AggregationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine, cls.Session = support.build_env()
        with cls.Session() as db:
            seed_demo_history(db, days=2, end_date=support.SEED_END, force=True)
        cls.period_start = date(2026, 6, 6)
        cls.period_end = support.SEED_END

    @classmethod
    def tearDownClass(cls) -> None:
        support.reset_env()

    # S6 ---------------------------------------------------------------
    def test_seed_demo_history_is_skipped_without_force(self) -> None:
        with self.Session() as db:
            result = seed_demo_history(db, days=2, end_date=support.SEED_END)
        self.assertIn("skipped", result)
        self.assertGreater(result["skipped"], 0)

    # S7 ---------------------------------------------------------------
    def test_national_global_aggregate_matches_underlying_comparisons(self) -> None:
        with self.Session() as db:
            source = _get_source(db, "openmeteo")
            aggregate = db.scalar(
                select(ScoreAggregate).where(
                    ScoreAggregate.source_id == source.id,
                    ScoreAggregate.city_id.is_(None),
                    ScoreAggregate.region.is_(None),
                    ScoreAggregate.horizon_days.is_(None),
                    ScoreAggregate.criterion == "global",
                    ScoreAggregate.period_start == self.period_start,
                    ScoreAggregate.period_end == self.period_end,
                )
            )
            self.assertIsNotNone(aggregate)

            from app.db.models import ForecastComparison

            comparisons = db.scalars(
                select(ForecastComparison).where(
                    ForecastComparison.source_id == source.id,
                    ForecastComparison.target_date >= self.period_start,
                    ForecastComparison.target_date <= self.period_end,
                )
            ).all()
            scored = [c.global_score for c in comparisons if c.global_score is not None]

            self.assertEqual(aggregate.sample_count, len(scored))
            self.assertAlmostEqual(aggregate.score, round(fmean(scored), 2), places=2)
            self.assertAlmostEqual(aggregate.coverage_rate, round(len(scored) / len(comparisons), 4), places=4)
            self.assertEqual(aggregate.confidence, confidence_label(aggregate.sample_count, aggregate.coverage_rate))

    def test_aggregate_dimensions_cover_national_region_city_and_horizon(self) -> None:
        with self.Session() as db:
            source = _get_source(db, "meteofrance")
            base = select(ScoreAggregate).where(
                ScoreAggregate.source_id == source.id,
                ScoreAggregate.criterion == "global",
                ScoreAggregate.period_start == self.period_start,
                ScoreAggregate.period_end == self.period_end,
            )
            national = db.scalar(base.where(ScoreAggregate.city_id.is_(None), ScoreAggregate.region.is_(None), ScoreAggregate.horizon_days == 1))
            region = db.scalar(base.where(ScoreAggregate.city_id.is_(None), ScoreAggregate.region.is_not(None), ScoreAggregate.horizon_days == 1))
            city = db.scalar(base.where(ScoreAggregate.city_id.is_not(None), ScoreAggregate.horizon_days == 1))

        for aggregate in (national, region, city):
            self.assertIsNotNone(aggregate)
            self.assertGreaterEqual(aggregate.coverage_rate, 0.0)
            self.assertLessEqual(aggregate.coverage_rate, 1.0)
            if aggregate.score is not None:
                self.assertGreaterEqual(aggregate.score, 0.0)
                self.assertLessEqual(aggregate.score, 100.0)


class ComparisonEdgeCaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine, self.Session = support.build_env()

    def tearDown(self) -> None:
        support.reset_env()

    # S9 ---------------------------------------------------------------
    def test_compute_comparisons_skips_forecasts_without_observation(self) -> None:
        orphan_date = date(2030, 1, 1)
        with self.Session() as db:
            upsert_reference_data(db)
            city = _get_city(db, "paris")
            source = _get_source(db, "openmeteo")
            upsert_forecast(db, source, city, orphan_date, 1)
            db.commit()

            result = compute_comparisons_for_dates(db, dates=[orphan_date])
        self.assertEqual(result["comparisons"], 0)


if __name__ == "__main__":
    unittest.main()
