from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.constants import HORIZONS_DAYS


SOURCE_REFERENCE: list[dict[str, Any]] = [
    {
        "code": "meteofrance",
        "name": "Météo-France",
        "source_type": "official",
        "access_mode": "api-or-open-data",
        "website_url": "https://meteofrance.com",
        "supports_horizons": list(HORIZONS_DAYS),
        "supported_metrics": ["temperature", "rain", "wind", "conditions", "humidity", "pressure"],
        "legal_notes": "Source officielle à brancher via API/open data autorisée ; aucune collecte non autorisée en V1.",
        "active": True,
    },
    {
        "code": "lachainemeteo",
        "name": "La Chaîne Météo",
        "source_type": "commercial",
        "access_mode": "connector-required",
        "website_url": "https://www.lachainemeteo.com",
        "supports_horizons": list(HORIZONS_DAYS),
        "supported_metrics": ["temperature", "rain", "wind", "conditions"],
        "legal_notes": "Collecteur réel à activer uniquement via API/licence ou autorisation explicite ; scraping évité par défaut.",
        "active": True,
    },
    {
        "code": "weathernews",
        "name": "Weathernews",
        "source_type": "commercial",
        "access_mode": "connector-required",
        "website_url": "https://weathernews.com",
        "supports_horizons": list(HORIZONS_DAYS),
        "supported_metrics": ["temperature", "rain", "wind", "conditions"],
        "legal_notes": "Collecteur démo tant que l’accès autorisé n’est pas configuré.",
        "active": True,
    },
    {
        "code": "accuweather",
        "name": "AccuWeather",
        "source_type": "commercial",
        "access_mode": "api-key",
        "website_url": "https://www.accuweather.com",
        "supports_horizons": list(HORIZONS_DAYS),
        "supported_metrics": ["temperature", "rain", "wind", "conditions"],
        "legal_notes": "API nécessitant une clé et le respect des licences.",
        "active": True,
    },
    {
        "code": "openmeteo",
        "name": "Open-Meteo",
        "source_type": "aggregator",
        "access_mode": "open-api",
        "website_url": "https://open-meteo.com",
        "supports_horizons": list(HORIZONS_DAYS),
        "supported_metrics": ["temperature", "rain", "wind", "conditions", "humidity", "pressure", "cloud_cover"],
        "legal_notes": "API ouverte utile pour démonstration, validation technique et baseline modèle.",
        "active": True,
    },
]

