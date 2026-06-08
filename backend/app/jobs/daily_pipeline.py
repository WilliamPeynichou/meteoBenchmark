from __future__ import annotations

from app.core.time import paris_yesterday
from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services.benchmark_service import collect_forecasts_for_targets, collect_observations_for_dates, compute_comparisons_for_dates, upsert_reference_data


def main() -> None:
    Base.metadata.create_all(bind=engine)
    yesterday = paris_yesterday()
    with SessionLocal() as db:
        upsert_reference_data(db)
        observations = collect_observations_for_dates(db, dates=[yesterday])
        comparisons = compute_comparisons_for_dates(db, dates=[yesterday])
        forecasts = collect_forecasts_for_targets(db)
    print({"observations": observations, "comparisons": comparisons, "forecasts": forecasts})


if __name__ == "__main__":
    main()
