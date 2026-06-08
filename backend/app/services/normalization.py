from __future__ import annotations

import math
from typing import Optional


CANONICAL_CONDITIONS = {
    "sunny",
    "partly_cloudy",
    "cloudy",
    "overcast",
    "fog",
    "rain",
    "storm",
    "snow",
    "mixed",
    "unknown",
}

_CONDITION_ALIASES: dict[str, str] = {
    "clear": "sunny",
    "soleil": "sunny",
    "sun": "sunny",
    "ensoleille": "sunny",
    "ensoleillé": "sunny",
    "partly-cloudy": "partly_cloudy",
    "partly cloudy": "partly_cloudy",
    "peu_nuageux": "partly_cloudy",
    "variable": "partly_cloudy",
    "nuageux": "cloudy",
    "clouds": "cloudy",
    "cloud": "cloudy",
    "couvert": "overcast",
    "overcast": "overcast",
    "brouillard": "fog",
    "mist": "fog",
    "drizzle": "rain",
    "light_rain": "rain",
    "rainy": "rain",
    "pluie": "rain",
    "heavy_rain": "rain",
    "averse": "rain",
    "showers": "rain",
    "thunder": "storm",
    "thunderstorm": "storm",
    "orage": "storm",
    "neige": "snow",
    "sleet": "mixed",
}


def normalize_condition(value: Optional[str]) -> str:
    """Normalize source-specific pictograms/labels to a common condition taxonomy."""

    if not value:
        return "unknown"
    normalized = value.strip().lower().replace(" ", "_")
    normalized = normalized.replace("-", "_")
    if normalized in CANONICAL_CONDITIONS:
        return normalized
    return _CONDITION_ALIASES.get(normalized, "unknown")


def angular_delta_deg(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None:
        return None
    diff = abs((float(a) - float(b)) % 360)
    return round(min(diff, 360 - diff), 2)


def rain_band(amount_mm: Optional[float]) -> str:
    if amount_mm is None:
        return "unknown"
    if amount_mm < 0.2:
        return "dry"
    if amount_mm < 2:
        return "light"
    if amount_mm < 10:
        return "moderate"
    return "heavy"


def safe_round(value: Optional[float], digits: int = 2) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return round(float(value), digits)
