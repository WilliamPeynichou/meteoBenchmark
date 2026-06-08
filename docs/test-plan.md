# Plan d'analyse et de test — Benchmark météo France

Ce document analyse l'état réel du dépôt (backend FastAPI, frontend React/TS, schéma PostgreSQL, jobs)
et propose une stratégie de test priorisée. Il s'appuie sur la lecture du code et sur le contrat décrit
dans `docs/architecture.md`, `docs/api-contract.md`, `docs/data-model.md`, `docs/scoring.md`,
`docs/operations.md` et `docs/adr.md`.

---

## 1. Périmètre

| Couche | Code concerné | Rôle |
| --- | --- | --- |
| Domaine / scoring | `backend/app/services/scoring.py`, `normalization.py` | Comparaison prévision↔observation, normalisation conditions, confiance |
| Service métier | `backend/app/services/benchmark_service.py` (544 lignes) | Seed démo, collecte, comparaisons, agrégats de score |
| API | `backend/app/api/routes.py` (760 lignes), `schemas.py`, `main.py` | Endpoints `/api/*`, jobs HTTP |
| Données | `backend/app/db/models.py`, `database/init/001_schema.sql`, `config/benchmark.reference.json` | Modèle ORM ↔ schéma SQL ↔ référentiel V1 |
| Jobs CLI | `backend/app/jobs/*.py` | `collect_forecasts`, `collect_observations`, `compute_scores`, `daily_pipeline`, `seed_demo` |
| Frontend | `frontend/src/api/client.ts`, `hooks/useBenchmarkData.ts`, `utils/benchmark.ts`, `components/*` | Dashboard comparatif, normalisation API, fallback démo |

---

## 2. État des lieux des tests (baseline)

Baseline mesuré : **backend = 19 tests OK** (`unittest`), **frontend = 6 tests** (`vitest`). Dépendances backend
(FastAPI, SQLAlchemy, httpx) présentes → tests d'intégration immédiatement réalisables.

### 2.1 Backend (3 fichiers)

| Fichier | Nature réelle | Valeur |
| --- | --- | --- |
| `tests/test_scoring_rules.py` | **Tests unitaires exécutés** (scoring/normalisation) | Élevée |
| `tests/test_api_and_jobs_contract.py` | **Assertions de texte statique** : lit `routes.py`/`main.py` comme chaîne et vérifie la présence de littéraux (`"/health"`, etc.) | Faible (ne prouve aucun comportement runtime) |
| `tests/test_reference_contract.py` | Cohérence JSON ↔ constantes ↔ SQL ↔ docs (lecture de fichiers) | Moyenne (cohérence, pas comportement) |

### 2.2 Frontend (2 fichiers)

| Fichier | Couverture | 
| --- | --- |
| `__tests__/api-normalization.test.ts` | `normalizeCity/Station/Score/Source/Comparison` |
| `__tests__/benchmark.test.ts` | `buildRankings`, `filterScores`, `stationRiskLevel` |

### 2.3 Zones non couvertes (risque principal)

