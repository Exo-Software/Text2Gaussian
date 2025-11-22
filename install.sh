#!/bin/bash

# Text2Gaussian Installation Script
# Automated setup for developers

set -e

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check Python version
check_python() {
    print_info "Checking Python installation..."

    if ! command_exists python3; then
        print_error "Python 3 is not installed"
        print_info "Please install Python 3.10 or higher from https://www.python.org/"
        exit 1
    fi

    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

    if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
        print_error "Python $PYTHON_VERSION is installed, but Python 3.10+ is required"
        print_info "Please upgrade Python from https://www.python.org/"
        exit 1
    fi

    print_success "Python $PYTHON_VERSION detected"
}

# Check git
check_git() {
    print_info "Checking Git installation..."

    if ! command_exists git; then
        print_error "Git is not installed"
        print_info "Please install Git from https://git-scm.com/"
        exit 1
    fi

    GIT_VERSION=$(git --version | awk '{print $3}')
    print_success "Git $GIT_VERSION detected"
}

# Check for optional dependencies
check_optional() {
    print_info "Checking optional dependencies..."

    if ! command_exists docker; then
        print_warning "Docker is not installed (optional for deployment)"
        print_info "Install Docker Desktop from https://www.docker.com/products/docker-desktop"
    else
        DOCKER_VERSION=$(docker --version | awk '{print $3}' | sed 's/,//')
        print_success "Docker $DOCKER_VERSION detected"
    fi

    if ! command_exists make; then
        print_warning "Make is not installed (optional for convenience commands)"
        if [[ "$OSTYPE" == "darwin"* ]]; then
            print_info "Install Xcode Command Line Tools: xcode-select --install"
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            print_info "Install build-essential: sudo apt-get install build-essential"
        fi
    else
        print_success "Make detected"
    fi
}

# Create virtual environment
setup_venv() {
    print_header "Setting up Python Virtual Environment"

    if [ -d "venv" ]; then
        print_warning "Virtual environment already exists"
        read -p "Do you want to recreate it? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            print_info "Removing old virtual environment..."
            rm -rf venv
        else
            print_info "Using existing virtual environment"
            return 0
        fi
    fi

    print_info "Creating virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"

    print_info "Activating virtual environment..."
    source venv/bin/activate

    print_info "Upgrading pip..."
    pip install --upgrade pip setuptools wheel
    print_success "Virtual environment ready"
}

# Install stage1 dependencies (text-to-image)
install_stage1() {
    print_header "Installing Stage 1 Dependencies (Text-to-Image)"

    if [ -f "stage1/requirements.txt" ]; then
        print_info "Installing stage1 requirements..."
        pip install -r stage1/requirements.txt
        print_success "Stage 1 dependencies installed"
    else
        print_warning "stage1/requirements.txt not found, skipping"
    fi
}

# Setup SAM 3D Objects submodule
setup_sam3d() {
    print_header "Setting up SAM 3D Objects Submodule"

    if [ -d "sam-3d-objects/.git" ]; then
        print_info "SAM 3D Objects submodule already initialized"
        print_info "Updating submodule..."
        git submodule update --init --recursive
    else
        print_info "Initializing SAM 3D Objects submodule..."
        git submodule update --init --recursive
    fi

    print_success "SAM 3D Objects submodule ready"

    # Install basic dependencies (non-CUDA)
    if [ -f "sam-3d-objects/requirements.txt" ]; then
        print_info "Installing SAM 3D Objects base dependencies..."
        print_warning "Note: CUDA dependencies (pytorch3d, gsplat) require GPU and will be installed separately"

        # Install only non-CUDA packages for development
        cd sam-3d-objects
        pip install -e . || print_warning "Some packages may require CUDA - this is expected"
        cd ..

        print_success "Base dependencies installed"
    fi
}

# Setup development dependencies
install_dev_deps() {
    print_header "Installing Development Dependencies"

    if [ -f "dev-requirements.txt" ]; then
        print_info "Installing development dependencies..."
        pip install -r dev-requirements.txt
        print_success "Development dependencies installed"
    else
        print_warning "dev-requirements.txt not found, skipping"
    fi
}

