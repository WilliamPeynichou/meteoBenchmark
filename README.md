# Benchmark météo France

Application de benchmark de fiabilité météo conforme au plan `.claakecode/plans/1780903753412-e2a0eb15-plan-recommand-pour-la-page-de-benchmark-m-t-o.md`.

Le projet compare les prévisions de plusieurs sources météo pour des villes françaises, conserve l'historique par horizon (`J-15`, `J-10`, `J-7`, `J-5`, `J-3`, `J-1`) puis confronte ces prévisions aux observations réelles issues de la station météo officielle de référence de chaque ville.

## Fonctionnalités couvertes

- Frontend React TypeScript orienté comparaison : classements, filtres ville/source/horizon/critère, graphiques, tableaux d'écarts et transparence station.
- Backend Python FastAPI : API `/api/*`, collecte, normalisation, scoring et jobs planifiés.
- PostgreSQL : stockage historique des prévisions, observations, comparaisons et agrégats.
- Collecte quotidienne : prévisions par horizon, observations de la veille, recalcul des scores.
- Scoring par source, ville, horizon, critère et période avec couverture/confiance.
- Gestion explicite des données manquantes : absence de prévision, observation absente, station non mesurante, source non compatible, comparaison partielle.
- Documentation : architecture, contrat API, modèle de données, méthode de scoring et exploitation.

## Structure

```text
backend/                  API FastAPI, collecteurs, scoring, jobs
frontend/                 Interface React TypeScript Vite
database/init/            Schéma PostgreSQL initial et seed de référence
docs/                     Documentation technique et méthodologique
.claakecode/plans/        Plan source de vérité
```

## Démarrage rapide avec Docker

Prérequis : Docker et Docker Compose.

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

Services attendus :

- Frontend : http://localhost:5173
- Backend : http://localhost:8000
- API health : http://localhost:8000/api/health
- PostgreSQL : `localhost:5432`, base `weather_benchmark`

## Démarrage backend local

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Commandes métier attendues :

```bash
python -m app.jobs.collect_forecasts --target-date auto
python -m app.jobs.collect_observations --date yesterday
python -m app.jobs.compute_scores --date yesterday
python -m app.jobs.daily_pipeline
```

## Démarrage frontend local

```bash
cd frontend
npm install
npm run dev
```

Le serveur Vite proxifie `/api` vers `http://localhost:8000` par défaut. Modifier `VITE_PROXY_TARGET` si nécessaire.

## Tests

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
npm run typecheck
npm run build
```

## Documentation

- [Synthèse de l’implémentation](docs/implementation-summary.md)
- [Architecture](docs/architecture.md)
- [Contrat API](docs/api-contract.md)
- [Modèle de données](docs/data-model.md)
- [Méthode de scoring](docs/scoring.md)
- [Exploitation et planification](docs/operations.md)

## Limites assumées en V1

- La pluie est très locale : une station officielle proche peut manquer une averse localisée.
- Les pictogrammes météo sont subjectifs : ils sont harmonisés en catégories communes.
- Toutes les sources ne fournissent pas tous les critères : la couverture est affichée et le score est renormalisé.
- La station la plus proche est une référence défendable mais pas toujours parfaitement représentative de toute une ville.
- Les prévisions à J-15 sont naturellement moins fiables : les classements par horizon sont prioritaires sur un classement unique.
