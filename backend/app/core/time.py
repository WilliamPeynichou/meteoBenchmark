"""Civil-day helpers anchored on Europe/Paris.

The benchmark methodology defines the reference day as a French civil day
(00:00–23:59 Europe/Paris). Business "today"/"yesterday" must therefore be
derived from Paris time, not from the server's local/UTC clock, otherwise the
daily jobs can be off by one day when the server runs in UTC near midnight.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PARIS_TZ = ZoneInfo("Europe/Paris")


def to_paris_date(instant: datetime) -> date:
    """Return the Europe/Paris civil date for an instant (assumes UTC if naive)."""

    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    return instant.astimezone(PARIS_TZ).date()


def paris_now() -> datetime:
    return datetime.now(PARIS_TZ)


def paris_today() -> date:
    return paris_now().date()


def paris_yesterday() -> date:
    return paris_today() - timedelta(days=1)