# Setup environment variables
setup_env() {
    print_header "Setting up Environment Variables"

    if [ -f ".env" ]; then
        print_warning ".env file already exists"
        print_info "Please review and update it with your credentials"
    else
        if [ -f ".env.example" ]; then
            print_info "Creating .env file from template..."
            cp .env.example .env
            print_success ".env file created"
            print_warning "IMPORTANT: Edit .env file with your API keys and credentials"
            print_info "Required: HF_TOKEN, GEMINI_API_KEY, RUNPOD_API_URL"
        else
            print_warning ".env.example not found, creating basic .env file..."
            cat > .env << 'EOF'
# HuggingFace Token (required for SAM 3D Objects model access)
HF_TOKEN=your_huggingface_token_here

# Gemini API Key (required for text-to-image generation)
GEMINI_API_KEY=your_gemini_api_key_here

# RunPod API URL (required for 3D generation)
RUNPOD_API_URL=https://your-runpod-pod-id.runpod.net

# Optional: Override default settings
# SEED=42
# NUM_INFERENCE_STEPS=50
EOF
            print_success ".env file created"
            print_warning "IMPORTANT: Edit .env file with your API keys and credentials"
        fi
    fi
}

# Create necessary directories
setup_directories() {
    print_header "Creating Project Directories"

    print_info "Creating output directories..."
    mkdir -p stage0/output
    mkdir -p stage0/gaussians
    mkdir -p stage1/output
    mkdir -p viewer/gaussians

    print_success "Directories created"
}

# Print next steps
print_next_steps() {
    print_header "Installation Complete!"

    echo -e "${GREEN}Next Steps:${NC}"
    echo ""
    echo "1. Activate the virtual environment:"
    echo -e "   ${BLUE}source venv/bin/activate${NC}"
    echo ""
    echo "2. Configure your environment variables:"
    echo -e "   ${BLUE}nano .env${NC}  (or your preferred editor)"
    echo ""
    echo "   Required credentials:"
    echo "   - HF_TOKEN: HuggingFace token for SAM 3D Objects access"
    echo "   - GEMINI_API_KEY: Google Gemini API key for image generation"
    echo "   - RUNPOD_API_URL: RunPod pod URL for 3D generation"
    echo ""
    echo "3. Verify your environment:"
    echo -e "   ${BLUE}make check-env${NC}  (or ./scripts/check-env.sh)"
    echo ""
    echo "4. Download model weights (if needed):"
    echo -e "   ${BLUE}make download-models${NC}  (or ./scripts/download-models.sh)"
    echo ""
    echo "5. Start developing:"
    echo -e "   ${BLUE}make dev${NC}         - Start development server (stage1)"
    echo -e "   ${BLUE}make viewer${NC}      - Start 3D viewer"
    echo -e "   ${BLUE}make test${NC}        - Run tests"
    echo ""
    echo -e "${YELLOW}Documentation:${NC}"
    echo "   - README.md: Project overview and deployment"
    echo "   - stage1/README.md: Text-to-image pipeline"
    echo "   - stage0/README.md: Batch processing"
    echo ""
    echo -e "${GREEN}Happy coding!${NC}"
    echo ""
}

# Main installation flow
main() {
    print_header "Text2Gaussian Installation"

    echo "This script will set up the Text2Gaussian development environment."
    echo "It will:"
    echo "  - Check for required dependencies (Python 3.10+, Git)"
    echo "  - Create a Python virtual environment"
    echo "  - Install project dependencies"
    echo "  - Setup SAM 3D Objects submodule"
    echo "  - Create .env configuration file"
    echo ""
    read -p "Continue with installation? (Y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        print_info "Installation cancelled"
        exit 0
    fi

    # Check prerequisites
    print_header "Checking Prerequisites"
    check_python
    check_git
    check_optional

    # Setup
    setup_venv
    setup_directories
    install_stage1
    setup_sam3d
    install_dev_deps
    setup_env

    # Done
    print_next_steps
}

# Run main installation
main
