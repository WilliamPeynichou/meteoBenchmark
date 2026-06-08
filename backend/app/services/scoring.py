from __future__ import annotations

from dataclasses import dataclass, field
from math import sqrt
from typing import Any, Mapping, Optional

from app.core.constants import GLOBAL_WEIGHTS
from app.services.normalization import angular_delta_deg, normalize_condition, rain_band, safe_round


@dataclass
class CriterionResult:
    score: Optional[float]
    missing_fields: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class ComparisonResult:
    criterion_scores: dict[str, Optional[float]]
    global_score: Optional[float]
    coverage_rate: float
    availability_status: str
    missing_fields: list[str]
    details: dict[str, Any]


def _get(obj: Any, key: str) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(key)
    return getattr(obj, key, None)


def clamp_score(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 2)


def weighted_average(values: Mapping[str, Optional[float]], weights: Mapping[str, float]) -> Optional[float]:
    weighted_sum = 0.0
    total_weight = 0.0
    for key, value in values.items():
        if value is None:
            continue
        weight = weights.get(key, 0.0)
        if weight <= 0:
            continue
        weighted_sum += float(value) * weight
        total_weight += weight
    if total_weight == 0:
        return None
    return clamp_score(weighted_sum / total_weight)


def confidence_label(sample_count: int, coverage_rate: float) -> str:
    if coverage_rate >= 0.85 and sample_count >= 30:
        return "high"
    if coverage_rate >= 0.60 and sample_count >= 10:
        return "medium"
    return "low"


def confidence_numeric(label: str, coverage_rate: float, sample_count: int) -> float:
    base = {"high": 0.88, "medium": 0.68, "low": 0.42}.get(label, 0.42)
    sample_bonus = min(sample_count, 60) / 600
    coverage_bonus = max(0.0, min(coverage_rate, 1.0)) * 0.08
    return round(min(0.99, base + sample_bonus + coverage_bonus), 2)


def temperature_score(forecast: Any, observation: Any) -> CriterionResult:
    weights = {
        "temp_min_c": 0.35,
        "temp_max_c": 0.35,
        "temp_mean_c": 0.20,
        "feels_like_c": 0.10,
    }
    components: dict[str, Optional[float]] = {}
    errors: dict[str, Optional[float]] = {}
    missing: list[str] = []

    for field_name in weights:
        f_value = _get(forecast, field_name)
        o_value = _get(observation, field_name)
        if f_value is None or o_value is None:
            missing.append(field_name)
            components[field_name] = None
            errors[field_name] = None
            continue
        error = abs(float(f_value) - float(o_value))
        errors[field_name] = safe_round(error)
        components[field_name] = clamp_score(100 - 12.5 * error)

    return CriterionResult(
        score=weighted_average(components, weights),
        missing_fields=missing,
        details={"components": components, "errors": errors},
    )


def rain_score(forecast: Any, observation: Any) -> CriterionResult:
    f_amount = _get(forecast, "precipitation_mm")
    o_amount = _get(observation, "precipitation_mm")
    f_expected = _get(forecast, "precipitation_expected")
    f_probability = _get(forecast, "precipitation_probability_pct")

    components: dict[str, Optional[float]] = {"event": None, "amount": None, "probability": None}
    weights = {"event": 0.55, "amount": 0.35, "probability": 0.10}
    missing: list[str] = []

    if o_amount is None:
        missing.append("precipitation_mm_observed")
    if f_amount is None and f_expected is None:
        missing.append("precipitation_forecast")

    if o_amount is not None and (f_amount is not None or f_expected is not None):
        observed_event = float(o_amount) >= 0.2
        forecast_event = bool(f_expected) if f_expected is not None else float(f_amount or 0) >= 0.2
        if observed_event == forecast_event:
            components["event"] = 100.0
        elif float(o_amount) < 1.0:
            components["event"] = 60.0
        else:
            components["event"] = 0.0

    if f_amount is not None and o_amount is not None:
        amount_error = abs(float(f_amount) - float(o_amount))
        components["amount"] = clamp_score(100 - 20 * sqrt(amount_error))
    else:
        amount_error = None
        if f_amount is None:
            missing.append("precipitation_mm_forecast")

    if f_probability is not None and o_amount is not None:
        probability = max(0.0, min(100.0, float(f_probability)))
        observed_event = float(o_amount) >= 0.2
        components["probability"] = clamp_score(probability if observed_event else 100 - probability)
    elif f_probability is None:
        missing.append("precipitation_probability_pct")

    return CriterionResult(
        score=weighted_average(components, weights),
        missing_fields=sorted(set(missing)),
        details={
            "components": components,
            "amountErrorMm": safe_round(amount_error),
            "eventCorrect": components["event"] == 100.0 if components["event"] is not None else None,
            "observedBand": rain_band(o_amount),
            "forecastBand": rain_band(f_amount),
        },
    )


