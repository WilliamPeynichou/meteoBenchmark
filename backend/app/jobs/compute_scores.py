from __future__ import annotations

import argparse
from datetime import date

from app.core.time import paris_today, paris_yesterday
from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services.benchmark_service import compute_comparisons_for_dates, upsert_reference_data


def resolve_date(value: str) -> date:
    if value == "yesterday":
        return paris_yesterday()
    if value == "today":
        return paris_today()
    return date.fromisoformat(value)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Calcul des écarts et agrégats de scores météo.")
    parser.add_argument("--date", default="yesterday", help="Date cible YYYY-MM-DD, today ou yesterday")
    parser.add_argument("--force", action="store_true", help="Réservé pour compatibilité ; les comparaisons sont upsertées")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        upsert_reference_data(db)
        result = compute_comparisons_for_dates(db, dates=[resolve_date(args.date)])
    print(result)


if __name__ == "__main__":
    main()
