from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services.benchmark_service import seed_demo_history, upsert_reference_data

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if settings.seed_reference_on_startup:
            upsert_reference_data(db)
        if settings.seed_demo_on_empty_db:
            seed_demo_history(db, days=settings.demo_history_days)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="API de benchmark de fiabilité météo : collecte, normalisation, scoring et transparence station officielle.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
