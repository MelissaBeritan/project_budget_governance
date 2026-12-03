.PHONY: help up down logs test lint format docker-test

help:
	@echo "up          Start Odoo 18 and PostgreSQL with Docker Compose"
	@echo "down        Stop the Docker Compose stack"
	@echo "logs        Follow the Odoo logs"
	@echo "test        Run the test suite inside the running container"
	@echo "docker-test Install on a clean database and run the tests (Docker)"
	@echo "lint        Run ruff"
	@echo "format      Format Python code with ruff"

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f odoo

test:
	docker compose exec odoo odoo -d odoo -u project_budget_governance \
		--test-enable --test-tags /project_budget_governance --stop-after-init

docker-test:
	docker compose run --rm odoo odoo -d odoo_test -i project_budget_governance \
		--test-enable --test-tags /project_budget_governance --stop-after-init

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .
