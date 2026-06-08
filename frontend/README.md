# Frontend — benchmark météo

Interface React TypeScript conforme au plan source de vérité.

## Démarrer

```bash
cd frontend
npm install
npm run dev
```

Le serveur Vite proxifie `/api` vers `http://localhost:8000` par défaut. Variables utiles :

- `VITE_PROXY_TARGET=http://localhost:8000` pour le proxy Vite ;
- `VITE_API_BASE_URL=/api` ou URL absolue si le front est servi séparément.

## Contrat API consommé

Le client tente d’abord `GET /api/benchmark/summary`. Si cette vue consolidée ne contient pas encore toutes les séries nécessaires au dashboard, il reconstruit l’état à partir de :

- `GET /api/cities`
- `GET /api/sources`
- `GET /api/stations`
- `GET /api/methodology`
- `GET /api/scores`
- `GET /api/scores/timeseries`
- `GET /api/comparisons`

Si l’API est indisponible, l’application affiche des données de démonstration déterministes pour préserver la lisibilité de l’interface.

## Tests

```bash
npm test
npm run typecheck
npm run build
```
