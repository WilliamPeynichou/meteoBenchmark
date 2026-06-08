from __future__ import annotations

try:
    from enum import StrEnum
except ImportError:  # pragma: no cover - Python < 3.11 local compatibility
    from enum import Enum

    class StrEnum(str, Enum):
        pass


HORIZONS_DAYS: tuple[int, ...] = (15, 10, 7, 5, 3, 1)
COMPARABLE_CRITERIA: tuple[str, ...] = ("temperature", "rain", "wind", "conditions")
ENRICHED_CRITERIA: tuple[str, ...] = ("humidity", "pressure", "visibility", "uv", "cloud_cover")
ALL_CRITERIA: tuple[str, ...] = COMPARABLE_CRITERIA + ENRICHED_CRITERIA


class AvailabilityStatus(StrEnum):
    AVAILABLE = "available"
    MISSING_FORECAST = "missing_forecast"
    MISSING_OBSERVATION = "missing_observation"
    NOT_MEASURED = "not_measured"
    NOT_SUPPORTED = "not_supported"
    PARTIAL = "partial"
    INVALID = "invalid"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ConditionCategory(StrEnum):
    SUNNY = "sunny"
    PARTLY_CLOUDY = "partly_cloudy"
    CLOUDY = "cloudy"
    FOG = "fog"
    RAIN = "rain"
    STORM = "storm"
    SNOW = "snow"
    MIXED = "mixed"
    UNKNOWN = "unknown"


GLOBAL_WEIGHTS: dict[str, float] = {
    "temperature": 0.35,
    "rain": 0.35,
    "wind": 0.15,
    "conditions": 0.15,
}
