# Docker Compose wrappers; `make up` is the one command needed to run the app.
COMPOSE := docker compose
# Mount the working tree so fmt rewrites host files and tests see uncommitted code.
DEV_RUN := $(COMPOSE) run --rm -v "$(CURDIR)":/app

.DEFAULT_GOAL := help
.PHONY: help up down logs ps build test lint fmt eval reindex shell clean

help: ## Show available targets
	@grep -E '^[a-z]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-8s %s\n", $$1, $$2}'

.env:
	cp .env.example .env

up: .env ## Build and start the stack in the background
	$(COMPOSE) up --build -d
	@port=$$(sed -n 's/^WEB_PORT=//p' .env); echo "App: http://localhost:$${port:-8000}/"

down: ## Stop the stack (data volumes are kept)
	$(COMPOSE) down

logs: ## Follow web and worker logs
	$(COMPOSE) logs -f --tail=100 web worker

ps: ## Show container status
	$(COMPOSE) ps

build: .env ## Build the application image
	$(COMPOSE) build

test: .env ## Run the test suite inside the web container
	$(DEV_RUN) web pytest

lint: .env ## Check code style with ruff
	$(DEV_RUN) --no-deps web sh -c "ruff check . && ruff format --check ."

fmt: .env ## Format code and apply safe ruff fixes
	$(DEV_RUN) --no-deps web sh -c "ruff format . && ruff check --fix ."

eval: .env ## Measure search quality on eval/queries.yaml (writes eval/RESULTS.md)
	$(DEV_RUN) web python manage.py eval_search

reindex: ## Re-index every document (after a model or chunking change)
	$(COMPOSE) exec web python manage.py reindex_documents --all

shell: ## Open a Django shell in the running web container
	$(COMPOSE) exec web python manage.py shell

clean: ## Stop the stack and delete the database and uploaded files
	@printf "This deletes the database and all uploaded files. Continue? [y/N] "; \
	read answer; [ "$$answer" = "y" ] || { echo "Aborted."; exit 1; }
	$(COMPOSE) down -v --remove-orphans
