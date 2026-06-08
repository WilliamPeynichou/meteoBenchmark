from __future__ import annotations

import argparse

from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services.benchmark_service import seed_demo_history


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère un historique démo déterministe pour le benchmark météo.")
    parser.add_argument("--days", type=int, default=21)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        result = seed_demo_history(db, days=args.days, force=args.force)
    print(result)


if __name__ == "__main__":
    main()
