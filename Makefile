# Origin — developer convenience targets.
.DEFAULT_GOAL := help

.PHONY: help up up-apps down topics health logs ps clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

up: ## Start backing services (Postgres, Redis, Mongo, Qdrant, Kafka, Keycloak)
	docker compose up -d

up-apps: ## Start everything including application services
	docker compose --profile apps up -d --build

down: ## Stop all services
	docker compose down

topics: ## Create the Kafka topics
	bash infra/create-topics.sh

health: ## Curl each service /health endpoint
	@for p in 8001 8002 8003; do \
		echo "== :$$p =="; curl -fs http://localhost:$$p/health || echo "(down)"; echo; \
	done

logs: ## Tail logs for all services
	docker compose logs -f

ps: ## List running containers
	docker compose ps

clean: ## Stop and remove volumes (DESTROYS local data)
	docker compose down -v
