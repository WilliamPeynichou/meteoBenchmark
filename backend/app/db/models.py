from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class WeatherSource(TimestampMixin, Base):
    __tablename__ = "weather_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="demo", nullable=False)
    access_mode: Mapped[str] = mapped_column(String(120), default="demo", nullable=False)
    website_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    supports_horizons: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    supported_metrics: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    legal_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    forecasts: Mapped[list["ForecastRun"]] = relationship(back_populates="source", cascade="all, delete-orphan")
    score_aggregates: Mapped[list["ScoreAggregate"]] = relationship(back_populates="source", cascade="all, delete-orphan")


class WeatherStation(TimestampMixin, Base):
    __tablename__ = "weather_stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    network: Mapped[str] = mapped_column(String(120), default="Météo-France", nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reliability_level: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    available_metrics: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict, nullable=False)

    cities: Mapped[list["City"]] = relationship(back_populates="reference_station")
    observations: Mapped[list["DailyObservation"]] = relationship(back_populates="station", cascade="all, delete-orphan")


class City(TimestampMixin, Base):
    __tablename__ = "cities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    region: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    country: Mapped[str] = mapped_column(String(80), default="France", nullable=False)
    climate_type: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    climate_tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reference_station_id: Mapped[int] = mapped_column(ForeignKey("weather_stations.id"), nullable=False)
    station_distance_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    station_altitude_delta_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    warnings: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    reference_station: Mapped[WeatherStation] = relationship(back_populates="cities")
    forecasts: Mapped[list["ForecastRun"]] = relationship(back_populates="city", cascade="all, delete-orphan")
    observations: Mapped[list["DailyObservation"]] = relationship(back_populates="city", cascade="all, delete-orphan")
    score_aggregates: Mapped[list["ScoreAggregate"]] = relationship(back_populates="city", cascade="all, delete-orphan")


class WeatherValuesMixin:
    temp_min_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temp_max_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temp_mean_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feels_like_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    precipitation_expected: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    precipitation_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    precipitation_probability_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_speed_kmh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_gust_kmh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_direction_deg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    condition_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    humidity_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pressure_hpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    visibility_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uv_index: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cloud_cover_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)


class ForecastRun(TimestampMixin, WeatherValuesMixin, Base):
    __tablename__ = "forecast_runs"
    __table_args__ = (
        UniqueConstraint("source_id", "city_id", "target_date", "horizon_days", "collected_on", name="uq_forecast_daily_run"),
        Index("ix_forecast_lookup", "city_id", "source_id", "target_date", "horizon_days"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id"), nullable=False)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), nullable=False)
    target_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    collected_on: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="available", nullable=False)
    availability_status: Mapped[str] = mapped_column(String(40), default="available", nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    source: Mapped[WeatherSource] = relationship(back_populates="forecasts")
    city: Mapped[City] = relationship(back_populates="forecasts")
    comparison: Mapped[Optional["ForecastComparison"]] = relationship(back_populates="forecast", cascade="all, delete-orphan", uselist=False)


class DailyObservation(TimestampMixin, WeatherValuesMixin, Base):
    __tablename__ = "daily_observations"
    __table_args__ = (
        UniqueConstraint("city_id", "station_id", "target_date", name="uq_daily_observation"),
        Index("ix_observation_lookup", "city_id", "station_id", "target_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), nullable=False)
    station_id: Mapped[int] = mapped_column(ForeignKey("weather_stations.id"), nullable=False)
    target_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    completeness_status: Mapped[str] = mapped_column(String(40), default="available", nullable=False)
    availability_status: Mapped[str] = mapped_column(String(40), default="available", nullable=False)
    available_fields: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    validated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    city: Mapped[City] = relationship(back_populates="observations")
    station: Mapped[WeatherStation] = relationship(back_populates="observations")
    comparisons: Mapped[list["ForecastComparison"]] = relationship(back_populates="observation", cascade="all, delete-orphan")


class ForecastComparison(TimestampMixin, Base):
    __tablename__ = "forecast_comparisons"
    __table_args__ = (
        UniqueConstraint("forecast_run_id", "observation_id", name="uq_forecast_observation_comparison"),
        Index("ix_comparison_target", "target_date", "source_id", "city_id", "horizon_days"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    forecast_run_id: Mapped[int] = mapped_column(ForeignKey("forecast_runs.id"), nullable=False)
    observation_id: Mapped[int] = mapped_column(ForeignKey("daily_observations.id"), nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id"), nullable=False)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), nullable=False)
    station_id: Mapped[int] = mapped_column(ForeignKey("weather_stations.id"), nullable=False)
    target_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    temp_min_error_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temp_max_error_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temp_mean_error_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feels_like_error_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    precipitation_error_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    precipitation_event_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    wind_speed_error_kmh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_gust_error_kmh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_direction_error_deg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    condition_match_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    temperature_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rain_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    conditions_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    humidity_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pressure_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    visibility_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uv_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cloud_cover_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    global_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    criterion_scores: Mapped[dict[str, Optional[float]]] = mapped_column(JSON, default=dict, nullable=False)
    coverage_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    availability_status: Mapped[str] = mapped_column(String(40), default="available", nullable=False)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    forecast: Mapped[ForecastRun] = relationship(back_populates="comparison")
    observation: Mapped[DailyObservation] = relationship(back_populates="comparisons")
    source: Mapped[WeatherSource] = relationship()
    city: Mapped[City] = relationship()
    station: Mapped[WeatherStation] = relationship()


class ScoreAggregate(TimestampMixin, Base):
    __tablename__ = "score_aggregates"
    __table_args__ = (
        UniqueConstraint(
            "source_id",
            "city_id",
            "region",
            "horizon_days",
            "criterion",
            "period_start",
            "period_end",
            name="uq_score_aggregate_dimensions",
        ),
        Index("ix_score_aggregate_lookup", "criterion", "period_start", "period_end", "horizon_days"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("weather_sources.id"), nullable=False)
    city_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cities.id"), nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    horizon_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    criterion: Mapped[str] = mapped_column(String(40), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sample_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    coverage_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence: Mapped[str] = mapped_column(String(20), default="low", nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    source: Mapped[WeatherSource] = relationship(back_populates="score_aggregates")
    city: Mapped[Optional[City]] = relationship(back_populates="score_aggregates")


class CollectionLog(Base):
    __tablename__ = "collection_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    source_code: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    city_slug: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    target_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
