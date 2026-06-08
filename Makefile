SHELL := /bin/bash
PYTHON ?= python3

.PHONY: help backend-dev frontend-dev test-backend test-frontend coverage-backend build-frontend docker-up docker-down validate

help:
	@echo "Commandes disponibles:"
	@echo "  make backend-dev      Lance l'API FastAPI localement"
	@echo "  make frontend-dev     Lance le front Vite localement"
	@echo "  make test-backend     Exécute les tests backend (pytest + couverture)"
	@echo "  make test-frontend    Exécute les tests frontend"
	@echo "  make coverage-backend Rapport de couverture backend détaillé"
	@echo "  make build-frontend   Compile le front"
	@echo "  make docker-up        Lance toute la stack Docker"
	@echo "  make docker-down      Arrête la stack Docker"
	@echo "  make validate         Lance les validations disponibles"

backend-dev:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend-dev:
	cd frontend && npm run dev

test-backend:
	cd backend && $(PYTHON) -m pytest

coverage-backend:
	cd backend && $(PYTHON) -m pytest --cov-report=term-missing --cov-report=html

test-frontend:
	cd frontend && npm test

build-frontend:
	cd frontend && npm run build

docker-up:
	docker compose up --build

docker-down:
	docker compose down

validate:
	$(PYTHON) -m json.tool config/benchmark.reference.json >/dev/null
	@if [ -d backend/tests ]; then cd backend && $(PYTHON) -m pytest -q; fi
	@if [ -f frontend/package.json ]; then cd frontend && npm run typecheck; fi
