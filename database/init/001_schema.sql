CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS weather_sources (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    source_type VARCHAR(40) NOT NULL DEFAULT 'demo',
    access_mode VARCHAR(120) NOT NULL DEFAULT 'demo',
    website_url VARCHAR(500),
    supports_horizons JSONB NOT NULL DEFAULT '[]'::jsonb,
    supported_metrics JSONB NOT NULL DEFAULT '[]'::jsonb,
    legal_notes TEXT NOT NULL DEFAULT '',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_weather_sources_id ON weather_sources (id);
CREATE INDEX IF NOT EXISTS ix_weather_sources_code ON weather_sources (code);

CREATE TABLE IF NOT EXISTS weather_stations (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    network VARCHAR(120) NOT NULL DEFAULT 'Météo-France',
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    altitude_m DOUBLE PRECISION,
    reliability_level VARCHAR(20) NOT NULL DEFAULT 'medium',
    available_metrics JSONB NOT NULL DEFAULT '[]'::jsonb,
    warnings JSONB NOT NULL DEFAULT '[]'::jsonb,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_weather_stations_id ON weather_stations (id);
CREATE INDEX IF NOT EXISTS ix_weather_stations_code ON weather_stations (code);

CREATE TABLE IF NOT EXISTS cities (
    id BIGSERIAL PRIMARY KEY,
    slug VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    region VARCHAR(120) NOT NULL,
    country VARCHAR(80) NOT NULL DEFAULT 'France',
    climate_type VARCHAR(120) NOT NULL DEFAULT '',
    climate_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    altitude_m DOUBLE PRECISION,
    reference_station_id BIGINT NOT NULL REFERENCES weather_stations(id),
    station_distance_km DOUBLE PRECISION,
    station_altitude_delta_m DOUBLE PRECISION,
    warnings JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_cities_id ON cities (id);
CREATE INDEX IF NOT EXISTS ix_cities_slug ON cities (slug);
CREATE INDEX IF NOT EXISTS ix_cities_region ON cities (region);

CREATE TABLE IF NOT EXISTS forecast_runs (
    id BIGSERIAL PRIMARY KEY,
    source_id BIGINT NOT NULL REFERENCES weather_sources(id),
    city_id BIGINT NOT NULL REFERENCES cities(id),
    target_date DATE NOT NULL,
    horizon_days INTEGER NOT NULL CHECK (horizon_days IN (1,3,5,7,10,15)),
    collected_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    collected_on DATE NOT NULL DEFAULT ((now() AT TIME ZONE 'Europe/Paris')::date),
    status VARCHAR(40) NOT NULL DEFAULT 'available',
    availability_status VARCHAR(40) NOT NULL DEFAULT 'available',
    temp_min_c DOUBLE PRECISION,
    temp_max_c DOUBLE PRECISION,
    temp_mean_c DOUBLE PRECISION,
    feels_like_c DOUBLE PRECISION,
    precipitation_expected BOOLEAN,
    precipitation_mm DOUBLE PRECISION,
    precipitation_probability_pct DOUBLE PRECISION,
    wind_speed_kmh DOUBLE PRECISION,
    wind_gust_kmh DOUBLE PRECISION,
    wind_direction_deg DOUBLE PRECISION,
    condition_code VARCHAR(40),
    humidity_pct DOUBLE PRECISION,
    pressure_hpa DOUBLE PRECISION,
    visibility_km DOUBLE PRECISION,
    uv_index DOUBLE PRECISION,
    cloud_cover_pct DOUBLE PRECISION,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    missing_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_forecast_daily_run UNIQUE (source_id, city_id, target_date, horizon_days, collected_on)
);

CREATE INDEX IF NOT EXISTS ix_forecast_runs_id ON forecast_runs (id);
CREATE INDEX IF NOT EXISTS ix_forecast_runs_target_date ON forecast_runs (target_date);
CREATE INDEX IF NOT EXISTS ix_forecast_runs_horizon_days ON forecast_runs (horizon_days);
CREATE INDEX IF NOT EXISTS ix_forecast_runs_collected_on ON forecast_runs (collected_on);
CREATE INDEX IF NOT EXISTS ix_forecast_lookup ON forecast_runs (city_id, source_id, target_date, horizon_days);

CREATE TABLE IF NOT EXISTS daily_observations (
    id BIGSERIAL PRIMARY KEY,
    city_id BIGINT NOT NULL REFERENCES cities(id),
    station_id BIGINT NOT NULL REFERENCES weather_stations(id),
    target_date DATE NOT NULL,
    completeness_status VARCHAR(40) NOT NULL DEFAULT 'available',
    availability_status VARCHAR(40) NOT NULL DEFAULT 'available',
    temp_min_c DOUBLE PRECISION,
    temp_max_c DOUBLE PRECISION,
    temp_mean_c DOUBLE PRECISION,
    feels_like_c DOUBLE PRECISION,
    precipitation_expected BOOLEAN,
    precipitation_mm DOUBLE PRECISION,
    precipitation_probability_pct DOUBLE PRECISION,
    wind_speed_kmh DOUBLE PRECISION,
    wind_gust_kmh DOUBLE PRECISION,
    wind_direction_deg DOUBLE PRECISION,
    condition_code VARCHAR(40),
    humidity_pct DOUBLE PRECISION,
    pressure_hpa DOUBLE PRECISION,
    visibility_km DOUBLE PRECISION,
    uv_index DOUBLE PRECISION,
    cloud_cover_pct DOUBLE PRECISION,
    available_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    validated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_daily_observation UNIQUE (city_id, station_id, target_date)
);

CREATE INDEX IF NOT EXISTS ix_daily_observations_id ON daily_observations (id);
CREATE INDEX IF NOT EXISTS ix_daily_observations_target_date ON daily_observations (target_date);
CREATE INDEX IF NOT EXISTS ix_observation_lookup ON daily_observations (city_id, station_id, target_date);

CREATE TABLE IF NOT EXISTS forecast_comparisons (
    id BIGSERIAL PRIMARY KEY,
    forecast_run_id BIGINT NOT NULL REFERENCES forecast_runs(id) ON DELETE CASCADE,
    observation_id BIGINT NOT NULL REFERENCES daily_observations(id) ON DELETE CASCADE,
    source_id BIGINT NOT NULL REFERENCES weather_sources(id),
    city_id BIGINT NOT NULL REFERENCES cities(id),
    station_id BIGINT NOT NULL REFERENCES weather_stations(id),
    target_date DATE NOT NULL,
    horizon_days INTEGER NOT NULL CHECK (horizon_days IN (1,3,5,7,10,15)),
    temp_min_error_c DOUBLE PRECISION,
    temp_max_error_c DOUBLE PRECISION,
    temp_mean_error_c DOUBLE PRECISION,
    feels_like_error_c DOUBLE PRECISION,
    precipitation_error_mm DOUBLE PRECISION,
    precipitation_event_correct BOOLEAN,
    wind_speed_error_kmh DOUBLE PRECISION,
    wind_gust_error_kmh DOUBLE PRECISION,
    wind_direction_error_deg DOUBLE PRECISION,
    condition_match_score DOUBLE PRECISION,
    temperature_score DOUBLE PRECISION,
    rain_score DOUBLE PRECISION,
    wind_score DOUBLE PRECISION,
    conditions_score DOUBLE PRECISION,
    humidity_score DOUBLE PRECISION,
    pressure_score DOUBLE PRECISION,
    visibility_score DOUBLE PRECISION,
    uv_score DOUBLE PRECISION,
    cloud_cover_score DOUBLE PRECISION,
    global_score DOUBLE PRECISION,
    criterion_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
    coverage_rate DOUBLE PRECISION NOT NULL DEFAULT 0,
    availability_status VARCHAR(40) NOT NULL DEFAULT 'available',
    missing_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_forecast_observation_comparison UNIQUE (forecast_run_id, observation_id)
);

CREATE INDEX IF NOT EXISTS ix_forecast_comparisons_id ON forecast_comparisons (id);
CREATE INDEX IF NOT EXISTS ix_forecast_comparisons_target_date ON forecast_comparisons (target_date);
CREATE INDEX IF NOT EXISTS ix_forecast_comparisons_horizon_days ON forecast_comparisons (horizon_days);
CREATE INDEX IF NOT EXISTS ix_comparison_target ON forecast_comparisons (target_date, source_id, city_id, horizon_days);
CREATE INDEX IF NOT EXISTS ix_forecast_comparisons_scores ON forecast_comparisons (global_score DESC NULLS LAST, coverage_rate DESC);

CREATE TABLE IF NOT EXISTS score_aggregates (
    id BIGSERIAL PRIMARY KEY,
    source_id BIGINT NOT NULL REFERENCES weather_sources(id),
    city_id BIGINT REFERENCES cities(id),
    region VARCHAR(120),
    horizon_days INTEGER CHECK (horizon_days IS NULL OR horizon_days IN (1,3,5,7,10,15)),
    criterion VARCHAR(40) NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    score DOUBLE PRECISION,
    sample_count INTEGER NOT NULL DEFAULT 0,
    coverage_rate DOUBLE PRECISION NOT NULL DEFAULT 0,
    confidence VARCHAR(20) NOT NULL DEFAULT 'low',
    computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_score_aggregate_dimensions UNIQUE (source_id, city_id, region, horizon_days, criterion, period_start, period_end)
);

CREATE INDEX IF NOT EXISTS ix_score_aggregates_id ON score_aggregates (id);
CREATE INDEX IF NOT EXISTS ix_score_aggregate_lookup ON score_aggregates (criterion, period_start, period_end, horizon_days);

CREATE TABLE IF NOT EXISTS collection_logs (
    id BIGSERIAL PRIMARY KEY,
    job_name VARCHAR(120) NOT NULL,
    status VARCHAR(40) NOT NULL,
    source_code VARCHAR(80),
    city_slug VARCHAR(80),
    target_date DATE,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message TEXT,
    duration_ms INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO weather_sources (code, name, source_type, access_mode, website_url, supports_horizons, supported_metrics, legal_notes)
VALUES
    ('meteofrance', 'Météo-France', 'official', 'api-or-open-data', 'https://meteofrance.com', '[1,3,5,7,10,15]', '["temperature","rain","wind","conditions","humidity","pressure"]', 'Source officielle à brancher via API/open data autorisée.'),
    ('lachainemeteo', 'La Chaîne Météo', 'commercial', 'connector-required', 'https://www.lachainemeteo.com', '[1,3,5,7,10,15]', '["temperature","rain","wind","conditions"]', 'Vérifier les conditions API/scraping avant production.'),
    ('weathernews', 'Weathernews', 'commercial', 'connector-required', 'https://weathernews.com', '[1,3,5,7,10,15]', '["temperature","rain","wind","conditions"]', 'Collecteur V1 démo tant que l’accès autorisé n’est pas configuré.'),
    ('accuweather', 'AccuWeather', 'commercial', 'api-key', 'https://www.accuweather.com', '[1,3,5,7,10,15]', '["temperature","rain","wind","conditions"]', 'API nécessitant une clé et le respect des licences.'),
    ('openmeteo', 'Open-Meteo', 'aggregator', 'open-api', 'https://open-meteo.com', '[1,3,5,7,10,15]', '["temperature","rain","wind","conditions","humidity","pressure","cloud_cover"]', 'API ouverte utile pour démonstration et validation technique.')
ON CONFLICT (code) DO NOTHING;

INSERT INTO weather_stations (code, name, network, latitude, longitude, altitude_m, reliability_level, available_metrics, warnings)
VALUES
    ('07156', 'Paris-Montsouris', 'Météo-France', 48.821900, 2.337800, 75, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07015', 'Lille-Lesquin', 'Météo-France', 50.570000, 3.097500, 47, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07110', 'Brest-Guipavas', 'Météo-France', 48.444200, -4.412000, 94, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '["Station aéroportuaire plus exposée au vent que le centre-ville."]'),
    ('07222', 'Nantes-Bouguenais', 'Météo-France', 47.150000, -1.608800, 26, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07510', 'Bordeaux-Mérignac', 'Météo-France', 44.830600, -0.691400, 47, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07630', 'Toulouse-Blagnac', 'Météo-France', 43.629100, 1.363800, 151, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07650', 'Marseille-Marignane', 'Météo-France', 43.437700, 5.216000, 9, 'medium', '["temperature","rain","wind","humidity","pressure","conditions"]', '["Station éloignée du centre-ville ; prudence sur vent et pluie locale."]'),
    ('07690', 'Nice-Côte d’Azur', 'Météo-France', 43.648400, 7.209900, 4, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '["Station littorale aéroportuaire : orages et averses locales peuvent différer des collines proches."]'),
    ('07481', 'Lyon-Bron', 'Météo-France', 45.726400, 4.944300, 198, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07190', 'Strasbourg-Entzheim', 'Météo-France', 48.549500, 7.640400, 150, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '[]'),
    ('07486', 'Grenoble-Saint-Geoirs', 'Météo-France', 45.363100, 5.329400, 384, 'medium', '["temperature","rain","wind","humidity","pressure","conditions"]', '["Station éloignée et altitude différente : scores montagne à interpréter avec prudence."]'),
    ('07761', 'Ajaccio-Campo dell’Oro', 'Météo-France', 41.918100, 8.792800, 5, 'high', '["temperature","rain","wind","humidity","pressure","conditions"]', '["Station littorale : microclimats de relief corses à rappeler dans les limites."]')
ON CONFLICT (code) DO NOTHING;

INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'paris', 'Paris', 'Île-de-France', 'France', 'urban-oceanic', '["grande_ville","nord","continental_modéré"]', 48.856600, 2.352200, 35, s.id, 4.30, 40, '[]'::jsonb FROM weather_stations s WHERE s.code = '07156'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'lille', 'Lille', 'Hauts-de-France', 'France', 'northern-oceanic', '["nord","grande_ville","océanique_dégradé"]', 50.629200, 3.057300, 21, s.id, 8.00, 26, '[]'::jsonb FROM weather_stations s WHERE s.code = '07015'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'brest', 'Brest', 'Bretagne', 'France', 'atlantic-coastal', '["côte","ouest","océanique"]', 48.390400, -4.486100, 34, s.id, 8.50, 60, '["Station aéroportuaire plus exposée au vent que le centre-ville."]'::jsonb FROM weather_stations s WHERE s.code = '07110'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'nantes', 'Nantes', 'Pays de la Loire', 'France', 'western-oceanic', '["ouest","grande_ville","océanique"]', 47.218400, -1.553600, 20, s.id, 8.90, 6, '[]'::jsonb FROM weather_stations s WHERE s.code = '07222'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'bordeaux', 'Bordeaux', 'Nouvelle-Aquitaine', 'France', 'south-west-oceanic', '["sud_ouest","grande_ville","océanique"]', 44.837800, -0.579200, 6, s.id, 10.00, 41, '[]'::jsonb FROM weather_stations s WHERE s.code = '07510'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'toulouse', 'Toulouse', 'Occitanie', 'France', 'south-west-inland', '["sud_ouest","grande_ville","transition"]', 43.604700, 1.444200, 146, s.id, 6.70, 5, '[]'::jsonb FROM weather_stations s WHERE s.code = '07630'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'marseille', 'Marseille', 'Provence-Alpes-Côte d’Azur', 'France', 'mediterranean-coastal', '["côte","sud","méditerranéen"]', 43.296500, 5.369800, 28, s.id, 20.60, 19, '["Station éloignée du centre-ville ; prudence sur vent et pluie locale."]'::jsonb FROM weather_stations s WHERE s.code = '07650'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'nice', 'Nice', 'Provence-Alpes-Côte d’Azur', 'France', 'mediterranean-coastal', '["côte","sud","méditerranéen"]', 43.710200, 7.262000, 10, s.id, 6.20, 6, '[]'::jsonb FROM weather_stations s WHERE s.code = '07690'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'lyon', 'Lyon', 'Auvergne-Rhône-Alpes', 'France', 'semi-continental-urban', '["est","grande_ville","semi_continental"]', 45.764000, 4.835700, 173, s.id, 8.40, 25, '[]'::jsonb FROM weather_stations s WHERE s.code = '07481'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'strasbourg', 'Strasbourg', 'Grand Est', 'France', 'continental', '["est","grande_ville","continental"]', 48.573400, 7.752100, 142, s.id, 9.70, 8, '[]'::jsonb FROM weather_stations s WHERE s.code = '07190'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'grenoble', 'Grenoble', 'Auvergne-Rhône-Alpes', 'France', 'alpine-valley', '["montagne","vallée","alpin"]', 45.188500, 5.724500, 212, s.id, 36.00, 172, '["Station éloignée et altitude différente : scores montagne à interpréter avec prudence."]'::jsonb FROM weather_stations s WHERE s.code = '07486'
ON CONFLICT (slug) DO NOTHING;
INSERT INTO cities (slug, name, region, country, climate_type, climate_tags, latitude, longitude, altitude_m, reference_station_id, station_distance_km, station_altitude_delta_m, warnings)
SELECT 'ajaccio', 'Ajaccio', 'Corse', 'France', 'island-mediterranean', '["île","côte","méditerranéen"]', 41.919200, 8.738600, 38, s.id, 4.80, 33, '[]'::jsonb FROM weather_stations s WHERE s.code = '07761'
ON CONFLICT (slug) DO NOTHING;
