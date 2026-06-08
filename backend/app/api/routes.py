from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import Select, and_, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.constants import GLOBAL_WEIGHTS, HORIZONS_DAYS
from app.core.time import paris_today
from app.db.models import City, DailyObservation, ForecastComparison, ForecastRun, ScoreAggregate, WeatherSource, WeatherStation
from app.db.session import get_db
from app.schemas import (
    BenchmarkSummaryResponse,
    CityResponse,
    ComparisonResponse,
    ForecastResponse,
    MethodologyResponse,
    ObservationResponse,
    ReferenceStationResponse,
    ScoreResponse,
    SourceResponse,
    StationResponse,
)
from app.services.benchmark_service import (
    collect_forecasts_for_targets,
    collect_observations_for_dates,
    compute_comparisons_for_dates,
    compute_score_aggregates,
    seed_demo_history,
    upsert_reference_data,
)
from app.services.scoring import confidence_numeric

router = APIRouter(prefix="/api")


class CollectForecastsRequest(BaseModel):
    targetDate: Optional[str] = Field(default="auto")
    sourceCodes: list[str] = Field(default_factory=list)
    citySlugs: list[str] = Field(default_factory=list)


class CollectObservationsRequest(BaseModel):
    date: Optional[str] = Field(default="yesterday")
    citySlugs: list[str] = Field(default_factory=list)


class ComputeScoresRequest(BaseModel):
    date: Optional[str] = Field(default="yesterday")
    force: bool = False


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    database_status = "ok"
    try:
        db.execute(select(1)).scalar_one()
    except Exception:  # pragma: no cover - defensive runtime health path
        database_status = "error"
    return {
        "status": "ok" if database_status == "ok" else "degraded",
        "service": "weather-benchmark-api",
        "database": database_status,
        "version": "0.1.0",
    }


@router.get("/cities", response_model=list[CityResponse])
def list_cities(db: Session = Depends(get_db)) -> list[CityResponse]:
    cities = db.scalars(select(City).options(joinedload(City.reference_station)).order_by(City.name)).all()
    return [city_to_response(city) for city in cities]


@router.get("/cities/{slug}", response_model=CityResponse)
def get_city(slug: str, db: Session = Depends(get_db)) -> CityResponse:
    city = db.scalar(select(City).options(joinedload(City.reference_station)).where(City.slug == slug))
    if city is None:
        raise HTTPException(status_code=404, detail="Ville non suivie")
    return city_to_response(city)


@router.get("/sources", response_model=list[SourceResponse])
def list_sources(db: Session = Depends(get_db)) -> list[SourceResponse]:
    sources = db.scalars(select(WeatherSource).order_by(WeatherSource.name)).all()
    return [source_to_response(source) for source in sources]


@router.get("/stations", response_model=list[StationResponse])
def list_stations(db: Session = Depends(get_db)) -> list[StationResponse]:
    stations = db.scalars(select(WeatherStation).order_by(WeatherStation.name)).all()
    cities_by_station = {city.reference_station_id: city for city in db.scalars(select(City)).all()}
    last_observations = dict(
        db.execute(
            select(DailyObservation.station_id, func.max(DailyObservation.validated_at)).group_by(DailyObservation.station_id)
        ).all()
    )
    return [station_to_response(station, cities_by_station.get(station.id), last_observations.get(station.id)) for station in stations]


@router.get("/methodology", response_model=MethodologyResponse)
def methodology() -> MethodologyResponse:
    return methodology_response()


