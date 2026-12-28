.PHONY: help setup build up down logs clean test

help: ## Show this help message
	@echo "AI Programming Mentor - Available Commands"
	@echo "=========================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Run initial setup (Windows: use setup.ps1 instead)
	@echo "🚀 Running setup..."
	@chmod +x scripts/setup.sh
	@./scripts/setup.sh

build: ## Build all Docker containers
	@echo "🔨 Building containers..."
	docker compose build

up: ## Start all services
	@echo "⬆️  Starting services..."
	docker compose up -d
	@echo "✅ Services started!"
	@echo "Frontend: http://localhost:3000"
	@echo "Backend API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

up-cpu: ## Start all services (CPU-only mode)
	@echo "⬆️  Starting services (CPU mode)..."
	docker compose -f docker-compose.cpu.yml up -d
	@echo "✅ Services started!"

dev: ## Start services in development mode (with logs)
	@echo "🔧 Starting in development mode..."
	docker compose up --build

down: ## Stop all services
	@echo "⬇️  Stopping services..."
	docker compose down

logs: ## View logs from all services
	docker compose logs -f

logs-backend: ## View backend logs
	docker compose logs -f backend

logs-frontend: ## View frontend logs
	docker compose logs -f frontend

logs-ollama: ## View Ollama logs
	docker compose logs -f ollama

pull-model: ## Download Ollama model (llama3.2)
	@echo "📥 Downloading LLM model..."
	docker exec -it ai-mentor-ollama ollama pull llama3.2:latest
	@echo "✅ Model downloaded!"

list-models: ## List downloaded Ollama models
	docker exec -it ai-mentor-ollama ollama list

build-vectorstore: ## Build RAG vector store
	@echo "🔨 Building vector store..."
	docker compose run --rm backend python -m rag_module.embeddings.build_vectorstore
	@echo "✅ Vector store built!"

health: ## Check health of all services
	@echo "🏥 Checking service health..."
	@curl -s http://localhost:8000/health | python -m json.tool || echo "Backend not responding"
	@curl -s http://localhost:11434/api/tags || echo "Ollama not responding"
	@curl -s http://localhost:3000 > /dev/null && echo "Frontend: OK" || echo "Frontend not responding"

test-backend: ## Run backend tests
	@echo "🧪 Running backend tests..."
	docker compose run --rm backend pytest backend/tests/ -v

test-frontend: ## Run frontend tests
	@echo "🧪 Running frontend tests..."
	npm test

restart: down up ## Restart all services

restart-backend: ## Restart only backend
	docker compose restart backend

restart-frontend: ## Restart only frontend
	docker compose restart frontend

clean: ## Stop services and remove volumes (WARNING: deletes data)
	@echo "⚠️  This will delete all volumes (models, vectorstore, etc.)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		echo "✅ Cleaned!"; \
	fi

clean-hard: ## Remove everything including images
	@echo "⚠️  This will delete everything"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v --rmi all; \
		echo "✅ Cleaned!"; \
	fi

shell-backend: ## Open shell in backend container
	docker compose exec backend bash

shell-frontend: ## Open shell in frontend container
	docker compose exec frontend sh

ps: ## Show running containers
	docker compose ps

stats: ## Show container resource usage
	docker stats

install-dev: ## Install dependencies for local development
	@echo "📦 Installing backend dependencies..."
	pip install -r backend/requirements.txt
	pip install -r ml_defect_detector/requirements.txt
	pip install -r rag_module/requirements.txt
	@echo "📦 Installing frontend dependencies..."
	npm install
	@echo "✅ Dependencies installed!"
