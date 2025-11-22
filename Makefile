.PHONY: help install setup dev test test-setup lint clean docker-build docker-push viewer check-env download-models stage1 batch-generate batch-convert all

# Default target
.DEFAULT_GOAL := help

# Project variables
PYTHON := python3
VENV := venv
BIN := $(VENV)/bin
PIP := $(BIN)/pip
PYTEST := $(BIN)/pytest
BLACK := $(BIN)/black
FLAKE8 := $(BIN)/flake8

# Docker variables
DOCKER_IMAGE := text2gaussian
DOCKER_TAG := latest
# Set AWS_ACCOUNT_ID environment variable or get it dynamically
AWS_ACCOUNT_ID ?= $(shell aws sts get-caller-identity --query Account --output text 2>/dev/null)
AWS_REGION ?= us-east-1
AWS_ECR := $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/text2gaussian

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

## help: Show this help message
help:
	@echo '$(BLUE)Text2Gaussian - Developer Commands$(NC)'
	@echo ''
	@echo 'Usage:'
	@echo '  make <target>'
	@echo ''
	@echo 'Targets:'
	@sed -n 's/^##//p' ${MAKEFILE_LIST} | column -t -s ':' | sed -e 's/^/ /'

## install: Run the installation script (recommended for first-time setup)
install:
	@echo '$(BLUE)Running installation script...$(NC)'
	@bash install.sh

## setup: Quick setup (create venv and install dependencies)
setup:
	@echo '$(BLUE)Setting up development environment...$(NC)'
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(GREEN)Creating virtual environment...$(NC)'; \
		$(PYTHON) -m venv $(VENV); \
	fi
	@echo '$(GREEN)Installing dependencies...$(NC)'
	@$(PIP) install --upgrade pip setuptools wheel
	@if [ -f "stage1/requirements.txt" ]; then \
		$(PIP) install -r stage1/requirements.txt; \
	fi
	@if [ -f "dev-requirements.txt" ]; then \
		$(PIP) install -r dev-requirements.txt; \
	fi
	@echo '$(GREEN)Setup complete!$(NC)'
	@echo 'Activate the environment: source $(VENV)/bin/activate'

## dev: Start the development server (Gradio UI for text-to-image)
dev:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Starting Gradio development server...$(NC)'
	@cd stage1 && $(BIN)/python app.py

## stage1: Run text-to-image generation CLI
stage1:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@cd stage1 && $(BIN)/python generate.py

## viewer: Start the 3D model viewer
viewer:
	@echo '$(BLUE)Starting 3D viewer on http://localhost:8080...$(NC)'
	@cd viewer && $(PYTHON) serve.py

## batch-generate: Run batch image generation
batch-generate:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Running batch image generation...$(NC)'
	@cd stage0 && $(BIN)/python batch_generate.py

## batch-convert: Run batch 3D conversion
batch-convert:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Running batch 3D conversion...$(NC)'
	@cd stage0 && $(BIN)/python batch_convert_to_3d.py

## test: Run tests
test:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Running tests...$(NC)'
	@if command -v $(PYTEST) >/dev/null 2>&1; then \
		$(PYTEST) -v; \
	else \
		echo '$(YELLOW)pytest not installed. Installing...$(NC)'; \
		$(PIP) install pytest; \
		$(PYTEST) -v; \
	fi

## test-setup: Test that the installation is working correctly
test-setup:
	@if [ -f "scripts/test-setup.sh" ]; then \
		bash scripts/test-setup.sh; \
	else \
		echo '$(YELLOW)scripts/test-setup.sh not found$(NC)'; \
		echo 'Run: make install'; \
	fi

## lint: Run code linting (black + flake8)
lint:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Running linters...$(NC)'
	@if command -v $(BLACK) >/dev/null 2>&1; then \
		echo 'Running black...'; \
		$(BLACK) --check stage0/ stage1/ || true; \
	else \
		echo '$(YELLOW)black not installed, skipping$(NC)'; \
	fi
	@if command -v $(FLAKE8) >/dev/null 2>&1; then \
		echo 'Running flake8...'; \
		$(FLAKE8) stage0/ stage1/ --max-line-length=120 || true; \
	else \
		echo '$(YELLOW)flake8 not installed, skipping$(NC)'; \
	fi

## format: Auto-format code with black
format:
	@if [ ! -d "$(VENV)" ]; then \
		echo '$(YELLOW)Virtual environment not found. Run: make setup$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Formatting code with black...$(NC)'
	@if command -v $(BLACK) >/dev/null 2>&1; then \
		$(BLACK) stage0/ stage1/; \
	else \
		echo '$(YELLOW)black not installed. Installing...$(NC)'; \
		$(PIP) install black; \
		$(BLACK) stage0/ stage1/; \
	fi

## check-env: Validate environment setup
check-env:
	@if [ -f "scripts/check-env.sh" ]; then \
		bash scripts/check-env.sh; \
	else \
		echo '$(YELLOW)scripts/check-env.sh not found$(NC)'; \
		echo 'Run: make install'; \
	fi

## download-models: Download required model weights
download-models:
	@if [ -f "scripts/download-models.sh" ]; then \
		bash scripts/download-models.sh; \
	else \
		echo '$(YELLOW)scripts/download-models.sh not found$(NC)'; \
		echo 'Run: make install'; \
	fi

