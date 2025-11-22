#!/bin/bash

# Environment Validation Script for Text2Gaussian
# Checks that all required dependencies and configurations are in place

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

ERRORS=0
WARNINGS=0

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
    ((ERRORS++))
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
    ((WARNINGS++))
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check Python version
check_python() {
    print_header "Python Environment"

    if ! command_exists python3; then
        print_error "Python 3 is not installed"
        print_info "Install from: https://www.python.org/"
        return
    fi

    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

    if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
        print_error "Python $PYTHON_VERSION detected, but 3.10+ required"
    else
        print_success "Python $PYTHON_VERSION detected"
    fi

    # Check for virtual environment
    if [ -d "venv" ]; then
        print_success "Virtual environment exists at ./venv"

        # Check if activated
        if [[ "$VIRTUAL_ENV" != "" ]]; then
            print_success "Virtual environment is activated"
        else
            print_warning "Virtual environment not activated"
            print_info "Activate with: source venv/bin/activate"
        fi
    else
        print_error "Virtual environment not found"
        print_info "Run: make setup or ./install.sh"
    fi
}

# Check Git
check_git() {
    print_header "Version Control"

    if ! command_exists git; then
        print_error "Git is not installed"
        return
    fi

    GIT_VERSION=$(git --version | awk '{print $3}')
    print_success "Git $GIT_VERSION detected"

    # Check if in a git repository
    if git rev-parse --git-dir > /dev/null 2>&1; then
        print_success "Git repository initialized"

        # Check submodules
        if [ -d "sam-3d-objects/.git" ]; then
            print_success "SAM 3D Objects submodule initialized"
        else
            print_error "SAM 3D Objects submodule not initialized"
            print_info "Run: git submodule update --init --recursive"
        fi
    else
        print_warning "Not in a git repository"
    fi
}

# Check environment variables
check_env_vars() {
    print_header "Environment Variables"

    if [ ! -f ".env" ]; then
        print_error ".env file not found"
        print_info "Copy .env.example to .env and fill in your credentials"
        return
    fi

    print_success ".env file exists"

    # Source .env file
    export $(cat .env | grep -v '^#' | xargs) 2>/dev/null || true

    # Check required variables
    if [ -z "$HF_TOKEN" ] || [ "$HF_TOKEN" = "your_huggingface_token_here" ]; then
        print_error "HF_TOKEN not set in .env"
        print_info "Get your token from: https://huggingface.co/settings/tokens"
    else
        print_success "HF_TOKEN is set (${HF_TOKEN:0:8}...)"
    fi

    if [ -z "$GEMINI_API_KEY" ] || [ "$GEMINI_API_KEY" = "your_gemini_api_key_here" ]; then
        print_error "GEMINI_API_KEY not set in .env"
        print_info "Get your API key from: https://aistudio.google.com/app/apikey"
    else
        print_success "GEMINI_API_KEY is set (${GEMINI_API_KEY:0:8}...)"
    fi

    if [ -z "$RUNPOD_API_URL" ] || [ "$RUNPOD_API_URL" = "https://your-runpod-pod-id.runpod.net" ]; then
        print_warning "RUNPOD_API_URL not set in .env"
        print_info "Set this after deploying to RunPod"
    else
        print_success "RUNPOD_API_URL is set ($RUNPOD_API_URL)"
    fi
}

# Check Python packages
check_packages() {
    print_header "Python Packages"

    if [ ! -d "venv" ]; then
        print_warning "Virtual environment not found, skipping package checks"
        return
    fi

    PYTHON_BIN="venv/bin/python"

    # Check core packages
    check_package() {
        if $PYTHON_BIN -c "import $1" 2>/dev/null; then
            VERSION=$($PYTHON_BIN -c "import $1; print($1.__version__)" 2>/dev/null || echo "unknown")
            print_success "$1 ($VERSION)"
        else
            print_error "$1 not installed"
        fi
    }

    # Stage 1 packages
    check_package "requests"
    check_package "PIL"  # Pillow
    check_package "dotenv"  # python-dotenv

    # Check optional packages
    if $PYTHON_BIN -c "import pytest" 2>/dev/null; then
        print_success "pytest (testing framework installed)"
    else
        print_warning "pytest not installed (optional)"
        print_info "Install with: pip install -r dev-requirements.txt"
    fi
}