@router.get("/scores", response_model=list[ScoreResponse])
def list_scores(
    sourceCode: Optional[str] = None,
    citySlug: Optional[str] = None,
    region: Optional[str] = None,
    horizonDays: Optional[int] = Query(default=None),
    criterion: Optional[str] = Query(default=None),
    periodStart: Optional[date] = None,
    periodEnd: Optional[date] = None,
    scope: Optional[str] = Query(default=None, pattern="^(national|region|city)?$"),
    db: Session = Depends(get_db),
) -> list[ScoreResponse]:
    period_start, period_end = resolve_period(db, periodStart, periodEnd)
    if period_start is None or period_end is None:
        return []
    query = select(ScoreAggregate).options(joinedload(ScoreAggregate.source), joinedload(ScoreAggregate.city)).where(
        ScoreAggregate.period_start == period_start,
        ScoreAggregate.period_end == period_end,
    )
    if sourceCode:
        query = query.join(WeatherSource, ScoreAggregate.source_id == WeatherSource.id).where(WeatherSource.code == sourceCode)
    if criterion:
        query = query.where(ScoreAggregate.criterion == criterion)
    else:
        query = query.where(ScoreAggregate.criterion.in_(["global", "temperature", "rain", "wind", "conditions"]))
    if horizonDays:
        query = query.where(ScoreAggregate.horizon_days == horizonDays)
    else:
        query = query.where(ScoreAggregate.horizon_days.is_not(None))

    if scope == "national":
        query = query.where(ScoreAggregate.city_id.is_(None), ScoreAggregate.region.is_(None))
    elif scope == "region":
        query = query.where(ScoreAggregate.city_id.is_(None), ScoreAggregate.region.is_not(None))
        if region:
            query = query.where(ScoreAggregate.region == region)
    elif scope == "city" or citySlug:
        query = query.where(ScoreAggregate.city_id.is_not(None))
        if citySlug:
            query = query.join(City, ScoreAggregate.city_id == City.id).where(City.slug == citySlug)
    else:
        query = query.where(ScoreAggregate.city_id.is_not(None), ScoreAggregate.region.is_(None))

    aggregates = db.scalars(query.order_by(ScoreAggregate.score.desc().nullslast(), ScoreAggregate.sample_count.desc())).all()
    return [score_to_response(aggregate) for aggregate in aggregates]