## docker-build: Build Docker image for RunPod deployment
docker-build:
	@echo '$(BLUE)Building Docker image...$(NC)'
	@docker build --no-cache -t $(DOCKER_IMAGE):$(DOCKER_TAG) .
	@echo '$(GREEN)Docker image built: $(DOCKER_IMAGE):$(DOCKER_TAG)$(NC)'

## docker-build-cached: Build Docker image with cache
docker-build-cached:
	@echo '$(BLUE)Building Docker image (with cache)...$(NC)'
	@docker build -t $(DOCKER_IMAGE):$(DOCKER_TAG) .
	@echo '$(GREEN)Docker image built: $(DOCKER_IMAGE):$(DOCKER_TAG)$(NC)'

## docker-run: Run Docker container locally
docker-run:
	@echo '$(BLUE)Running Docker container...$(NC)'
	@if [ -z "$(HF_TOKEN)" ]; then \
		echo '$(YELLOW)Warning: HF_TOKEN not set. Container may fail to start.$(NC)'; \
		echo 'Set it with: make docker-run HF_TOKEN=your_token'; \
	fi
	@docker run -it --rm --gpus all \
		-e HF_TOKEN=$(HF_TOKEN) \
		-p 8000:8000 \
		$(DOCKER_IMAGE):$(DOCKER_TAG)

## docker-push: Push Docker image to AWS ECR
docker-push:
	@if [ -z "$(AWS_ACCOUNT_ID)" ]; then \
		echo '$(YELLOW)Error: AWS_ACCOUNT_ID not set. Configure AWS CLI or set AWS_ACCOUNT_ID environment variable.$(NC)'; \
		exit 1; \
	fi
	@echo '$(BLUE)Using AWS Account ID: $(AWS_ACCOUNT_ID)$(NC)'
	@echo '$(BLUE)Tagging image for AWS ECR...$(NC)'
	@docker tag $(DOCKER_IMAGE):$(DOCKER_TAG) $(AWS_ECR):$(DOCKER_TAG)
	@echo '$(BLUE)Logging in to AWS ECR...$(NC)'
	@aws ecr get-login-password --region $(AWS_REGION) | docker login --username AWS --password-stdin $(AWS_ECR)
	@echo '$(BLUE)Pushing image to ECR...$(NC)'
	@docker push $(AWS_ECR):$(DOCKER_TAG)
	@echo '$(GREEN)Image pushed: $(AWS_ECR):$(DOCKER_TAG)$(NC)'

## docker-shell: Open shell in Docker container
docker-shell:
	@docker run -it --rm --gpus all \
		-v $(PWD):/workspace \
		$(DOCKER_IMAGE):$(DOCKER_TAG) \
		/bin/bash

## clean: Remove generated files and caches
clean:
	@echo '$(BLUE)Cleaning up...$(NC)'
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type f -name ".DS_Store" -delete 2>/dev/null || true
	@echo '$(GREEN)Cleanup complete!$(NC)'

## clean-all: Remove virtual environment and all generated files
clean-all: clean
	@echo '$(BLUE)Removing virtual environment...$(NC)'
	@rm -rf $(VENV)
	@echo '$(GREEN)Full cleanup complete!$(NC)'

## clean-outputs: Remove all generated outputs
clean-outputs:
	@echo '$(BLUE)Removing output files...$(NC)'
	@rm -rf stage0/output/*.png stage0/output/*.json
	@rm -rf stage0/gaussians/*.ply
	@rm -rf stage1/output/*.png stage1/output/*.json
	@echo '$(GREEN)Output files removed!$(NC)'

## update: Update dependencies to latest versions
update:
	@echo '$(BLUE)Updating dependencies...$(NC)'
	@$(PIP) install --upgrade pip setuptools wheel
	@if [ -f "stage1/requirements.txt" ]; then \
		$(PIP) install --upgrade -r stage1/requirements.txt; \
	fi
	@if [ -f "dev-requirements.txt" ]; then \
		$(PIP) install --upgrade -r dev-requirements.txt; \
	fi
	@echo '$(GREEN)Dependencies updated!$(NC)'

## status: Show project status and environment info
status:
	@echo '$(BLUE)Text2Gaussian - Project Status$(NC)'
	@echo ''
	@echo 'Virtual Environment:'
	@if [ -d "$(VENV)" ]; then \
		echo '  Status: $(GREEN)Active$(NC)'; \
		echo '  Python: '`$(BIN)/python --version`; \
		echo '  Location: $(VENV)'; \
	else \
		echo '  Status: $(YELLOW)Not found (run: make setup)$(NC)'; \
	fi
	@echo ''
	@echo 'Environment File:'
	@if [ -f ".env" ]; then \
		echo '  Status: $(GREEN)Found$(NC)'; \
	else \
		echo '  Status: $(YELLOW)Not found (run: make install)$(NC)'; \
	fi
	@echo ''
	@echo 'Submodules:'
	@if [ -d "sam-3d-objects/.git" ]; then \
		echo '  sam-3d-objects: $(GREEN)Initialized$(NC)'; \
	else \
		echo '  sam-3d-objects: $(YELLOW)Not initialized (run: make install)$(NC)'; \
	fi
	@echo ''
	@echo 'Docker:'
	@if command -v docker >/dev/null 2>&1; then \
		echo '  Status: $(GREEN)Installed$(NC)'; \
		echo '  Version: '`docker --version`; \
	else \
		echo '  Status: $(YELLOW)Not installed$(NC)'; \
	fi
	@echo ''

## all: Run complete setup and checks
all: install check-env
	@echo '$(GREEN)All tasks complete!$(NC)'
