from __future__ import annotations

import hashlib
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import HORIZONS_DAYS
from app.core.time import paris_today
from app.data.reference_data import AVAILABLE_STATION_METRICS, CITY_REFERENCE, SOURCE_PROFILES, SOURCE_REFERENCE, STATION_REFERENCE
from app.db.models import City, DailyObservation, ForecastComparison, ForecastRun, ScoreAggregate, WeatherSource, WeatherStation, utcnow
from app.services.normalization import angular_delta_deg, normalize_condition, safe_round
from app.services.scoring import compare_forecast_to_observation, confidence_label

CONDITIONS = ["sunny", "partly_cloudy", "cloudy", "fog", "rain", "storm", "snow", "mixed"]
WEATHER_VALUE_FIELDS = [
    "temp_min_c",
    "temp_max_c",
    "temp_mean_c",
    "feels_like_c",
    "precipitation_expected",
    "precipitation_mm",
    "precipitation_probability_pct",
    "wind_speed_kmh",
    "wind_gust_kmh",
    "wind_direction_deg",
    "condition_code",
    "humidity_pct",
    "pressure_hpa",
    "visibility_km",
    "uv_index",
    "cloud_cover_pct",
]


def deterministic_noise(*tokens: object, scale: float = 1.0) -> float:
    key = "|".join(str(token) for token in tokens)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    integer = int(digest[:12], 16)
    normalized = (integer / float(0xFFFFFFFFFFFF)) * 2 - 1
    return normalized * scale


def _round(value: Optional[float], digits: int = 2) -> Optional[float]:
    return safe_round(value, digits)


def upsert_reference_data(db: Session) -> None:
    """Seed/update weather sources, official stations and city-to-station mapping."""

    for source_data in SOURCE_REFERENCE:
        source = db.scalar(select(WeatherSource).where(WeatherSource.code == source_data["code"]))
        if source is None:
            source = WeatherSource(code=source_data["code"], name=source_data["name"])
            db.add(source)
        source.name = source_data["name"]
        source.source_type = source_data["source_type"]
        source.access_mode = source_data["access_mode"]
        source.website_url = source_data["website_url"]
        source.supports_horizons = source_data["supports_horizons"]
        source.supported_metrics = source_data["supported_metrics"]
        source.legal_notes = source_data["legal_notes"]
        source.active = bool(source_data["active"])

    station_by_code: dict[str, WeatherStation] = {}
    for station_data in STATION_REFERENCE:
        station = db.scalar(select(WeatherStation).where(WeatherStation.code == station_data["code"]))
        if station is None:
            station = WeatherStation(code=station_data["code"], name=station_data["name"], latitude=station_data["latitude"], longitude=station_data["longitude"])
            db.add(station)
        station.name = station_data["name"]
        station.network = station_data["network"]
        station.latitude = station_data["latitude"]
        station.longitude = station_data["longitude"]
        station.altitude_m = station_data["altitude_m"]
        station.reliability_level = station_data["reliability_level"]
        station.available_metrics = AVAILABLE_STATION_METRICS
        station.warnings = station_data.get("warnings", [])
        station.metadata_json = {
            "source": "reference-v1",
            "distance_to_city_km": None,
            "official": True,
        }
        station_by_code[station.code] = station

    db.flush()
    station_by_code = {station.code: station for station in db.scalars(select(WeatherStation)).all()}
    for city_data in CITY_REFERENCE:
        station = station_by_code[city_data["station_code"]]
        city = db.scalar(select(City).where(City.slug == city_data["slug"]))
        if city is None:
            city = City(
                slug=city_data["slug"],
                name=city_data["name"],
                region=city_data["region"],
                latitude=city_data["latitude"],
                longitude=city_data["longitude"],
                reference_station_id=station.id,
            )
            db.add(city)
        city.name = city_data["name"]
        city.region = city_data["region"]
        city.country = city_data["country"]
        city.climate_type = city_data["climate_type"]
        city.climate_tags = city_data["climate_tags"]
        city.latitude = city_data["latitude"]
        city.longitude = city_data["longitude"]
        city.altitude_m = city_data["altitude_m"]
        city.reference_station_id = station.id
        city.station_distance_km = city_data["station_distance_km"]
        city.station_altitude_delta_m = city_data["station_altitude_delta_m"]
        city.warnings = city_data.get("warnings", [])

    db.commit()