def wind_score(forecast: Any, observation: Any) -> CriterionResult:
    specs = {
        "wind_speed_kmh": (0.50, 5.0),
        "wind_gust_kmh": (0.35, 3.0),
        "wind_direction_deg": (0.15, None),
    }
    components: dict[str, Optional[float]] = {}
    errors: dict[str, Optional[float]] = {}
    missing: list[str] = []

    for field_name, (_weight, penalty_factor) in specs.items():
        f_value = _get(forecast, field_name)
        o_value = _get(observation, field_name)
        if f_value is None or o_value is None:
            components[field_name] = None
            errors[field_name] = None
            missing.append(field_name)
            continue
        if field_name == "wind_direction_deg":
            error = angular_delta_deg(f_value, o_value)
            components[field_name] = clamp_score(100 - (error or 0) / 1.8)
        else:
            error = abs(float(f_value) - float(o_value))
            components[field_name] = clamp_score(100 - float(penalty_factor or 0) * error)
        errors[field_name] = safe_round(error)

    return CriterionResult(
        score=weighted_average(components, {key: spec[0] for key, spec in specs.items()}),
        missing_fields=missing,
        details={"components": components, "errors": errors},
    )


def conditions_score(forecast: Any, observation: Any) -> CriterionResult:
    f_condition = normalize_condition(_get(forecast, "condition_code"))
    o_condition = normalize_condition(_get(observation, "condition_code"))
    missing: list[str] = []
    if f_condition == "unknown":
        missing.append("condition_code_forecast")
    if o_condition == "unknown":
        missing.append("condition_code_observed")
    if missing:
        return CriterionResult(score=None, missing_fields=missing, details={"forecast": f_condition, "observed": o_condition})

    neighboring = {
        frozenset(("sunny", "partly_cloudy")),
        frozenset(("partly_cloudy", "cloudy")),
        frozenset(("cloudy", "overcast")),
        frozenset(("overcast", "fog")),
        frozenset(("rain", "storm")),
        frozenset(("rain", "mixed")),
        frozenset(("snow", "mixed")),
    }
    close_weather = {
        frozenset(("cloudy", "fog")),
        frozenset(("cloudy", "rain")),
        frozenset(("overcast", "rain")),
        frozenset(("storm", "mixed")),
        frozenset(("snow", "rain")),
    }

    if f_condition == o_condition:
        score = 100.0
    elif frozenset((f_condition, o_condition)) in neighboring:
        score = 65.0
    elif frozenset((f_condition, o_condition)) in close_weather:
        score = 35.0
    else:
        score = 0.0
    return CriterionResult(score=score, details={"forecast": f_condition, "observed": o_condition})


def numeric_optional_score(
    forecast: Any,
    observation: Any,
    field_name: str,
    penalty_factor: float,
    label: Optional[str] = None,
) -> CriterionResult:
    f_value = _get(forecast, field_name)
    o_value = _get(observation, field_name)
    if f_value is None or o_value is None:
        return CriterionResult(score=None, missing_fields=[label or field_name])
    error = abs(float(f_value) - float(o_value))
    return CriterionResult(score=clamp_score(100 - penalty_factor * error), details={"error": safe_round(error)})


def compare_forecast_to_observation(forecast: Any, observation: Any) -> ComparisonResult:
    forecast_status = _get(forecast, "availability_status") or _get(forecast, "status")
    observation_status = _get(observation, "availability_status") or _get(observation, "completeness_status")
    base_missing = list(_get(forecast, "missing_fields") or []) + list(_get(observation, "missing_fields") or [])

    if forecast_status in {"missing_forecast", "not_supported", "invalid"}:
        return ComparisonResult({}, None, 0.0, "missing_forecast", sorted(set(base_missing)), {})
    if observation_status in {"missing_observation", "not_measured", "invalid"}:
        return ComparisonResult({}, None, 0.0, "missing_observation", sorted(set(base_missing)), {})

    results = {
        "temperature": temperature_score(forecast, observation),
        "rain": rain_score(forecast, observation),
        "wind": wind_score(forecast, observation),
        "conditions": conditions_score(forecast, observation),
        "humidity": numeric_optional_score(forecast, observation, "humidity_pct", 2.0),
        "pressure": numeric_optional_score(forecast, observation, "pressure_hpa", 5.0),
        "visibility": numeric_optional_score(forecast, observation, "visibility_km", 10.0),
        "uv": numeric_optional_score(forecast, observation, "uv_index", 20.0),
        "cloud_cover": numeric_optional_score(forecast, observation, "cloud_cover_pct", 1.5),
    }

    criterion_scores = {key: result.score for key, result in results.items()}
    global_score = weighted_average(criterion_scores, GLOBAL_WEIGHTS)
    comparable_core = sum(1 for key in GLOBAL_WEIGHTS if criterion_scores.get(key) is not None)
    coverage_rate = round(comparable_core / len(GLOBAL_WEIGHTS), 4)
    missing_fields = sorted(set(base_missing + [field for result in results.values() for field in result.missing_fields]))
    availability_status = "available" if coverage_rate == 1 else "partial" if coverage_rate > 0 else "missing_observation"

    return ComparisonResult(
        criterion_scores=criterion_scores,
        global_score=global_score,
        coverage_rate=coverage_rate,
        availability_status=availability_status,
        missing_fields=missing_fields,
        details={key: result.details for key, result in results.items()},
    )
