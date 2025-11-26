.PHONY: help build-local deploy-local local build-prod deploy-prod k8s clean lint test

help:
	@echo "GradePath - Makefile Commands"
	@echo ""
	@echo "Local Development:"
	@echo "  make local          - Build and deploy locally (single command)"
	@echo "  make build-local    - Build Docker images for local development"
	@echo "  make deploy-local   - Start services with docker-compose"
	@echo "  make stop-local     - Stop local services"
	@echo "  make logs           - View logs from all services"
	@echo ""
	@echo "Production (Kubernetes):"
	@echo "  make k8s            - Build and deploy to Kubernetes with Helm (single command)"
	@echo "  make build-prod     - Build production Docker images"
	@echo "  make deploy-prod    - Deploy to Kubernetes using Helm"
	@echo ""
	@echo "Development:"
	@echo "  make lint            - Run linting (ESLint + Black/Flake8)"
	@echo "  make lint-fix        - Fix linting issues"
	@echo "  make test            - Run tests"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean           - Clean up Docker resources"
	@echo "  make setup           - Initial setup (install dependencies)"

# Local Development
build-local:
	@echo "Building local Docker images..."
	docker-compose build

deploy-local: build-local
	@echo "Starting local services..."
	docker-compose up -d
	@echo "Services started. Frontend: http://localhost:3000, Backend: http://localhost:8000"

local: build-local
	@echo "Building and deploying locally..."
	docker-compose up -d
	@echo "Services started. Frontend: http://localhost:3000, Backend: http://localhost:8000"

stop-local:
	@echo "Stopping local services..."
	docker-compose down

logs:
	docker-compose logs -f

# Production
build-prod:
	@echo "Building production Docker images..."
	docker build -t gradepath-backend:latest ./backend
	docker build -t gradepath-frontend:latest ./frontend
	@echo "Production images built successfully"

deploy-prod:
	@echo "Deploying to Kubernetes with Helm..."
	helm upgrade --install gradepath ./helm \
		--namespace gradepath \
		--create-namespace \
		-f helm/values-prod.yaml
	@echo "Deployment complete"

k8s: build-prod
	@echo "Deploying to Kubernetes with Helm..."
	helm upgrade --install gradepath ./helm \
		--namespace gradepath \
		--create-namespace \
		-f helm/values-prod.yaml
	@echo "Build and deployment complete"

# Linting
lint:
	@echo "Running linting checks..."
	@echo "Frontend (ESLint)..."
	cd frontend && npm run lint || true
	@echo "Backend (Black)..."
	cd backend && black --check app/ || true
	@echo "Backend (Flake8)..."
	cd backend && flake8 app/ || true

lint-fix:
	@echo "Fixing linting issues..."
	cd frontend && npm run lint:fix || true
	cd backend && black app/

# Testing
test:
	@echo "Running tests..."
	cd backend && pytest tests/ -v

# Setup
setup:
	@echo "Setting up development environment..."
	cd frontend && npm install
	cd backend && pip install -r requirements.txt
	@echo "Setup complete. Copy .env.example to .env and configure it."

# Cleanup
clean:
	@echo "Cleaning up Docker resources..."
	docker-compose down -v
	docker system prune -f
	@echo "Cleanup complete"