STATION_REFERENCE: list[dict[str, Any]] = [
    {"code": "07156", "name": "Paris-Montsouris", "network": "Météo-France", "latitude": 48.8219, "longitude": 2.3378, "altitude_m": 75, "reliability_level": "high", "warnings": []},
    {"code": "07015", "name": "Lille-Lesquin", "network": "Météo-France", "latitude": 50.57, "longitude": 3.0975, "altitude_m": 47, "reliability_level": "high", "warnings": []},
    {"code": "07110", "name": "Brest-Guipavas", "network": "Météo-France", "latitude": 48.4442, "longitude": -4.412, "altitude_m": 94, "reliability_level": "high", "warnings": ["Station aéroportuaire plus exposée au vent que le centre-ville."]},
    {"code": "07222", "name": "Nantes-Bouguenais", "network": "Météo-France", "latitude": 47.15, "longitude": -1.6088, "altitude_m": 26, "reliability_level": "high", "warnings": []},
    {"code": "07510", "name": "Bordeaux-Mérignac", "network": "Météo-France", "latitude": 44.8306, "longitude": -0.6914, "altitude_m": 47, "reliability_level": "high", "warnings": []},
    {"code": "07630", "name": "Toulouse-Blagnac", "network": "Météo-France", "latitude": 43.6291, "longitude": 1.3638, "altitude_m": 151, "reliability_level": "high", "warnings": []},
    {"code": "07650", "name": "Marseille-Marignane", "network": "Météo-France", "latitude": 43.4377, "longitude": 5.216, "altitude_m": 9, "reliability_level": "medium", "warnings": ["Station éloignée du centre-ville ; prudence sur vent et pluie locale."]},
    {"code": "07690", "name": "Nice-Côte d’Azur", "network": "Météo-France", "latitude": 43.6484, "longitude": 7.2099, "altitude_m": 4, "reliability_level": "high", "warnings": ["Station littorale aéroportuaire : orages et averses locales peuvent différer des collines proches."]},
    {"code": "07481", "name": "Lyon-Bron", "network": "Météo-France", "latitude": 45.7264, "longitude": 4.9443, "altitude_m": 198, "reliability_level": "high", "warnings": []},
    {"code": "07190", "name": "Strasbourg-Entzheim", "network": "Météo-France", "latitude": 48.5495, "longitude": 7.6404, "altitude_m": 150, "reliability_level": "high", "warnings": []},
    {"code": "07486", "name": "Grenoble-Saint-Geoirs", "network": "Météo-France", "latitude": 45.3631, "longitude": 5.3294, "altitude_m": 384, "reliability_level": "medium", "warnings": ["Station éloignée et altitude différente : scores montagne à interpréter avec prudence."]},
    {"code": "07761", "name": "Ajaccio-Campo dell’Oro", "network": "Météo-France", "latitude": 41.9181, "longitude": 8.7928, "altitude_m": 5, "reliability_level": "high", "warnings": ["Station littorale : microclimats de relief corses à rappeler dans les limites."]},
]

AVAILABLE_STATION_METRICS = ["temperature", "rain", "wind", "conditions", "humidity", "pressure", "visibility", "cloud_cover"]


