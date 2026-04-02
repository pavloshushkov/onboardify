.PHONY: up docker-up docker-down docker-build \
	backend-install backend-migrate backend-run backend-test \
	frontend-install frontend-run frontend-build

# Default: підняти frontend і backend (з перебудовою образів)
up docker-up:
	docker compose up --build

docker-down:
	docker compose down

docker-build:
	docker compose build

backend-install:
	cd backend && uv sync

backend-migrate:
	cd backend && uv run python manage.py migrate

backend-run:
	cd backend && uv run python manage.py runserver 8000

backend-test:
	cd backend && uv run pytest -q

frontend-install:
	cd frontend && npm ci

frontend-run:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build