def generate_observation_values(city: City, target_date: date) -> dict[str, Any]:
    day_of_year = target_date.timetuple().tm_yday
    latitude_factor = (city.latitude - 43.0) * 0.45
    altitude_factor = (city.altitude_m or 0) / 180.0
    seasonal = 10.5 + 8.5 * __import__("math").sin((day_of_year - 82) * 2 * __import__("math").pi / 365)
    coastal_boost = 1.0 if any(tag in city.climate_tags for tag in ["côte", "île", "méditerranéen"]) else 0.0
    base = seasonal - latitude_factor - altitude_factor + coastal_boost + deterministic_noise(city.slug, target_date, "temp", scale=1.3)
    temp_min = base - 3.7 + deterministic_noise(city.slug, target_date, "min", scale=1.0)
    temp_max = base + 4.5 + deterministic_noise(city.slug, target_date, "max", scale=1.3)
    temp_mean = (temp_min + temp_max) / 2

    wet_bias = 0.0
    if city.slug in {"brest", "lille", "nantes"}:
        wet_bias += 2.1
    if city.slug in {"marseille", "nice", "ajaccio"}:
        wet_bias -= 1.2
    if city.slug == "grenoble":
        wet_bias += 0.8
    rain_seed = deterministic_noise(city.slug, target_date, "rain", scale=5.0) + wet_bias
    precipitation_mm = max(0.0, rain_seed)
    if precipitation_mm < 0.35:
        precipitation_mm = 0.0
    precipitation_expected = precipitation_mm >= 0.2

    wind_base = 12 + abs(deterministic_noise(city.slug, target_date, "wind", scale=9.0))
    if city.slug in {"brest", "marseille", "nice", "ajaccio"}:
        wind_base += 6
    wind_gust = wind_base + 8 + abs(deterministic_noise(city.slug, target_date, "gust", scale=11.0))
    wind_direction = int((180 + deterministic_noise(city.slug, target_date, "dir", scale=175)) % 360)

    if precipitation_mm >= 10:
        condition = "storm" if deterministic_noise(city.slug, target_date, "storm", scale=1.0) > 0.45 else "rain"
    elif precipitation_mm >= 0.2:
        condition = "rain"
    elif deterministic_noise(city.slug, target_date, "fog", scale=1.0) > 0.78:
        condition = "fog"
    elif deterministic_noise(city.slug, target_date, "cloud", scale=1.0) > 0.25:
        condition = "cloudy"
    elif deterministic_noise(city.slug, target_date, "partly", scale=1.0) > -0.15:
        condition = "partly_cloudy"
    else:
        condition = "sunny"

    humidity = max(35.0, min(100.0, 64 + precipitation_mm * 2.3 + deterministic_noise(city.slug, target_date, "humidity", scale=13)))
    pressure = 1014 + deterministic_noise(city.slug, target_date, "pressure", scale=14) - precipitation_mm * 0.35
    visibility = max(1.0, min(40.0, 24 - precipitation_mm * 0.8 + deterministic_noise(city.slug, target_date, "visibility", scale=5)))
    uv = max(0.0, min(10.0, 4.2 + __import__("math").sin((day_of_year - 95) * 2 * __import__("math").pi / 365) * 3.2 + deterministic_noise(city.slug, target_date, "uv", scale=0.8)))
    cloud_cover = max(0.0, min(100.0, 30 + precipitation_mm * 6 + deterministic_noise(city.slug, target_date, "cloud-cover", scale=27)))

    return {
        "temp_min_c": _round(temp_min),
        "temp_max_c": _round(temp_max),
        "temp_mean_c": _round(temp_mean),
        "feels_like_c": _round(temp_mean - max(0, wind_base - 20) * 0.04),
        "precipitation_expected": precipitation_expected,
        "precipitation_mm": _round(precipitation_mm),
        "precipitation_probability_pct": None,
        "wind_speed_kmh": _round(wind_base),
        "wind_gust_kmh": _round(wind_gust),
        "wind_direction_deg": _round(wind_direction, 0),
        "condition_code": condition,
        "humidity_pct": _round(humidity),
        "pressure_hpa": _round(pressure),
        "visibility_km": _round(visibility),
        "uv_index": _round(uv),
        "cloud_cover_pct": _round(cloud_cover),
    }


