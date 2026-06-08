# Exploitation et planification

Cette page décrit les tâches quotidiennes nécessaires au benchmark météo.

## Cycle quotidien recommandé

Heure française (`Europe/Paris`) :

1. **02:00** — collecter les observations officielles de la veille.
2. **02:30** — calculer les comparaisons et agrégats pour la veille.
3. **05:00** — collecter les prévisions du jour pour les dates cibles J+1, J+3, J+5, J+7, J+10, J+15.
4. **05:30** — vérifier les logs et remonter les collectes partielles.

## Commandes

```bash
cd backend
python -m app.jobs.collect_observations --date yesterday
python -m app.jobs.compute_scores --date yesterday
python -m app.jobs.collect_forecasts --target-date auto
```

Ou pipeline complet :

```bash
python -m app.jobs.daily_pipeline
```

## Variables d'environnement

Voir `backend/.env.example`.

Variables principales :

- `DATABASE_URL` : URL SQLAlchemy PostgreSQL.
- `CORS_ORIGINS` : origines autorisées pour le front.
- `AUTO_CREATE_TABLES` : utile en développement, migrations préférables en production.
- `SEED_REFERENCE_ON_STARTUP` : charge villes, stations et sources V1.
- `SEED_DEMO_ON_EMPTY_DB` : génère des données de démonstration si la base est vide.
- `ENABLE_SCHEDULER` : active le planificateur intégré.
- `USE_LIVE_COLLECTORS` : bascule vers des collecteurs externes lorsque configurés.

## Observabilité minimale

- `collection_logs` journalise chaque collecte et calcul.
- `/api/health` vérifie l'état API/base.
- Les réponses API exposent `coverageRate`, `confidence` et les avertissements de station.

## Règles de prudence

- Ne jamais inventer d'observation réelle en cas de station incomplète.
- Ne pas pénaliser une source pour un critère non fourni : réduire la couverture et afficher l'absence.
- Signaler explicitement les stations éloignées ou d'altitude différente.
- Conserver les payloads bruts pour audit.

## Production

Pour un déploiement réel :

- remplacer les collecteurs démo par des connecteurs conformes aux licences des sources ;
- protéger les routes `/api/jobs/*` ;
- utiliser des migrations versionnées ;
- configurer sauvegarde PostgreSQL et rotation des logs ;
- surveiller la fraîcheur des prévisions à J-15/J-10/J-7/J-5/J-3/J-1.
