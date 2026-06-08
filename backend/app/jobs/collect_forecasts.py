from __future__ import annotations

import argparse
from datetime import date, timedelta

from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services.benchmark_service import collect_forecasts_for_targets, upsert_reference_data


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collecte quotidienne des prévisions météo par ville/source/horizon.")
    parser.add_argument("--target-date", default="auto", help="Date cible YYYY-MM-DD ou auto pour J+1/J+3/J+5/J+7/J+10/J+15")
    parser.add_argument("--source-code", action="append", dest="source_codes", default=[], help="Code source à limiter, répétable")
    parser.add_argument("--city-slug", action="append", dest="city_slugs", default=[], help="Ville à limiter, répétable")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    Base.metadata.create_all(bind=engine)
    target_dates = None if args.target_date == "auto" else [date.fromisoformat(args.target_date)]
    with SessionLocal() as db:
        upsert_reference_data(db)
        result = collect_forecasts_for_targets(
            db,
            target_dates=target_dates,
            source_codes=args.source_codes or None,
            city_slugs=args.city_slugs or None,
        )
    print(result)


if __name__ == "__main__":
    main()
