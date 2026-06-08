"""Shared test helpers: isolated in-memory SQLite app environment.

Importing this module forces a safe, side-effect-free configuration BEFORE the
application package is imported, so the real database file is never touched and
the FastAPI lifespan seeding never runs against a production engine.
"""

from __future__ import annotations

import os

# Force a safe configuration before any app module reads the settings.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("AUTO_CREATE_TABLES", "false")
os.environ.setdefault("SEED_REFERENCE_ON_STARTUP", "false")
os.environ.setdefault("SEED_DEMO_ON_EMPTY_DB", "false")

from collections.abc import Generator  # noqa: E402
from datetime import date  # noqa: E402

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.db.models import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

# Deterministic period used by seeded integration tests.
SEED_END = date(2026, 6, 7)
SEED_DAYS = 5
SEED_START = date(2026, 6, 3)


def build_env() -> tuple[object, sessionmaker]:
    """Create a fresh in-memory database and wire it into the FastAPI app."""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return engine, TestingSession


def reset_env() -> None:
    app.dependency_overrides.clear()