- **`benchmark_service.py` : 0 test runtime.** Toute la génération démo déterministe, les `upsert_*`,
  `compute_comparisons_for_dates` et `compute_score_aggregates` (logique d'agrégation multi-dimension) sont
  non testés.
- **`routes.py` : aucun appel réel.** Le filtrage (`scope`, `criterion`, `horizonDays`, période),
  `resolve_period`, `benchmark_summary`, `score_timeseries` ne sont jamais exécutés en test.
- **Aucun test d'intégration API** (TestClient + base) alors que `httpx`/`fastapi` sont disponibles.
- **Frontend** : `useBenchmarkData` (chargement API + bascule fallback démo), client `fetch`, et les 13 composants
  d'affichage ne sont pas testés.
- **Jobs CLI / DB schéma↔ORM / Docker** : non couverts par des tests automatisés.

---

## 3. Risques & incohérences relevés à l'analyse

À valider/arbitrer pendant la campagne de test (chaque point = au moins un test ou une décision).

1. **Taxonomie conditions** : `docs/scoring.md` liste `sunny, partly_cloudy, cloudy, fog, rain, storm, snow, mixed, unknown`,
   mais `normalization.py`/`scoring.py` ajoutent **`overcast`** (couvert) et l'utilisent dans la matrice de voisinage.
   → Doc et code divergent : figer la taxonomie de référence puis tester la matrice complète.
2. **Recharts** : `docs/architecture.md` annonce Recharts, mais `frontend/package.json` ne le contient pas — le
   graphe est un SVG maison (`ScoreTrendChart.tsx`). → Corriger la doc ou la dépendance ; test de rendu du graphe.
3. **Confiance numérique incohérente** : le backend calcule `confidence_numeric` (medium ≈ 0.68 + bonus) tandis que
   `normalizeScore` (frontend) mappe `medium`→`0.7` en dur. → **Tranché** : la source de vérité est le **label**
   `confidence` (high/medium/low) issu de `confidence_label` (seuils documentés) ; la valeur numérique est
   purement présentationnelle, contrainte à rester **monotone et bornée**. Garde-fous : `/api/scores` lie le label
   aux seuils, `/api/rankings` lie `confidenceScore` à `confidence_numeric`, et le front teste la monotonie.
4. **Fuseau horaire** : la méthodo impose la journée civile `Europe/Paris`, mais les jobs utilisaient `date.today()`
   (heure serveur). → **Corrigé** : helper `app/core/time.py` (`paris_today`/`paris_yesterday`/`to_paris_date`)
   appliqué aux routes, au service et aux jobs CLI ; `tzdata` ajouté aux dépendances pour les images Docker slim ;
   garde-fou prouvant la bascule de jour autour de minuit (hiver UTC+1 / été UTC+2).
5. **Effet de bord dans un GET** : `GET /api/benchmark/summary` déclenchait `seed_demo_history(db, days=21)` si la
   base était vide (écriture + latence dans une lecture). → **Résolu** : le GET est désormais sans effet de bord et
   renvoie `503` si l'historique est absent ; le seeding relève du démarrage applicatif (lifespan) ou de
   `POST /api/jobs/seed-demo`. Effet mesuré : suite d'intégration ramenée de ~31 s à ~7 s.
6. **Plafond pluie/bruine** : `rain_score` renvoie 60 (et non 0) si l'occurrence est fausse mais pluie observée < 1 mm,
   conformément à l'intention « ne pas surpénaliser les bruines ». → Test dédié des 3 branches (100/60/0).
7. **Renormalisation des poids** : critères absents exclus et poids restants renormalisés (`weighted_average`).
   → Tester min/max manquants, pluie sans probabilité, vent sans direction, global avec critère exclu.
8. **Colonnes JSON sur SQLite** : pour les tests d'intégration rapides, valider que `metadata_json`, `raw_payload`,
   `criterion_scores`, `warnings`, listes ORM fonctionnent sous SQLite (sinon prévoir Postgres jetable / testcontainer).

---

## 4. Stratégie de test

Pyramide ciblée :

```
        E2E / contrat API (peu, critiques)
     Intégration API (TestClient + DB) + Jobs
   Service métier (benchmark_service, agrégats)
 Unitaire (scoring, normalisation, utils front)  ← base large
```

- **Backend unitaire** : `unittest`/`pytest` purs, sans I/O.
- **Backend intégration** : `fastapi.testclient.TestClient` sur une base **SQLite en mémoire** (override de
  `get_db`), seed déterministe court (ex. 3–5 jours) pour la rapidité.
- **Frontend unitaire** : `vitest` + `jsdom` ; `@testing-library/react` à ajouter pour composants/hooks ;
  `fetch` mocké.
- **Contrat** : conserver les tests de cohérence existants mais **remplacer les assertions de texte statique**
  de `routes.py` par des appels API réels (ou compléter via le schéma OpenAPI généré par FastAPI).

Environnements : tests rapides en local (SQLite/mocks), puis un job CI optionnel sur PostgreSQL réel pour valider
le schéma `database/init/001_schema.sql` et les types JSON/contraintes.

---

## 5. Plan de test détaillé

### 5.1 Backend — Unitaire scoring/normalisation (compléter `test_scoring_rules.py`)

| # | Cas | Attendu |
| --- | --- | --- |
| U1 | `temperature_score` 0/2/4/8 °C d'écart | 100 / 75 / 50 / 0 (formule `100 - 12.5·e`) |
| U2 | Température avec `feels_like` absent | composante exclue, renormalisation, champ listé en `missing` |
| U3 | `rain_score` occurrence : correcte / fausse pluie ≥1 mm / fausse bruine <1 mm | 100 / 0 / 60 |
| U4 | `rain_score` quantité `100 - 20·√e` + probabilité absente | renormalisation event/amount |
| U5 | `wind_score` direction wraparound (350 vs 10) | erreur 20°, score conforme |
| U6 | `wind_score` sans direction | direction exclue, poids vitesse/rafale renormalisés |
| U7 | `conditions_score` matrice complète (égal/voisin/proche/contradiction) incluant `overcast` | 100 / 65 / 35 / 0 |
| U8 | `conditions_score` avec libellés FR (`pluie`, `orage`, `couvert`) | normalisés avant comparaison |
| U9 | `compare_forecast_to_observation` statut `missing_forecast`/`missing_observation` | score `None`, coverage 0 |
| U10 | `coverage_rate` partiel (1 critère core manquant) | 0.75, statut `partial`, global non nul |
| U11 | `confidence_label` aux seuils exacts (30/0.85 ; 10/0.60 ; juste en-dessous) | high / medium / low |
| U12 | `clamp_score` (>100, <0, NaN/inf via `safe_round`) | borné [0,100], None sur NaN/inf |
| U13 | `numeric_optional_score` humidité/pression/visibilité/UV/nébulosité absentes | `None` + missing |

### 5.2 Backend — Service métier `benchmark_service.py` (NOUVEAU)

| # | Cas | Attendu |
| --- | --- | --- |
| S1 | `deterministic_noise` | déterministe (même clé → même valeur), borné par `scale` |
| S2 | `generate_observation_values` | reproductible, bornes physiques (humidité 35–100, UV 0–10, visibilité ≥1) |
| S3 | `generate_forecast_values` selon `supported_metrics` | humidité/pression/nébulosité à `None` si non supportées |
| S4 | `upsert_observation`/`upsert_forecast` ré-exécutés | idempotents (pas de doublon, `uq_*` respectées) |
| S5 | `upsert_comparison` | écrit erreurs absolues, scores critère, `criterion_scores`, statut, coverage |
| S6 | `seed_demo_history(days=3)` puis relance sans `force` | `skipped` (pas de réécriture) |
| S7 | `compute_score_aggregates` | dimensions national/région/ville × horizon × critère, `sample_count`/coverage cohérents |
| S8 | `collect_forecasts_for_targets` (horizon hors set) | retombe sur tous les horizons valides |
| S9 | `compute_comparisons_for_dates` sans observation | comparaison ignorée, pas d'erreur |

### 5.3 Backend — Intégration API (TestClient + SQLite) (NOUVEAU, P0)

| # | Endpoint | Vérifie |
| --- | --- | --- |
| A1 | `GET /api/health` | `status=ok`, `database=ok`, version |
| A2 | `GET /api/cities` & `/cities/{slug}` | station de référence imbriquée ; 404 sur slug inconnu |
| A3 | `GET /api/sources`, `/stations`, `/methodology` | champs camelCase du contrat (`supportsHorizons`, `availableMetrics`, poids) |
| A4 | `GET /api/benchmark/summary` sur base vide | auto-seed puis 200 avec `overallRanking`, `horizonRankings`, `stationWarnings` |
| A5 | `GET /api/rankings` `scope=city` sans `citySlug` | 400 ; `scope=national` trié par score desc |
| A6 | `GET /api/scores` filtres (source/ville/horizon/critère/période) | filtrage correct, pas de mélange de critères |
| A7 | `GET /api/scores/timeseries` `bucket=day/week/month` | regroupement par bucket, moyenne correcte |
| A8 | `GET /api/forecasts|observations|comparisons` filtres + `limit` | bornes `limit` (1..1000), tri par date desc |
| A9 | Tous scores exposent `sampleCount`, `coverageRate`, `confidence` | invariant de transparence (contrat) |
| A10 | Validation OpenAPI : statuts métier (`availabilityStatus`) et formats ISO dates | conformité `docs/api-contract.md` |

### 5.4 Backend — Jobs (HTTP + CLI)

| # | Cas | Attendu |
| --- | --- | --- |
| J1 | `POST /api/jobs/seed-demo?days=…&force=…` | bornes `days` (1..120), `force` réinitialise |
| J2 | `POST /api/jobs/collect-forecasts` (`targetDate=auto`/ISO) | `parse_target_dates` correct |
| J3 | `POST /api/jobs/collect-observations` (`yesterday`/`today`/ISO) | `parse_observation_dates` correct |
| J4 | `POST /api/jobs/compute-scores` & `daily-pipeline` | enchaînement obs→comparaisons→agrégats |
| J5 | Modules CLI `python -m app.jobs.*` | `main()`, `SessionLocal`, délégation au service (déjà partiellement couvert) |

### 5.5 Données — Schéma & cohérence

| # | Cas | Attendu |
| --- | --- | --- |
| D1 | ORM ↔ SQL : colonnes canoniques (ADR-005) | noms alignés (`precipitation_mm`, `collected_on`, `warnings`, …) |
| D2 | Contraintes `uq_forecast_daily_run`, `uq_daily_observation`, `CHECK horizon_days` | rejet des doublons / horizons invalides |
| D3 | `config/benchmark.reference.json` ↔ constantes/SQL | 12 villes / 12 stations, poids = 1.0 (déjà couvert) |
| D4 | Application réelle du schéma sur PostgreSQL (CI) | `001_schema.sql` s'applique sans erreur |

### 5.6 Frontend — Unitaire (compléter)

| # | Cas | Attendu |
| --- | --- | --- |
| F1 | `normalizeScore` statut & confiance | cohérence avec backend (cf. risque #3) |
| F2 | `buildRankings`/`filterScores` cas limites (listes vides, ex-aequo, critère absent) | tri stable, pas de crash |
| F3 | `stationRiskLevel` seuils distance/fiabilité | classes `risk-*` correctes |
| F4 | `useBenchmarkData` : API OK | utilise la donnée API |
| F5 | `useBenchmarkData` : API en erreur/timeout | bascule sur `demoBenchmarkSummary` (fallback) |
| F6 | Client `fetch` : URL/params encodés, parsing | requêtes conformes au contrat |

### 5.7 Frontend — Composants (NOUVEAU, ajouter `@testing-library/react`)

| # | Composant | Vérifie |
| --- | --- | --- |
| C1 | `RankingTable`/`HorizonRankingGrid` | rangs, scores, `sampleCount`/coverage affichés |
| C2 | `BenchmarkFilters` | callbacks ville/source/horizon/critère |
| C3 | `StationTransparencyPanel`/`CityDetailPanel` | station, distance, altitude, avertissements |
| C4 | `MethodologyPanel`/`SourceDetailCards` | poids, limites, critères supportés |
| C5 | `ComparisonTable`/`ScoreTrendChart` | écarts prévision/réalité, rendu graphe SVG |
| C6 | États vides / données partielles | messages de couverture, pas de NaN affiché |

### 5.8 Non-fonctionnel

- **Performance** : coût de `benchmark_summary` (auto-seed 21 j × 12 villes × 5 sources × 6 horizons) ; viser un seuil
  de temps et envisager un seed paresseux/isolé.
- **Sécurité** : routes `/api/jobs/*` non protégées → test confirmant la nécessité d'une clé d'admin en prod (cf. `operations.md`).
- **Robustesse données manquantes** : invariant transverse « donnée absente = couverture réduite, pas erreur » (ADR-004).
- **CORS** : origines autorisées conformes à `CORS_ORIGINS`.

---

## 6. Jeux de données de test

- **Fixtures déterministes** : `seed_demo_history(db, days=3, force=True)` pour un état reproductible et rapide.
- **Cas forgés** (dictionnaires forecast/observation) pour le scoring : couvrir disponible / partiel / absent /
  non mesuré / non supporté / invalide.
- **Villes pivots** : `paris` (station proche, fiable) et `grenoble` (montagne, avertissement) pour la transparence.
- **Base SQLite en mémoire** par test (isolation), override de `get_db`.

---

## 7. Outillage & CI

- Backend : migrer `make test-backend` vers `pytest` (déjà en dépendance) ; activer `pytest-cov` avec un seuil
  cible (ex. **≥ 80 %** sur `services/` et `api/`).
- Frontend : ajouter `@testing-library/react`, garder `vitest run` + `typecheck` + `build`.
- Pipeline `make validate` étendu : JSON + tests backend + tests/typecheck frontend + (job CI) application réelle
  du schéma PostgreSQL.
- Étapes CI : `lint/typecheck → unit → intégration (SQLite) → contrat OpenAPI → (optionnel) intégration Postgres`.

---

## 8. Critères d'acceptation (Definition of Done)

1. Tout endpoint de `docs/api-contract.md` possède **au moins un test d'intégration** exécuté (pas seulement
   d'assertion de texte).
2. `benchmark_service.py` couvert sur seed, collecte, comparaisons et agrégats (chemins nominal + données manquantes).
3. Le scoring couvre les formules documentées et les cas de renormalisation/valeurs manquantes.
4. Invariant de transparence vérifié : chaque score expose `sampleCount`/`coverageRate`/`confidence`.
5. Les 8 incohérences de la section 3 sont **tranchées** (corrigées ou documentées avec un test garde-fou).
6. Frontend : `useBenchmarkData` (API + fallback) et au moins les composants critiques (ranking, filtres,
   transparence station) testés.
7. CI verte avec seuil de couverture défini.

---

## 9. Backlog priorisé

| Priorité | Lot | Justification |
| --- | --- | --- |
| **P0 ✅** | Intégration API TestClient + SQLite (5.3), tests service agrégats (5.2) | Plus gros risque non couvert ; valide réellement l'app — **implémenté** |
| **P0** | Trancher risques #3 (confiance), #4 (fuseau), #5 (seed dans GET) | Bugs potentiels visibles en prod |
| **P1 ✅** | Compléter scoring (5.1), jobs (5.4), `useBenchmarkData` + fallback (F4/F5) | Logique métier et résilience front — **fait** |
| **P1** | Remplacer assertions de texte statique par appels réels / contrat OpenAPI | Faux sentiment de couverture actuel |
| **P2 ✅** | Composants frontend (5.7), CI Postgres (D4), seuil de couverture | **fait** (composants via SSR, CI + schéma PG, gate 88%) ; reste perf/sécurité (5.8) |

---

## 10. État d'avancement (P0 + P1 + outillage)

Implémenté et vert : **backend 57 tests, couverture 91% (seuil 88%)**, **frontend 14 tests** + typecheck + build,
aucun fichier base créé (SQLite in-memory + override `get_db`).

Nouveaux fichiers / changements :

- `backend/tests/support.py` — environnement de test isolé (SQLite mémoire, désactive seeding lifespan).
- `backend/tests/test_benchmark_service.py` — S1–S4, S6, S7, S9 (générateurs déterministes, idempotence, agrégats).
- `backend/tests/test_api_integration.py` — A1–A9, garde-fous confiance (#3), et **GET vide → 503 sans écriture (#5)**.
- `backend/tests/test_jobs_endpoints.py` — J1–J4 ; `backend/tests/test_jobs_cli.py` — J5 (import des modules CLI).
- `backend/tests/test_scoring_rules.py` — U1–U13 + monotonie confiance.
- `backend/tests/test_timezone_civil_day.py` — journée civile Europe/Paris (#4).
- `backend/app/core/time.py` + routes/service/jobs : journée civile Paris ; `tzdata` ajouté.
- `backend/app/api/routes.py` : `benchmark_summary` rendu sans effet de bord (#5).
- `backend/pyproject.toml` : config pytest + **`--cov-fail-under=88`** ; `Makefile` : `test-backend`/`coverage-backend`/`validate` via pytest.
- `frontend/src/__tests__/load-benchmark.test.ts` — F4/F5 + monotonie confiance.
- `frontend/src/__tests__/components.test.tsx` — 5.7 : rendu `RankingTable`, `StationTransparencyPanel`, `MethodologyPanel`
  via `react-dom/server` (sans dépendance réseau, donc sans `@testing-library/react`).
- `.github/workflows/ci.yml` — CI backend (tests+couverture + **application du schéma PostgreSQL réel, D4**) et frontend
  (typecheck+tests+build).

Risques : **#3, #4, #5 traités** avec garde-fous.

Reste optionnel : composants interactifs avec événements (RTL), sécurité des routes `/api/jobs/*` en prod (5.8),
remontée progressive du seuil de couverture.

## 11. Commandes de référence

```bash
# Backend (baseline actuel : 19 tests OK)
cd backend && PYTHONPATH=. python -m unittest discover -s tests -p 'test_*.py'
# ou, cible recommandée
cd backend && pytest --cov=app --cov-report=term-missing

# Frontend (baseline : 6 tests)
cd frontend && npm test && npm run typecheck && npm run build

# Validation globale
make validate
```
