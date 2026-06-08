from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import HORIZONS_DAYS


class ReferenceStationResponse(BaseModel):
    id: int
    code: str
    name: str
    network: str
    distanceKm: Optional[float] = None
    altitudeM: Optional[float] = None
    reliabilityLevel: str
    availableMetrics: list[str]
    warnings: list[str] = Field(default_factory=list)


class CityResponse(BaseModel):
    id: int
    slug: str
    name: str
    region: str
    climateType: str
    climateTags: list[str] = Field(default_factory=list)
    latitude: float
    longitude: float
    altitudeM: Optional[float] = None
    stationDistanceKm: Optional[float] = None
    stationAltitudeDeltaM: Optional[float] = None
    warnings: list[str] = Field(default_factory=list)
    referenceStation: ReferenceStationResponse


class SourceResponse(BaseModel):
    id: int
    code: str
    name: str
    type: str
    sourceType: str
    accessMode: str
    websiteUrl: Optional[str] = None
    supportsHorizons: list[int] = Field(default_factory=lambda: list(HORIZONS_DAYS))
    supportedMetrics: list[str] = Field(default_factory=list)
    active: bool
    legalNotes: str


class StationResponse(BaseModel):
    id: int
    code: str
    name: str
    network: str
    latitude: float
    longitude: float
    altitudeM: Optional[float] = None
    distanceKm: Optional[float] = None
    reliabilityLevel: str
    availableMetrics: list[str]
    warnings: list[str] = Field(default_factory=list)
    citySlug: Optional[str] = None
    lastObservationAt: Optional[datetime] = None


class WeatherValues(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    temp_min_c: Optional[float] = None
    temp_max_c: Optional[float] = None
    temp_mean_c: Optional[float] = None
    feels_like_c: Optional[float] = None
    precipitation_expected: Optional[bool] = None
    precipitation_mm: Optional[float] = None
    precipitation_probability_pct: Optional[float] = None
    wind_speed_kmh: Optional[float] = None
    wind_gust_kmh: Optional[float] = None
    wind_direction_deg: Optional[float] = None
    condition_code: Optional[str] = None
    humidity_pct: Optional[float] = None
    pressure_hpa: Optional[float] = None
    visibility_km: Optional[float] = None
    uv_index: Optional[float] = None
    cloud_cover_pct: Optional[float] = None


class ForecastResponse(WeatherValues):
    id: int
    sourceCode: str
    citySlug: str
    targetDate: date
    horizonDays: int
    collectedAt: datetime
    collectedOn: date
    availabilityStatus: str
    status: str
    missingFields: list[str] = Field(default_factory=list)
    rawPayload: dict[str, Any] = Field(default_factory=dict)


class ObservationResponse(WeatherValues):
    id: int
    citySlug: str
    stationCode: str
    targetDate: date
    completenessStatus: str
    availabilityStatus: str
    availableFields: list[str] = Field(default_factory=list)
    missingFields: list[str] = Field(default_factory=list)
    validatedAt: datetime


class ScoreResponse(BaseModel):
    id: str
    sourceCode: str
    sourceName: str
    citySlug: Optional[str] = None
    region: Optional[str] = None
    horizonDays: int
    criterion: str
    periodStart: date
    periodEnd: date
    score: Optional[float] = None
    sampleCount: int
    coverageRate: float
    confidence: str
    computedAt: datetime
    missingFields: list[str] = Field(default_factory=list)
    temperatureMaeC: Optional[float] = None
    tempMinMaeC: Optional[float] = None
    tempMaxMaeC: Optional[float] = None
    rainOccurrenceAccuracyPct: Optional[float] = None
    rainVolumeMaeMm: Optional[float] = None
    windSpeedMaeKmh: Optional[float] = None
    gustMaeKmh: Optional[float] = None
    conditionAccuracyPct: Optional[float] = None


class ComparisonResponse(BaseModel):
    id: str
    sourceCode: str
    citySlug: str
    stationCode: str
    targetDate: date
    horizonDays: int
    collectedAt: datetime
    observedAt: datetime
    availabilityStatus: str
    status: str
    globalScore: Optional[float] = None
    temperatureScore: Optional[float] = None
    rainScore: Optional[float] = None
    windScore: Optional[float] = None
    conditionsScore: Optional[float] = None
    conditionForecast: Optional[str] = None
    conditionObserved: Optional[str] = None
    tempMinForecastC: Optional[float] = None
    tempMinObservedC: Optional[float] = None
    tempMaxForecastC: Optional[float] = None
    tempMaxObservedC: Optional[float] = None
    rainForecastMm: Optional[float] = None
    rainObservedMm: Optional[float] = None
    rainProbabilityPct: Optional[float] = None
    windForecastKmh: Optional[float] = None
    windObservedKmh: Optional[float] = None
    missingFields: list[str] = Field(default_factory=list)
    summary: str


class MethodologyResponse(BaseModel):
    version: str = "v1.0"
    civilDayTimezone: str
    horizons: list[int]
    weights: list[dict[str, Any]]
    scoreScale: str
    missingDataRules: list[str]
    stationSelectionRules: list[str]
    limitations: list[str]
    generatedFrom: str


class BenchmarkSummaryResponse(BaseModel):
    generatedAt: datetime
    periodStart: date
    periodEnd: date
    period: dict[str, date]
    filters: dict[str, Any]
    cities: list[CityResponse]
    stations: list[StationResponse]
    sources: list[SourceResponse]
    scores: list[ScoreResponse]
    trends: list[dict[str, Any]]
    comparisons: list[ComparisonResponse]
    methodology: MethodologyResponse
    overallRanking: list[dict[str, Any]]
    horizonRankings: list[dict[str, Any]]
    cityHighlights: list[dict[str, Any]]
    stationWarnings: list[dict[str, Any]]
