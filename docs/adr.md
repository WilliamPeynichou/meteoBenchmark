# Architecture Decision Records

Ce dossier contient les décisions structurantes du benchmark météo.

## ADR-001 — Stack monorepo

- Frontend : React TypeScript avec Vite.
- Backend : Python FastAPI.
- Stockage : PostgreSQL.
- Jobs : commandes Python planifiables et scheduler optionnel.

Motif : le projet repose sur collecte, normalisation, historique et scoring de données météo. Python est adapté aux traitements et React TypeScript au dashboard comparatif.

## ADR-002 — Source de vérité observation

Chaque ville possède une station météo officielle de référence fixe. La station, sa distance, son altitude, son niveau de fiabilité et ses avertissements sont affichés au front.

Motif : benchmark défendable et transparent, même si la station la plus proche reste une approximation.

## ADR-003 — Historisation par horizon

Les prévisions sont conservées par date cible et horizon : J-15, J-10, J-7, J-5, J-3, J-1. Le système ne remplace pas une ancienne prévision par la dernière valeur disponible.

Motif : mesurer la fiabilité à long terme nécessite l'historique complet.

## ADR-004 — Données manquantes

Les données manquantes réduisent la couverture et la confiance, mais ne sont pas comptées comme erreurs météo. Les statuts métier distinguent prévision absente, observation absente, critère non mesuré, critère non supporté, donnée invalide et comparaison partielle.

Motif : éviter les classements injustes entre sources ne fournissant pas les mêmes critères.

## ADR-005 — Schéma SQL aligné ORM

Le schéma `database/init/001_schema.sql` est aligné sur `backend/app/db/models.py`, qui stabilise les noms de colonnes backend : `precipitation_mm`, `precipitation_expected`, `precipitation_probability_pct`, `humidity_pct`, `cloud_cover_pct`, `collected_on`, `warnings`.

Motif : garantir que Docker PostgreSQL, SQLAlchemy et les jobs manipulent la même structure.