CITY_REFERENCE: list[dict[str, Any]] = [
    {"slug": "paris", "name": "Paris", "region": "Île-de-France", "country": "France", "climate_type": "urban-oceanic", "climate_tags": ["grande_ville", "nord", "continental_modéré"], "latitude": 48.8566, "longitude": 2.3522, "altitude_m": 35, "station_code": "07156", "station_distance_km": 4.3, "station_altitude_delta_m": 40, "warnings": []},
    {"slug": "lille", "name": "Lille", "region": "Hauts-de-France", "country": "France", "climate_type": "northern-oceanic", "climate_tags": ["nord", "grande_ville", "océanique_dégradé"], "latitude": 50.6292, "longitude": 3.0573, "altitude_m": 21, "station_code": "07015", "station_distance_km": 8.0, "station_altitude_delta_m": 26, "warnings": []},
    {"slug": "brest", "name": "Brest", "region": "Bretagne", "country": "France", "climate_type": "atlantic-coastal", "climate_tags": ["côte", "ouest", "océanique"], "latitude": 48.3904, "longitude": -4.4861, "altitude_m": 34, "station_code": "07110", "station_distance_km": 8.5, "station_altitude_delta_m": 60, "warnings": ["Station aéroportuaire plus exposée au vent que le centre-ville."]},
    {"slug": "nantes", "name": "Nantes", "region": "Pays de la Loire", "country": "France", "climate_type": "western-oceanic", "climate_tags": ["ouest", "grande_ville", "océanique"], "latitude": 47.2184, "longitude": -1.5536, "altitude_m": 20, "station_code": "07222", "station_distance_km": 8.9, "station_altitude_delta_m": 6, "warnings": []},
    {"slug": "bordeaux", "name": "Bordeaux", "region": "Nouvelle-Aquitaine", "country": "France", "climate_type": "south-west-oceanic", "climate_tags": ["sud_ouest", "grande_ville", "océanique"], "latitude": 44.8378, "longitude": -0.5792, "altitude_m": 6, "station_code": "07510", "station_distance_km": 10.0, "station_altitude_delta_m": 41, "warnings": []},
    {"slug": "toulouse", "name": "Toulouse", "region": "Occitanie", "country": "France", "climate_type": "south-west-inland", "climate_tags": ["sud_ouest", "grande_ville", "transition"], "latitude": 43.6047, "longitude": 1.4442, "altitude_m": 146, "station_code": "07630", "station_distance_km": 6.7, "station_altitude_delta_m": 5, "warnings": []},
    {"slug": "marseille", "name": "Marseille", "region": "Provence-Alpes-Côte d’Azur", "country": "France", "climate_type": "mediterranean-coastal", "climate_tags": ["côte", "sud", "méditerranéen"], "latitude": 43.2965, "longitude": 5.3698, "altitude_m": 28, "station_code": "07650", "station_distance_km": 20.6, "station_altitude_delta_m": 19, "warnings": ["Station éloignée du centre-ville ; prudence sur vent et pluie locale."]},
    {"slug": "nice", "name": "Nice", "region": "Provence-Alpes-Côte d’Azur", "country": "France", "climate_type": "mediterranean-coastal", "climate_tags": ["côte", "sud", "méditerranéen"], "latitude": 43.7102, "longitude": 7.262, "altitude_m": 10, "station_code": "07690", "station_distance_km": 6.2, "station_altitude_delta_m": 6, "warnings": []},
    {"slug": "lyon", "name": "Lyon", "region": "Auvergne-Rhône-Alpes", "country": "France", "climate_type": "semi-continental-urban", "climate_tags": ["est", "grande_ville", "semi_continental"], "latitude": 45.764, "longitude": 4.8357, "altitude_m": 173, "station_code": "07481", "station_distance_km": 8.4, "station_altitude_delta_m": 25, "warnings": []},
    {"slug": "strasbourg", "name": "Strasbourg", "region": "Grand Est", "country": "France", "climate_type": "continental", "climate_tags": ["est", "grande_ville", "continental"], "latitude": 48.5734, "longitude": 7.7521, "altitude_m": 142, "station_code": "07190", "station_distance_km": 9.7, "station_altitude_delta_m": 8, "warnings": []},
    {"slug": "grenoble", "name": "Grenoble", "region": "Auvergne-Rhône-Alpes", "country": "France", "climate_type": "alpine-valley", "climate_tags": ["montagne", "vallée", "alpin"], "latitude": 45.1885, "longitude": 5.7245, "altitude_m": 212, "station_code": "07486", "station_distance_km": 36.0, "station_altitude_delta_m": 172, "warnings": ["Station éloignée et altitude différente : scores montagne à interpréter avec prudence."]},
    {"slug": "ajaccio", "name": "Ajaccio", "region": "Corse", "country": "France", "climate_type": "island-mediterranean", "climate_tags": ["île", "côte", "méditerranéen"], "latitude": 41.9192, "longitude": 8.7386, "altitude_m": 38, "station_code": "07761", "station_distance_km": 4.8, "station_altitude_delta_m": 33, "warnings": []},
]


@dataclass(frozen=True)
class SourceProfile:
    temp_error: float
    rain_error: float
    wind_error: float
    condition_error: float
    bias_c: float = 0.0


SOURCE_PROFILES: dict[str, SourceProfile] = {
    "meteofrance": SourceProfile(temp_error=0.65, rain_error=0.85, wind_error=0.75, condition_error=0.55, bias_c=-0.1),
    "lachainemeteo": SourceProfile(temp_error=0.85, rain_error=1.00, wind_error=1.00, condition_error=0.70, bias_c=0.1),
    "openmeteo": SourceProfile(temp_error=0.75, rain_error=1.12, wind_error=0.82, condition_error=0.90, bias_c=0.0),
    "weathernews": SourceProfile(temp_error=1.00, rain_error=1.08, wind_error=1.05, condition_error=0.90, bias_c=0.2),
    "accuweather": SourceProfile(temp_error=1.05, rain_error=1.35, wind_error=1.18, condition_error=0.85, bias_c=0.3),
}