# Check project structure
check_structure() {
    print_header "Project Structure"

    # Check directories
    if [ -d "stage0" ]; then
        print_success "stage0/ directory exists"
    else
        print_warning "stage0/ directory not found"
    fi

    if [ -d "stage1" ]; then
        print_success "stage1/ directory exists"
    else
        print_error "stage1/ directory not found"
    fi

    if [ -d "viewer" ]; then
        print_success "viewer/ directory exists"
    else
        print_warning "viewer/ directory not found"
    fi

    if [ -d "runpod-server" ]; then
        print_success "runpod-server/ directory exists"
    else
        print_warning "runpod-server/ directory not found"
    fi

    # Check key files
    if [ -f "Makefile" ]; then
        print_success "Makefile exists"
    else
        print_warning "Makefile not found"
    fi

    if [ -f "Dockerfile" ]; then
        print_success "Dockerfile exists"
    else
        print_warning "Dockerfile not found"
    fi

    if [ -f "README.md" ]; then
        print_success "README.md exists"
    else
        print_warning "README.md not found"
    fi
}

# Check Docker
check_docker() {
    print_header "Docker (Optional)"

    if ! command_exists docker; then
        print_warning "Docker not installed"
        print_info "Install from: https://www.docker.com/products/docker-desktop"
        return
    fi

    DOCKER_VERSION=$(docker --version | awk '{print $3}' | sed 's/,//')
    print_success "Docker $DOCKER_VERSION detected"

    # Check if Docker daemon is running
    if docker info >/dev/null 2>&1; then
        print_success "Docker daemon is running"
    else
        print_warning "Docker daemon is not running"
        print_info "Start Docker Desktop"
    fi
}

# Check GPU (if available)
check_gpu() {
    print_header "GPU Support (Optional)"

    if command_exists nvidia-smi; then
        print_success "NVIDIA drivers detected"

        GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
        GPU_MEMORY=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader | head -1)
        print_info "GPU: $GPU_NAME"
        print_info "Memory: $GPU_MEMORY"
    else
        print_info "No NVIDIA GPU detected (using CPU or cloud GPU)"
        print_info "SAM 3D Objects requires GPU - deploy to RunPod for GPU access"
    fi
}

# Check network connectivity
check_network() {
    print_header "Network Connectivity"

    # Check HuggingFace
    if curl -s --head --max-time 5 https://huggingface.co >/dev/null 2>&1; then
        print_success "HuggingFace is reachable"
    else
        print_warning "Cannot reach HuggingFace (check network)"
    fi

    # Check RunPod API if URL is set
    if [ -n "$RUNPOD_API_URL" ] && [ "$RUNPOD_API_URL" != "https://your-runpod-pod-id.runpod.net" ]; then
        if curl -s --head --max-time 5 "$RUNPOD_API_URL/health" >/dev/null 2>&1; then
            print_success "RunPod API is reachable"
        else
            print_warning "Cannot reach RunPod API at $RUNPOD_API_URL"
        fi
    fi
}

# Print summary
print_summary() {
    print_header "Validation Summary"

    if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
        echo -e "${GREEN}✓ All checks passed!${NC}"
        echo -e "Your environment is ready for development."
        echo ""
        echo "Next steps:"
        echo "  1. Activate virtual environment: source venv/bin/activate"
        echo "  2. Start development server: make dev"
        echo "  3. View available commands: make help"
        return 0
    elif [ $ERRORS -eq 0 ]; then
        echo -e "${YELLOW}⚠ $WARNINGS warning(s) found${NC}"
        echo -e "Your environment is mostly ready, but some optional components are missing."
        echo ""
        echo "You can proceed with development, but consider addressing the warnings above."
        return 0
    else
        echo -e "${RED}✗ $ERRORS error(s) and $WARNINGS warning(s) found${NC}"
        echo -e "Please fix the errors above before proceeding."
        echo ""
        echo "Run 'make install' or './install.sh' to set up your environment."
        return 1
    fi
}

# Main execution
main() {
    print_header "Text2Gaussian Environment Validation"

    check_python
    check_git
    check_env_vars
    check_packages
    check_structure
    check_docker
    check_gpu
    check_network

    echo ""
    print_summary
}

# Run main
main