@router.get("/rankings")
def rankings(
    scope: str = Query(default="national", pattern="^(national|region|city)$"),
    citySlug: Optional[str] = None,
    region: Optional[str] = None,
    horizonDays: Optional[int] = None,
    criterion: str = Query(default="global"),
    periodStart: Optional[date] = None,
    periodEnd: Optional[date] = None,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    period_start, period_end = resolve_period(db, periodStart, periodEnd)
    if period_start is None or period_end is None:
        return []
    query = select(ScoreAggregate).options(joinedload(ScoreAggregate.source), joinedload(ScoreAggregate.city)).where(
        ScoreAggregate.period_start == period_start,
        ScoreAggregate.period_end == period_end,
        ScoreAggregate.criterion == criterion,
    )
    if horizonDays:
        query = query.where(ScoreAggregate.horizon_days == horizonDays)
    else:
        query = query.where(ScoreAggregate.horizon_days.is_(None))
    if scope == "national":
        query = query.where(ScoreAggregate.city_id.is_(None), ScoreAggregate.region.is_(None))
    elif scope == "region":
        query = query.where(ScoreAggregate.city_id.is_(None), ScoreAggregate.region == region)
    elif scope == "city":
        if not citySlug:
            raise HTTPException(status_code=400, detail="citySlug requis pour scope=city")
        query = query.join(City, ScoreAggregate.city_id == City.id).where(City.slug == citySlug)

    aggregates = db.scalars(query.order_by(ScoreAggregate.score.desc().nullslast(), ScoreAggregate.coverage_rate.desc())).all()
    return [ranking_row(index + 1, aggregate) for index, aggregate in enumerate(aggregates)]


@router.get("/scores/timeseries")
def score_timeseries(
    sourceCode: Optional[str] = None,
    citySlug: Optional[str] = None,
    horizonDays: Optional[int] = None,
    criterion: str = Query(default="global"),
    periodStart: Optional[date] = None,
    periodEnd: Optional[date] = None,
    bucket: str = Query(default="month", pattern="^(day|week|month)$"),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    period_start, period_end = resolve_period(db, periodStart, periodEnd)
    if period_start is None or period_end is None:
        return []
    query = select(ForecastComparison).options(joinedload(ForecastComparison.source), joinedload(ForecastComparison.city)).where(
        ForecastComparison.target_date >= period_start,
        ForecastComparison.target_date <= period_end,
    )
    if sourceCode:
        query = query.join(WeatherSource, ForecastComparison.source_id == WeatherSource.id).where(WeatherSource.code == sourceCode)
    if citySlug:
        query = query.join(City, ForecastComparison.city_id == City.id).where(City.slug == citySlug)
    if horizonDays:
        query = query.where(ForecastComparison.horizon_days == horizonDays)
    rows = db.scalars(query).all()
    grouped: dict[tuple[date, str, str, int, str], list[float]] = {}
    for row in rows:
        value = comparison_criterion_value(row, criterion)
        if value is None or row.source is None or row.city is None:
            continue
        bucket_date = bucket_start(row.target_date, bucket)
        key = (bucket_date, row.source.code, row.city.slug, row.horizon_days, criterion)
        grouped.setdefault(key, []).append(float(value))
    result = []
    for (bucket_date, source_code, city_slug, horizon_days, criterion_name), values in grouped.items():
        result.append(
            {
                "date": bucket_date.isoformat(),
                "bucketStart": bucket_date.isoformat(),
                "sourceCode": source_code,
                "citySlug": city_slug,
                "horizonDays": horizon_days,
                "criterion": criterion_name,
                "score": round(sum(values) / len(values), 2),
            }
        )
    return sorted(result, key=lambda item: (item["date"], item["sourceCode"], item["citySlug"], item["horizonDays"]))


@router.get("/forecasts", response_model=list[ForecastResponse])
def forecasts(
    citySlug: Optional[str] = None,
    sourceCode: Optional[str] = None,
    targetDate: Optional[date] = None,
    horizonDays: Optional[int] = None,
    limit: int = Query(default=250, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[ForecastResponse]:
    query = select(ForecastRun).options(joinedload(ForecastRun.city), joinedload(ForecastRun.source))
    if citySlug:
        query = query.join(City, ForecastRun.city_id == City.id).where(City.slug == citySlug)
    if sourceCode:
        query = query.join(WeatherSource, ForecastRun.source_id == WeatherSource.id).where(WeatherSource.code == sourceCode)
    if targetDate:
        query = query.where(ForecastRun.target_date == targetDate)
    if horizonDays:
        query = query.where(ForecastRun.horizon_days == horizonDays)
    rows = db.scalars(query.order_by(ForecastRun.target_date.desc(), ForecastRun.horizon_days.asc()).limit(limit)).all()
    return [forecast_to_response(row) for row in rows]


@router.get("/observations", response_model=list[ObservationResponse])
def observations(
    citySlug: Optional[str] = None,
    stationCode: Optional[str] = None,
    dateStart: Optional[date] = None,
    dateEnd: Optional[date] = None,
    limit: int = Query(default=250, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[ObservationResponse]:
    query = select(DailyObservation).options(joinedload(DailyObservation.city), joinedload(DailyObservation.station))
    if citySlug:
        query = query.join(City, DailyObservation.city_id == City.id).where(City.slug == citySlug)
    if stationCode:
        query = query.join(WeatherStation, DailyObservation.station_id == WeatherStation.id).where(WeatherStation.code == stationCode)
    if dateStart:
        query = query.where(DailyObservation.target_date >= dateStart)
    if dateEnd:
        query = query.where(DailyObservation.target_date <= dateEnd)
    rows = db.scalars(query.order_by(DailyObservation.target_date.desc()).limit(limit)).all()
    return [observation_to_response(row) for row in rows]


@router.get("/comparisons", response_model=list[ComparisonResponse])
def comparisons(
    citySlug: Optional[str] = None,
    sourceCode: Optional[str] = None,
    targetDate: Optional[date] = None,
    horizonDays: Optional[int] = None,
    limit: int = Query(default=180, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[ComparisonResponse]:
    query = select(ForecastComparison).options(
        joinedload(ForecastComparison.forecast),
        joinedload(ForecastComparison.observation),
        joinedload(ForecastComparison.source),
        joinedload(ForecastComparison.city),
        joinedload(ForecastComparison.station),
    )
    if citySlug:
        query = query.join(City, ForecastComparison.city_id == City.id).where(City.slug == citySlug)
    if sourceCode:
        query = query.join(WeatherSource, ForecastComparison.source_id == WeatherSource.id).where(WeatherSource.code == sourceCode)
    if targetDate:
        query = query.where(ForecastComparison.target_date == targetDate)
    if horizonDays:
        query = query.where(ForecastComparison.horizon_days == horizonDays)
    rows = db.scalars(query.order_by(ForecastComparison.target_date.desc(), ForecastComparison.global_score.desc().nullslast()).limit(limit)).all()
    return [comparison_to_response(row) for row in rows]


@router.get("/benchmark/summary", response_model=BenchmarkSummaryResponse)
def benchmark_summary(
    citySlug: Optional[str] = None,
    sourceCode: Optional[str] = None,
    horizonDays: Optional[int] = None,
    criterion: Optional[str] = None,
    periodStart: Optional[date] = None,
    periodEnd: Optional[date] = None,
    db: Session = Depends(get_db),
) -> BenchmarkSummaryResponse:
    period_start, period_end = resolve_period(db, periodStart, periodEnd)
    if period_start is None or period_end is None:
        # A GET must stay side-effect free: never seed from the read path.
        # Seeding happens at startup (lifespan) or via POST /api/jobs/seed-demo.
        raise HTTPException(
            status_code=503,
            detail="Historique de benchmark indisponible : initialiser via le démarrage applicatif ou POST /api/jobs/seed-demo.",
        )

    cities = db.scalars(select(City).options(joinedload(City.reference_station)).order_by(City.name)).all()
    sources = db.scalars(select(WeatherSource).order_by(WeatherSource.name)).all()
    station_city = {city.reference_station_id: city for city in cities}
    last_observations = dict(
        db.execute(select(DailyObservation.station_id, func.max(DailyObservation.validated_at)).group_by(DailyObservation.station_id)).all()
    )
    stations = db.scalars(select(WeatherStation).order_by(WeatherStation.name)).all()

    score_query = select(ScoreAggregate).options(joinedload(ScoreAggregate.source), joinedload(ScoreAggregate.city)).where(
        ScoreAggregate.period_start == period_start,
        ScoreAggregate.period_end == period_end,
        ScoreAggregate.city_id.is_not(None),
        ScoreAggregate.region.is_(None),
        ScoreAggregate.horizon_days.is_not(None),
    )
    if citySlug:
        score_query = score_query.join(City, ScoreAggregate.city_id == City.id).where(City.slug == citySlug)
    if sourceCode:
        score_query = score_query.join(WeatherSource, ScoreAggregate.source_id == WeatherSource.id).where(WeatherSource.code == sourceCode)
    if horizonDays:
        score_query = score_query.where(ScoreAggregate.horizon_days == horizonDays)
    if criterion:
        score_query = score_query.where(ScoreAggregate.criterion == criterion)
    else:
        score_query = score_query.where(ScoreAggregate.criterion.in_(["global", "temperature", "rain", "wind", "conditions"]))
    scores = db.scalars(score_query.order_by(ScoreAggregate.city_id, ScoreAggregate.horizon_days, ScoreAggregate.criterion)).all()

    trend_rows = score_timeseries(
        sourceCode=sourceCode,
        citySlug=citySlug,
        horizonDays=horizonDays,
        criterion=criterion or "global",
        periodStart=period_start,
        periodEnd=period_end,
        bucket="month",
        db=db,
    )
    comparison_rows = comparisons(
        citySlug=citySlug,
        sourceCode=sourceCode,
        horizonDays=horizonDays,
        limit=180,
        db=db,
    )

    return BenchmarkSummaryResponse(
        generatedAt=datetime.now(timezone.utc),
        periodStart=period_start,
        periodEnd=period_end,
        period={"start": period_start, "end": period_end},
        filters={"citySlug": citySlug, "sourceCode": sourceCode, "horizonDays": horizonDays, "criterion": criterion},
        cities=[city_to_response(city) for city in cities],
        stations=[station_to_response(station, station_city.get(station.id), last_observations.get(station.id)) for station in stations],
        sources=[source_to_response(source) for source in sources],
        scores=[score_to_response(score) for score in scores],
        trends=trend_rows,
        comparisons=comparison_rows,
        methodology=methodology_response(),
        overallRanking=rankings(scope="national", criterion="global", periodStart=period_start, periodEnd=period_end, db=db),
        horizonRankings=[
            {
                "horizonDays": horizon,
                "ranking": rankings(scope="national", criterion="global", horizonDays=horizon, periodStart=period_start, periodEnd=period_end, db=db),
            }
            for horizon in sorted(HORIZONS_DAYS)
        ],
        cityHighlights=city_highlights(db, period_start, period_end),
        stationWarnings=station_warnings(cities),
    )


@router.post("/jobs/collect-forecasts")
def job_collect_forecasts(payload: CollectForecastsRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    target_dates = parse_target_dates(payload.targetDate)
    return collect_forecasts_for_targets(db, target_dates=target_dates, source_codes=payload.sourceCodes or None, city_slugs=payload.citySlugs or None)


@router.post("/jobs/collect-observations")
def job_collect_observations(payload: CollectObservationsRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    dates = parse_observation_dates(payload.date)
    return collect_observations_for_dates(db, dates=dates, city_slugs=payload.citySlugs or None)


@router.post("/jobs/compute-scores")
def job_compute_scores(payload: ComputeScoresRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    dates = parse_observation_dates(payload.date)
    return compute_comparisons_for_dates(db, dates=dates)


@router.post("/jobs/daily-pipeline")
def job_daily_pipeline(db: Session = Depends(get_db)) -> dict[str, Any]:
    yesterday = paris_today() - timedelta(days=1)
    observations_result = collect_observations_for_dates(db, dates=[yesterday])
    comparisons_result = compute_comparisons_for_dates(db, dates=[yesterday])
    forecast_result = collect_forecasts_for_targets(db)
    return {"observations": observations_result, "comparisons": comparisons_result, "forecasts": forecast_result}


@router.post("/jobs/seed-demo")
def job_seed_demo(days: int = Query(default=21, ge=1, le=120), force: bool = False, db: Session = Depends(get_db)) -> dict[str, Any]:
    return seed_demo_history(db, days=days, force=force)


def city_to_response(city: City) -> CityResponse:
    station = city.reference_station
    return CityResponse(
        id=city.id,
        slug=city.slug,
        name=city.name,
        region=city.region,
        climateType=city.climate_type,
        climateTags=city.climate_tags or [],
        latitude=city.latitude,
        longitude=city.longitude,
        altitudeM=city.altitude_m,
        stationDistanceKm=city.station_distance_km,
        stationAltitudeDeltaM=city.station_altitude_delta_m,
        warnings=city.warnings or [],
        referenceStation=ReferenceStationResponse(
            id=station.id,
            code=station.code,
            name=station.name,
            network=station.network,
            distanceKm=city.station_distance_km,
            altitudeM=station.altitude_m,
            reliabilityLevel=station.reliability_level,
            availableMetrics=station.available_metrics or [],
            warnings=list(dict.fromkeys((station.warnings or []) + (city.warnings or []))),
        ),
    )


def source_to_response(source: WeatherSource) -> SourceResponse:
    return SourceResponse(
        id=source.id,
        code=source.code,
        name=source.name,
        type=source.source_type,
        sourceType=source.source_type,
        accessMode=source.access_mode,
        websiteUrl=source.website_url,
        supportsHorizons=source.supports_horizons or list(HORIZONS_DAYS),
        supportedMetrics=source.supported_metrics or [],
        active=source.active,
        legalNotes=source.legal_notes,
    )


def station_to_response(station: WeatherStation, city: Optional[City] = None, last_observation_at: Optional[datetime] = None) -> StationResponse:
    return StationResponse(
        id=station.id,
        code=station.code,
        name=station.name,
        network=station.network,
        latitude=station.latitude,
        longitude=station.longitude,
        altitudeM=station.altitude_m,
        distanceKm=city.station_distance_km if city else None,
        reliabilityLevel=station.reliability_level,
        availableMetrics=station.available_metrics or [],
        warnings=list(dict.fromkeys((station.warnings or []) + ((city.warnings or []) if city else []))),
        citySlug=city.slug if city else None,
        lastObservationAt=last_observation_at,
    )


def forecast_to_response(row: ForecastRun) -> ForecastResponse:
    return ForecastResponse(
        id=row.id,
        sourceCode=row.source.code,
        citySlug=row.city.slug,
        targetDate=row.target_date,
        horizonDays=row.horizon_days,
        collectedAt=row.collected_at,
        collectedOn=row.collected_on,
        availabilityStatus=row.availability_status,
        status=row.status,
        missingFields=row.missing_fields or [],
        rawPayload=row.raw_payload or {},
        **weather_value_dict(row),
    )


def observation_to_response(row: DailyObservation) -> ObservationResponse:
    return ObservationResponse(
        id=row.id,
        citySlug=row.city.slug,
        stationCode=row.station.code,
        targetDate=row.target_date,
        completenessStatus=row.completeness_status,
        availabilityStatus=row.availability_status,
        availableFields=row.available_fields or [],
        missingFields=row.missing_fields or [],
        validatedAt=row.validated_at,
        **weather_value_dict(row),
    )


def score_to_response(aggregate: ScoreAggregate) -> ScoreResponse:
    city_slug = aggregate.city.slug if aggregate.city else None
    source = aggregate.source
    criterion = aggregate.criterion
    missing_fields = []
    if aggregate.coverage_rate < 1:
        missing_fields.append("comparaisons partielles ou critères absents")
    return ScoreResponse(
        id=f"{source.code}-{city_slug or aggregate.region or 'national'}-{aggregate.horizon_days or 'all'}-{criterion}",
        sourceCode=source.code,
        sourceName=source.name,
        citySlug=city_slug,
        region=aggregate.region,
        horizonDays=aggregate.horizon_days or 1,
        criterion=criterion,
        periodStart=aggregate.period_start,
        periodEnd=aggregate.period_end,
        score=round(aggregate.score, 2) if aggregate.score is not None else None,
        sampleCount=aggregate.sample_count,
        coverageRate=round(aggregate.coverage_rate, 4),
        confidence=aggregate.confidence,
        computedAt=aggregate.computed_at,
        missingFields=missing_fields,
    )


def comparison_to_response(row: ForecastComparison) -> ComparisonResponse:
    forecast = row.forecast
    observation = row.observation
    status = "complete" if row.availability_status == "available" else "partial" if row.availability_status == "partial" else "not_comparable"
    return ComparisonResponse(
        id=f"{row.source.code}-{row.city.slug}-{row.horizon_days}-{row.target_date.isoformat()}",
        sourceCode=row.source.code,
        citySlug=row.city.slug,
        stationCode=row.station.code,
        targetDate=row.target_date,
        horizonDays=row.horizon_days,
        collectedAt=forecast.collected_at,
        observedAt=observation.validated_at,
        availabilityStatus=row.availability_status,
        status=status,
        globalScore=row.global_score,
        temperatureScore=row.temperature_score,
        rainScore=row.rain_score,
        windScore=row.wind_score,
        conditionsScore=row.conditions_score,
        conditionForecast=forecast.condition_code,
        conditionObserved=observation.condition_code,
        tempMinForecastC=forecast.temp_min_c,
        tempMinObservedC=observation.temp_min_c,
        tempMaxForecastC=forecast.temp_max_c,
        tempMaxObservedC=observation.temp_max_c,
        rainForecastMm=forecast.precipitation_mm,
        rainObservedMm=observation.precipitation_mm,
        rainProbabilityPct=forecast.precipitation_probability_pct,
        windForecastKmh=forecast.wind_speed_kmh,
        windObservedKmh=observation.wind_speed_kmh,
        missingFields=row.missing_fields or [],
        summary=comparison_summary(row),
    )


def weather_value_dict(row: Any) -> dict[str, Any]:
    return {
        "temp_min_c": row.temp_min_c,
        "temp_max_c": row.temp_max_c,
        "temp_mean_c": row.temp_mean_c,
        "feels_like_c": row.feels_like_c,
        "precipitation_expected": row.precipitation_expected,
        "precipitation_mm": row.precipitation_mm,
        "precipitation_probability_pct": row.precipitation_probability_pct,
        "wind_speed_kmh": row.wind_speed_kmh,
        "wind_gust_kmh": row.wind_gust_kmh,
        "wind_direction_deg": row.wind_direction_deg,
        "condition_code": row.condition_code,
        "humidity_pct": row.humidity_pct,
        "pressure_hpa": row.pressure_hpa,
        "visibility_km": row.visibility_km,
        "uv_index": row.uv_index,
        "cloud_cover_pct": row.cloud_cover_pct,
    }


def methodology_response() -> MethodologyResponse:
    return MethodologyResponse(
        version="v1.0",
        civilDayTimezone="Europe/Paris, journée civile 00:00–23:59",
        horizons=list(HORIZONS_DAYS),
        weights=[
            {"criterion": "temperature", "weight": GLOBAL_WEIGHTS["temperature"], "description": "Écart absolu sur températures min/max/moyenne/ressentie."},
            {"criterion": "rain", "weight": GLOBAL_WEIGHTS["rain"], "description": "Occurrence pluie/non-pluie, quantité en mm et probabilité si disponible."},
            {"criterion": "wind", "weight": GLOBAL_WEIGHTS["wind"], "description": "Écart sur vent moyen, rafales et direction si mesurée."},
            {"criterion": "conditions", "weight": GLOBAL_WEIGHTS["conditions"], "description": "Pictogrammes harmonisés vers catégories communes."},
        ],
        scoreScale="0 à 100 : 100 = prévision très proche de l’observation validée ; null = non calculable.",
        missingDataRules=[
            "Une prévision absente n’est pas traitée comme une prévision fausse : elle réduit la couverture et la confiance.",
            "Une observation absente ou non mesurée par la station exclut le critère du score.",
            "Chaque score affiche sampleCount, coverageRate, confidence et missingFields.",
        ],
        stationSelectionRules=[
            "Station météo officielle la plus proche comme référence fixe de chaque ville.",
            "Avertissement si la station est éloignée, d’altitude différente ou incomplète.",
            "Observations collectées après la fin de la journée civile, idéalement à J+1.",
        ],
        limitations=[
            "La pluie est très locale et peut différer de la station officielle la plus proche.",
            "Les pictogrammes restent subjectifs malgré l’harmonisation.",
            "Les horizons J-15/J-10 sont naturellement moins fiables que J-1/J-3.",
            "Certaines sources nécessitent une API/licence ; les collecteurs démo ne remplacent pas un accès production autorisé.",
        ],
        generatedFrom="Plan benchmark météo React TypeScript / Python",
    )


def resolve_period(db: Session, period_start: Optional[date], period_end: Optional[date]) -> tuple[Optional[date], Optional[date]]:
    if period_start and period_end:
        return period_start, period_end
    latest = db.execute(select(func.max(ScoreAggregate.period_start), func.max(ScoreAggregate.period_end))).one()
    latest_start, latest_end = latest
    if latest_start and latest_end:
        return period_start or latest_start, period_end or latest_end
    row = db.execute(select(func.min(ForecastComparison.target_date), func.max(ForecastComparison.target_date))).one()
    return period_start or row[0], period_end or row[1]


def ranking_row(rank: int, aggregate: ScoreAggregate) -> dict[str, Any]:
    source = aggregate.source
    breakdown = {}
    return {
        "rank": rank,
        "sourceCode": source.code,
        "sourceName": source.name,
        "score": round(aggregate.score, 2) if aggregate.score is not None else None,
        "confidence": aggregate.confidence,
        "confidenceScore": confidence_numeric(aggregate.confidence, aggregate.coverage_rate, aggregate.sample_count),
        "sampleCount": aggregate.sample_count,
        "coverageRate": round(aggregate.coverage_rate, 4),
        "horizonDays": aggregate.horizon_days,
        "criterion": aggregate.criterion,
        "citySlug": aggregate.city.slug if aggregate.city else None,
        "region": aggregate.region,
        "breakdown": breakdown,
    }


def bucket_start(value: date, bucket: str) -> date:
    if bucket == "day":
        return value
    if bucket == "week":
        return value - timedelta(days=value.weekday())
    return date(value.year, value.month, 1)


def comparison_criterion_value(row: ForecastComparison, criterion: str) -> Optional[float]:
    return {
        "global": row.global_score,
        "temperature": row.temperature_score,
        "rain": row.rain_score,
        "wind": row.wind_score,
        "conditions": row.conditions_score,
        "humidity": row.humidity_score,
        "pressure": row.pressure_score,
    }.get(criterion)


def comparison_summary(row: ForecastComparison) -> str:
    if row.global_score is None:
        return "Comparaison indisponible faute de donnée comparable."
    if row.global_score >= 82:
        return "Prévision proche de la station officielle."
    if row.global_score >= 65:
        return "Écarts modérés ; comparaison à lire avec les informations de couverture."
    return "Écart significatif sur au moins un critère météo."


def city_highlights(db: Session, period_start: date, period_end: date) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(ScoreAggregate)
        .options(joinedload(ScoreAggregate.source), joinedload(ScoreAggregate.city))
        .where(
            ScoreAggregate.period_start == period_start,
            ScoreAggregate.period_end == period_end,
            ScoreAggregate.city_id.is_not(None),
            ScoreAggregate.horizon_days == 1,
            ScoreAggregate.criterion == "global",
        )
        .order_by(ScoreAggregate.score.desc().nullslast())
        .limit(8)
    ).all()
    return [
        {
            "citySlug": row.city.slug if row.city else None,
            "cityName": row.city.name if row.city else None,
            "sourceCode": row.source.code,
            "sourceName": row.source.name,
            "score": row.score,
            "confidence": row.confidence,
            "coverageRate": row.coverage_rate,
        }
        for row in rows
    ]


def station_warnings(cities: list[City]) -> list[dict[str, Any]]:
    result = []
    for city in cities:
        warnings = list(dict.fromkeys((city.reference_station.warnings or []) + (city.warnings or [])))
        if warnings:
            result.append(
                {
                    "citySlug": city.slug,
                    "cityName": city.name,
                    "stationCode": city.reference_station.code,
                    "stationName": city.reference_station.name,
                    "distanceKm": city.station_distance_km,
                    "altitudeDeltaM": city.station_altitude_delta_m,
                    "warnings": warnings,
                }
            )
    return result


def parse_target_dates(value: Optional[str]) -> Optional[list[date]]:
    if value is None or value == "auto":
        return None
    return [date.fromisoformat(value)]


def parse_observation_dates(value: Optional[str]) -> list[date]:
    if value is None or value == "yesterday":
        return [paris_today() - timedelta(days=1)]
    if value == "today":
        return [paris_today()]
    return [date.fromisoformat(value)]
