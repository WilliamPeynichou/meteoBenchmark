"""Guard tests for risk #4: the business day must follow Europe/Paris.

These pin the civil-day conversion so a server running in UTC near midnight no
longer collects the wrong day, as mandated by docs/architecture.md and
docs/operations.md.
"""

from __future__ import annotations

import unittest
from datetime import date, datetime, timedelta, timezone

from app.api.routes import parse_observation_dates
from app.core.time import paris_today, paris_yesterday, to_paris_date


class CivilDayTimezoneTest(unittest.TestCase):
    def test_utc_late_evening_maps_to_next_paris_day_winter(self) -> None:
        # 23:30 UTC on 1 Jan = 00:30 Paris (UTC+1) on 2 Jan.
        instant = datetime(2026, 1, 1, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(to_paris_date(instant), date(2026, 1, 2))

    def test_utc_late_evening_maps_to_next_paris_day_summer(self) -> None:
        # 22:30 UTC on 1 Jun = 00:30 Paris (UTC+2, DST) on 2 Jun.
        instant = datetime(2026, 6, 1, 22, 30, tzinfo=timezone.utc)
        self.assertEqual(to_paris_date(instant), date(2026, 6, 2))

    def test_naive_datetime_is_treated_as_utc(self) -> None:
        self.assertEqual(to_paris_date(datetime(2026, 6, 1, 22, 30)), date(2026, 6, 2))

    def test_parse_observation_dates_uses_paris_civil_day(self) -> None:
        self.assertEqual(parse_observation_dates("yesterday"), [paris_yesterday()])
        self.assertEqual(parse_observation_dates(None), [paris_today() - timedelta(days=1)])
        self.assertEqual(parse_observation_dates("today"), [paris_today()])
        self.assertEqual(parse_observation_dates("2026-06-07"), [date(2026, 6, 7)])


if __name__ == "__main__":
    unittest.main()