def generate_forecast_values(source: WeatherSource, city: City, target_date: date, horizon_days: int, observation_values: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    profile = SOURCE_PROFILES.get(source.code, SOURCE_PROFILES["openmeteo"])
    observed = observation_values or generate_observation_values(city, target_date)
    horizon_factor = 1 + horizon_days / 6.5
    city_factor = 1.0
    if city.slug in {"brest", "grenoble", "marseille", "nice", "ajaccio"}:
        city_factor += 0.18

    temp_error = profile.temp_error * horizon_factor * city_factor
    min_forecast = float(observed["temp_min_c"]) + profile.bias_c + deterministic_noise(source.code, city.slug, target_date, horizon_days, "tmin", scale=temp_error)
    max_forecast = float(observed["temp_max_c"]) + profile.bias_c + deterministic_noise(source.code, city.slug, target_date, horizon_days, "tmax", scale=temp_error * 1.15)
    mean_forecast = (min_forecast + max_forecast) / 2 + deterministic_noise(source.code, city.slug, target_date, horizon_days, "tmean", scale=temp_error * 0.35)

    rain_error = profile.rain_error * horizon_factor * city_factor
    observed_rain = float(observed["precipitation_mm"] or 0)
    rain_forecast = max(0.0, observed_rain + deterministic_noise(source.code, city.slug, target_date, horizon_days, "rain", scale=rain_error * 2.2))
    probability = max(3.0, min(97.0, 22 + rain_forecast * 12 + horizon_days * 1.5 + deterministic_noise(source.code, city.slug, target_date, horizon_days, "pop", scale=18)))
    rain_expected = rain_forecast >= 0.2 or probability >= 45

    wind_error = profile.wind_error * horizon_factor * city_factor
    wind_speed = max(0.0, float(observed["wind_speed_kmh"] or 0) + deterministic_noise(source.code, city.slug, target_date, horizon_days, "wind", scale=wind_error * 4.8))
    wind_gust = max(wind_speed, float(observed["wind_gust_kmh"] or wind_speed) + deterministic_noise(source.code, city.slug, target_date, horizon_days, "gust", scale=wind_error * 7.0))
    wind_direction = (float(observed["wind_direction_deg"] or 0) + deterministic_noise(source.code, city.slug, target_date, horizon_days, "dir", scale=30 * horizon_factor)) % 360

    condition_observed = normalize_condition(observed.get("condition_code"))
    condition = condition_observed
    if deterministic_noise(source.code, city.slug, target_date, horizon_days, "condition-miss", scale=1.0) < -(0.35 / profile.condition_error) + horizon_days / 22:
        condition_index = CONDITIONS.index(condition_observed) if condition_observed in CONDITIONS else 0
        shift = 1 if deterministic_noise(source.code, city.slug, target_date, "condition-shift", scale=1.0) > 0 else -1
        condition = CONDITIONS[(condition_index + shift) % len(CONDITIONS)]

    values = {
        "temp_min_c": _round(min_forecast),
        "temp_max_c": _round(max_forecast),
        "temp_mean_c": _round(mean_forecast),
        "feels_like_c": _round(mean_forecast - max(0, wind_speed - 20) * 0.04),
        "precipitation_expected": bool(rain_expected),
        "precipitation_mm": _round(rain_forecast),
        "precipitation_probability_pct": _round(probability),
        "wind_speed_kmh": _round(wind_speed),
        "wind_gust_kmh": _round(wind_gust),
        "wind_direction_deg": _round(wind_direction, 0),
        "condition_code": condition,
        "humidity_pct": _round(max(30.0, min(100.0, float(observed["humidity_pct"] or 70) + deterministic_noise(source.code, city.slug, target_date, horizon_days, "humidity", scale=9)))) if "humidity" in source.supported_metrics else None,
        "pressure_hpa": _round(float(observed["pressure_hpa"] or 1014) + deterministic_noise(source.code, city.slug, target_date, horizon_days, "pressure", scale=6)) if "pressure" in source.supported_metrics else None,
        "visibility_km": None,
        "uv_index": None,
        "cloud_cover_pct": _round(max(0.0, min(100.0, float(observed["cloud_cover_pct"] or 40) + deterministic_noise(source.code, city.slug, target_date, horizon_days, "cloud", scale=15)))) if "cloud_cover" in source.supported_metrics else None,
    }

    return values


def _set_weather_values(entity: Any, values: dict[str, Any]) -> None:
    for field in WEATHER_VALUE_FIELDS:
        setattr(entity, field, values.get(field))


def _available_fields(values: dict[str, Any]) -> list[str]:
    return sorted([field for field in WEATHER_VALUE_FIELDS if values.get(field) is not None])


def _missing_fields(values: dict[str, Any]) -> list[str]:
    core_expected = [
        "temp_min_c",
        "temp_max_c",
        "precipitation_expected",
        "precipitation_mm",
        "wind_speed_kmh",
        "condition_code",
    ]
    return sorted([field for field in core_expected if values.get(field) is None])


def upsert_observation(db: Session, city: City, target_date: date, values: Optional[dict[str, Any]] = None) -> DailyObservation:
    values = values or generate_observation_values(city, target_date)
    observation = db.scalar(
        select(DailyObservation).where(
            DailyObservation.city_id == city.id,
            DailyObservation.station_id == city.reference_station_id,
            DailyObservation.target_date == target_date,
        )
    )
    if observation is None:
        observation = DailyObservation(city_id=city.id, station_id=city.reference_station_id, target_date=target_date)
        db.add(observation)
    _set_weather_values(observation, values)
    observation.completeness_status = "available"
    observation.availability_status = "available"
    observation.available_fields = _available_fields(values)
    observation.missing_fields = _missing_fields(values)
    observation.raw_payload = {"collector": "deterministic-demo-observation", "values": values}
    observation.validated_at = datetime.combine(target_date + timedelta(days=1), time(2, 0), tzinfo=timezone.utc)
    return observation


def upsert_forecast(db: Session, source: WeatherSource, city: City, target_date: date, horizon_days: int, observation_values: Optional[dict[str, Any]] = None) -> ForecastRun:
    values = generate_forecast_values(source, city, target_date, horizon_days, observation_values)
    collected_on = target_date - timedelta(days=horizon_days)
    collected_at = datetime.combine(collected_on, time(5, 0), tzinfo=timezone.utc)
    forecast = db.scalar(
        select(ForecastRun).where(
            ForecastRun.source_id == source.id,
            ForecastRun.city_id == city.id,
            ForecastRun.target_date == target_date,
            ForecastRun.horizon_days == horizon_days,
            ForecastRun.collected_on == collected_on,
        )
    )
    if forecast is None:
        forecast = ForecastRun(
            source_id=source.id,
            city_id=city.id,
            target_date=target_date,
            horizon_days=horizon_days,
            collected_on=collected_on,
        )
        db.add(forecast)
    _set_weather_values(forecast, values)
    missing = _missing_fields(values)
    forecast.collected_at = collected_at
    forecast.status = "available" if not missing else "partial"
    forecast.availability_status = forecast.status
    forecast.missing_fields = missing
    forecast.raw_payload = {"collector": "deterministic-demo-forecast", "source": source.code, "values": values}
    return forecast


def upsert_comparison(db: Session, forecast: ForecastRun, observation: DailyObservation) -> ForecastComparison:
    result = compare_forecast_to_observation(forecast, observation)
    comparison = db.scalar(
        select(ForecastComparison).where(
            ForecastComparison.forecast_run_id == forecast.id,
            ForecastComparison.observation_id == observation.id,
        )
    )
    if comparison is None:
        comparison = ForecastComparison(
            forecast_run_id=forecast.id,
            observation_id=observation.id,
            source_id=forecast.source_id,
            city_id=forecast.city_id,
            station_id=observation.station_id,
            target_date=forecast.target_date,
            horizon_days=forecast.horizon_days,
        )
        db.add(comparison)
    comparison.source_id = forecast.source_id
    comparison.city_id = forecast.city_id
    comparison.station_id = observation.station_id
    comparison.target_date = forecast.target_date
    comparison.horizon_days = forecast.horizon_days
    comparison.temp_min_error_c = _abs_error(forecast.temp_min_c, observation.temp_min_c)
    comparison.temp_max_error_c = _abs_error(forecast.temp_max_c, observation.temp_max_c)
    comparison.temp_mean_error_c = _abs_error(forecast.temp_mean_c, observation.temp_mean_c)
    comparison.feels_like_error_c = _abs_error(forecast.feels_like_c, observation.feels_like_c)
    comparison.precipitation_error_mm = _abs_error(forecast.precipitation_mm, observation.precipitation_mm)
    comparison.precipitation_event_correct = _event_correct(forecast.precipitation_expected, forecast.precipitation_mm, observation.precipitation_mm)
    comparison.wind_speed_error_kmh = _abs_error(forecast.wind_speed_kmh, observation.wind_speed_kmh)
    comparison.wind_gust_error_kmh = _abs_error(forecast.wind_gust_kmh, observation.wind_gust_kmh)
    comparison.wind_direction_error_deg = angular_delta_deg(forecast.wind_direction_deg, observation.wind_direction_deg)
    comparison.condition_match_score = result.criterion_scores.get("conditions")
    comparison.temperature_score = result.criterion_scores.get("temperature")
    comparison.rain_score = result.criterion_scores.get("rain")
    comparison.wind_score = result.criterion_scores.get("wind")
    comparison.conditions_score = result.criterion_scores.get("conditions")
    comparison.humidity_score = result.criterion_scores.get("humidity")
    comparison.pressure_score = result.criterion_scores.get("pressure")
    comparison.visibility_score = result.criterion_scores.get("visibility")
    comparison.uv_score = result.criterion_scores.get("uv")
    comparison.cloud_cover_score = result.criterion_scores.get("cloud_cover")
    comparison.global_score = result.global_score
    comparison.criterion_scores = result.criterion_scores
    comparison.coverage_rate = result.coverage_rate
    comparison.availability_status = result.availability_status
    comparison.missing_fields = result.missing_fields
    comparison.computed_at = utcnow()
    return comparison


def _abs_error(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None:
        return None
    return _round(abs(float(a) - float(b)))


def _event_correct(f_expected: Optional[bool], f_amount: Optional[float], o_amount: Optional[float]) -> Optional[bool]:
    if o_amount is None or (f_expected is None and f_amount is None):
        return None
    predicted = bool(f_expected) if f_expected is not None else float(f_amount or 0) >= 0.2
    observed = float(o_amount) >= 0.2
    return predicted == observed


def seed_demo_history(db: Session, days: int = 21, end_date: Optional[date] = None, force: bool = False) -> dict[str, int]:
    """Generate deterministic historical forecasts, official observations and scores."""

    existing = db.scalar(select(func.count(ForecastRun.id))) or 0
    if existing and not force:
        return {"skipped": int(existing)}

    upsert_reference_data(db)
    end_date = end_date or (paris_today() - timedelta(days=1))
    start_date = end_date - timedelta(days=days - 1)
    cities = db.scalars(select(City).order_by(City.slug)).all()
    sources = db.scalars(select(WeatherSource).where(WeatherSource.active.is_(True)).order_by(WeatherSource.code)).all()

    observations_count = 0
    forecasts_count = 0
    comparisons_count = 0
    for day_offset in range(days):
        target_date = start_date + timedelta(days=day_offset)
        for city in cities:
            observed_values = generate_observation_values(city, target_date)
            observation = upsert_observation(db, city, target_date, observed_values)
            observations_count += 1
            db.flush()
            for source in sources:
                for horizon_days in HORIZONS_DAYS:
                    forecast = upsert_forecast(db, source, city, target_date, horizon_days, observed_values)
                    forecasts_count += 1
                    db.flush()
                    upsert_comparison(db, forecast, observation)
                    comparisons_count += 1
    db.commit()
    compute_score_aggregates(db, period_start=start_date, period_end=end_date)
    return {"observations": observations_count, "forecasts": forecasts_count, "comparisons": comparisons_count, "period_start": start_date.isoformat(), "period_end": end_date.isoformat()}


def collect_forecasts_for_targets(db: Session, target_dates: Optional[list[date]] = None, source_codes: Optional[list[str]] = None, city_slugs: Optional[list[str]] = None) -> dict[str, Any]:
    upsert_reference_data(db)
    if target_dates is None:
        today = paris_today()
        target_dates = [today + timedelta(days=horizon) for horizon in HORIZONS_DAYS]
    sources_query = select(WeatherSource).where(WeatherSource.active.is_(True))
    if source_codes:
        sources_query = sources_query.where(WeatherSource.code.in_(source_codes))
    cities_query = select(City)
    if city_slugs:
        cities_query = cities_query.where(City.slug.in_(city_slugs))
    sources = db.scalars(sources_query.order_by(WeatherSource.code)).all()
    cities = db.scalars(cities_query.order_by(City.slug)).all()
    count = 0
    for target_date in target_dates:
        for city in cities:
            synthetic_reference = generate_observation_values(city, target_date)
            for source in sources:
                horizon = (target_date - paris_today()).days
                horizons = [horizon] if horizon in HORIZONS_DAYS else list(HORIZONS_DAYS)
                for horizon_days in horizons:
                    upsert_forecast(db, source, city, target_date, horizon_days, synthetic_reference)
                    count += 1
    db.commit()
    return {"forecasts": count, "targetDates": [item.isoformat() for item in target_dates], "sources": [source.code for source in sources], "cities": [city.slug for city in cities]}


def collect_observations_for_dates(db: Session, dates: list[date], city_slugs: Optional[list[str]] = None) -> dict[str, Any]:
    upsert_reference_data(db)
    cities_query = select(City)
    if city_slugs:
        cities_query = cities_query.where(City.slug.in_(city_slugs))
    cities = db.scalars(cities_query.order_by(City.slug)).all()
    count = 0
    for target_date in dates:
        for city in cities:
            upsert_observation(db, city, target_date)
            count += 1
    db.commit()
    return {"observations": count, "dates": [item.isoformat() for item in dates], "cities": [city.slug for city in cities]}


def compute_comparisons_for_dates(db: Session, dates: Optional[list[date]] = None) -> dict[str, Any]:
    observations_by_key = {
        (observation.city_id, observation.target_date): observation
        for observation in db.scalars(select(DailyObservation)).all()
    }
    query = select(ForecastRun)
    if dates:
        query = query.where(ForecastRun.target_date.in_(dates))
    forecasts = db.scalars(query).all()
    count = 0
    for forecast in forecasts:
        observation = observations_by_key.get((forecast.city_id, forecast.target_date))
        if observation is None:
            continue
        upsert_comparison(db, forecast, observation)
        count += 1
    db.commit()
    period_start = min(dates) if dates else db.scalar(select(func.min(ForecastComparison.target_date)))
    period_end = max(dates) if dates else db.scalar(select(func.max(ForecastComparison.target_date)))
    if period_start and period_end:
        compute_score_aggregates(db, period_start=period_start, period_end=period_end)
    return {"comparisons": count, "dates": [item.isoformat() for item in dates or []]}


def compute_score_aggregates(db: Session, period_start: date, period_end: date) -> dict[str, int]:
    db.query(ScoreAggregate).filter(ScoreAggregate.period_start == period_start, ScoreAggregate.period_end == period_end).delete(synchronize_session=False)
    comparisons = db.scalars(
        select(ForecastComparison).where(
            ForecastComparison.target_date >= period_start,
            ForecastComparison.target_date <= period_end,
        )
    ).all()
    if not comparisons:
        db.commit()
        return {"aggregates": 0}

    created = 0
    dimensions: dict[tuple[int, Optional[int], Optional[str], Optional[int], str], list[ForecastComparison]] = {}
    for comparison in comparisons:
        city_region = comparison.city.region if comparison.city else None
        for criterion in ["global", "temperature", "rain", "wind", "conditions"]:
            for key in [
                (comparison.source_id, comparison.city_id, None, comparison.horizon_days, criterion),
                (comparison.source_id, None, None, comparison.horizon_days, criterion),
                (comparison.source_id, None, city_region, comparison.horizon_days, criterion),
                (comparison.source_id, comparison.city_id, None, None, criterion),
                (comparison.source_id, None, None, None, criterion),
            ]:
                dimensions.setdefault(key, []).append(comparison)

    for (source_id, city_id, region, horizon_days, criterion), rows in dimensions.items():
        values = [_criterion_value(row, criterion) for row in rows]
        scored_values = [value for value in values if value is not None]
        sample_count = len(scored_values)
        expected_count = len(rows)
        coverage_rate = round(sample_count / expected_count, 4) if expected_count else 0.0
        score = round(sum(scored_values) / sample_count, 2) if sample_count else None
        aggregate = ScoreAggregate(
            source_id=source_id,
            city_id=city_id,
            region=region,
            horizon_days=horizon_days,
            criterion=criterion,
            period_start=period_start,
            period_end=period_end,
            score=score,
            sample_count=sample_count,
            coverage_rate=coverage_rate,
            confidence=confidence_label(sample_count, coverage_rate),
            computed_at=utcnow(),
        )
        db.add(aggregate)
        created += 1
    db.commit()
    return {"aggregates": created}


def _criterion_value(comparison: ForecastComparison, criterion: str) -> Optional[float]:
    return {
        "global": comparison.global_score,
        "temperature": comparison.temperature_score,
        "rain": comparison.rain_score,
        "wind": comparison.wind_score,
        "conditions": comparison.conditions_score,
        "humidity": comparison.humidity_score,
        "pressure": comparison.pressure_score,
    }.get(criterion)
