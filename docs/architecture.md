# Architecture cible — benchmark météo

Ce dépôt implémente une application de benchmark de fiabilité météo conforme au plan `.claakecode/plans/1780903753412-e2a0eb15-plan-recommand-pour-la-page-de-benchmark-m-t-o.md`.

## Objectif fonctionnel

Comparer plusieurs sources météo utilisées en France en conservant leurs prévisions à différents horizons, puis en les confrontant à la météo réellement observée par la station officielle de référence de chaque ville.

Horizons suivis : `J-15`, `J-10`, `J-7`, `J-5`, `J-3`, `J-1`.

Critères principaux :

- température : minimum, maximum, moyenne, ressentie si disponible ;
- pluie : occurrence, quantité, probabilité si disponible ;
- vent : vitesse moyenne, rafales, direction si disponible ;
- conditions générales : catégories harmonisées ;
- critères enrichis : humidité, pression, visibilité, UV, nébulosité si disponibles.

## Stack

- **Frontend** : React TypeScript, Vite, Recharts, appels API typés.
- **Backend** : Python, FastAPI, SQLAlchemy, Pydantic, jobs CLI/planifiés.
- **Base** : PostgreSQL comme stockage historique durable.
- **Collecte** : collecteurs par source avec normalisation vers un schéma commun.
- **Planification** : jobs quotidiens pour prévisions, observations et scoring.

## Organisation recommandée du monorepo

```text
backend/
  app/
    api/                # routes FastAPI
    collectors/         # adaptateurs par source météo
    core/               # configuration, logging
    db/                 # session SQLAlchemy, modèles
    domain/             # normalisation, scoring, règles métier
    jobs/               # tâches CLI quotidiennes
    seed/               # villes, stations, sources initiales
  tests/
frontend/
  src/
    components/         # classements, graphiques, tableaux
    pages/              # dashboard, ville, source, méthode
    services/           # client API
    types/              # types TypeScript alignés API
database/
  init/                 # schéma SQL initial PostgreSQL
docs/
  architecture.md
  api-contract.md
  data-model.md
  scoring.md
```

## Flux de données

1. Le job quotidien de prévisions calcule les dates cibles correspondant aux horizons configurés.
2. Pour chaque ville, chaque source météo et chaque horizon, il collecte la prévision et conserve :
   - le payload brut ;
   - les valeurs normalisées ;
   - le statut de disponibilité ;
   - la date de collecte.
3. Le lendemain d'une journée civile, le job d'observations récupère la météo réelle auprès de la station officielle associée à la ville.
4. Les observations sont validées critère par critère : complet, partiel, absent, non mesuré.
5. Le job de scoring compare les prévisions disponibles aux observations validées.
6. Les scores agrégés sont exposés par API au front : source, ville, horizon, critère et période.

## Journée de référence

La journée réelle est une journée civile en heure française : `00:00` à `23:59` Europe/Paris. Les observations d'un jour `J` sont idéalement collectées à `J+1` afin d'éviter les journées incomplètes.

## Source de vérité météo réelle

Chaque ville est associée à une station météo officielle de référence fixe. Les informations suivantes doivent être visibles côté front :

- station utilisée ;
- distance ville-station ;
- altitude ville et station si disponible ;
- niveau de fiabilité ;
- critères réellement mesurés ;
- avertissements : station éloignée, altitude très différente, données partielles.

La station la plus proche est utilisée en V1, mais le modèle conserve assez de métadonnées pour évoluer vers des règles plus avancées.

## Gestion des données manquantes

Le système distingue explicitement :

- prévision absente ;
- observation absente ;
- donnée non mesurée par la station ;
- donnée non fournie par une source ;
- comparaison impossible ;
- comparaison partielle.

Une source n'est pas pénalisée comme si elle s'était trompée lorsqu'une donnée n'est pas disponible. Les scores doivent toujours être accompagnés d'indicateurs de couverture : nombre de comparaisons, critères disponibles, période couverte.

## Transparence attendue dans l'interface

Le front doit afficher :

- classements globaux et par horizon ;
- classements par ville, région et critère ;
- graphiques d'évolution des scores ;
- tableaux d'écarts prévision/réalité ;
- fiches ville avec station officielle ;
- fiches source avec disponibilité des critères ;
- méthode de scoring ;
- limites du benchmark.

## Jobs opérationnels

Les commandes backend attendues sont :

```bash
python -m app.jobs.collect_forecasts --target-date auto
python -m app.jobs.collect_observations --date yesterday
python -m app.jobs.compute_scores --date yesterday
python -m app.jobs.daily_pipeline
```

La V1 peut utiliser des collecteurs démo déterministes et/ou des API ouvertes lorsque les clés ne sont pas nécessaires, mais l'architecture doit permettre d'ajouter des adaptateurs réels par source.
