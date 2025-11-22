#!/bin/bash

# Test Setup Script for Text2Gaussian
# Runs a series of tests to verify the installation is working correctly

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

TESTS_PASSED=0
TESTS_FAILED=0

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

print_test() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
    ((TESTS_PASSED++))
}

print_fail() {
    echo -e "${RED}✗${NC} $1"
    ((TESTS_FAILED++))
}

print_skip() {
    echo -e "${YELLOW}○${NC} $1 (skipped)"
}

# Test: Python imports
test_python_imports() {
    print_test "Testing Python imports..."

    if [ ! -d "venv" ]; then
        print_skip "Virtual environment not found"
        return
    fi

    local PYTHON="venv/bin/python"

    # Test basic imports
    if $PYTHON -c "import sys; import os; import json" 2>/dev/null; then
        print_success "Standard library imports work"
    else
        print_fail "Standard library imports failed"
    fi

    # Test requests
    if $PYTHON -c "import requests" 2>/dev/null; then
        print_success "requests library available"
    else
        print_fail "requests library not available"
    fi

    # Test PIL
    if $PYTHON -c "from PIL import Image" 2>/dev/null; then
        print_success "Pillow (PIL) library available"
    else
        print_fail "Pillow (PIL) library not available"
    fi

    # Test python-dotenv
    if $PYTHON -c "from dotenv import load_dotenv" 2>/dev/null; then
        print_success "python-dotenv library available"
    else
        print_fail "python-dotenv library not available"
    fi
}

# Test: Environment file
test_env_file() {
    print_test "Testing environment configuration..."

    if [ -f ".env" ]; then
        print_success ".env file exists"

        # Load env
        export $(cat .env | grep -v '^#' | xargs) 2>/dev/null || true

        # Check HF_TOKEN
        if [ -n "$HF_TOKEN" ] && [ "$HF_TOKEN" != "your_huggingface_token_here" ]; then
            print_success "HF_TOKEN is configured"
        else
            print_fail "HF_TOKEN not configured in .env"
        fi

        # Check GEMINI_API_KEY
        if [ -n "$GEMINI_API_KEY" ] && [ "$GEMINI_API_KEY" != "your_gemini_api_key_here" ]; then
            print_success "GEMINI_API_KEY is configured"
        else
            print_fail "GEMINI_API_KEY not configured in .env"
        fi
    else
        print_fail ".env file not found"
        echo "  Run: cp .env.example .env"
    fi
}

# Test: Git submodules
test_submodules() {
    print_test "Testing git submodules..."

    if [ -d "sam-3d-objects/.git" ]; then
        print_success "sam-3d-objects submodule initialized"

        # Check if it has content
        if [ -f "sam-3d-objects/README.md" ]; then
            print_success "sam-3d-objects submodule has content"
        else
            print_fail "sam-3d-objects submodule is empty"
            echo "  Run: git submodule update --init --recursive"
        fi
    else
        print_fail "sam-3d-objects submodule not initialized"
        echo "  Run: git submodule update --init --recursive"
    fi
}

# Test: Project structure
test_structure() {
    print_test "Testing project structure..."

    # Required directories
    for dir in "stage0" "stage1" "viewer" "runpod-server" "scripts"; do
        if [ -d "$dir" ]; then
            print_success "$dir/ directory exists"
        else
            print_fail "$dir/ directory missing"
        fi
    done

    # Required files
    for file in "Makefile" "install.sh" ".env.example" "README.md"; do
        if [ -f "$file" ]; then
            print_success "$file exists"
        else
            print_fail "$file missing"
        fi
    done

    # Check executables
    if [ -x "install.sh" ]; then
        print_success "install.sh is executable"
    else
        print_fail "install.sh is not executable"
        echo "  Run: chmod +x install.sh"
    fi
}

# Test: Stage 1 scripts
test_stage1() {
    print_test "Testing Stage 1 (text-to-image)..."

    if [ -f "stage1/generate.py" ]; then
        print_success "stage1/generate.py exists"
    else
        print_fail "stage1/generate.py missing"
    fi

    if [ -f "stage1/app.py" ]; then
        print_success "stage1/app.py exists"
    else
        print_fail "stage1/app.py missing"
    fi

    if [ -d "stage1/src" ]; then
        print_success "stage1/src/ directory exists"
    else
        print_fail "stage1/src/ directory missing"
    fi

    # Test Python syntax
    if [ -d "venv" ]; then
        if venv/bin/python -m py_compile stage1/generate.py 2>/dev/null; then
            print_success "stage1/generate.py has valid syntax"
        else
            print_fail "stage1/generate.py has syntax errors"
        fi
    fi
}

# Test: Scripts directory
test_scripts() {
    print_test "Testing utility scripts..."

    for script in "check-env.sh" "download-models.sh"; do
        if [ -f "scripts/$script" ]; then
            if [ -x "scripts/$script" ]; then
                print_success "scripts/$script is executable"
            else
                print_fail "scripts/$script is not executable"
                echo "  Run: chmod +x scripts/$script"
            fi
        else
            print_fail "scripts/$script missing"
        fi
    done
}

# Test: Makefile targets
test_makefile() {
    print_test "Testing Makefile..."

    if [ ! -f "Makefile" ]; then
        print_fail "Makefile not found"
        return
    fi

    # Check for required targets
    local targets=("help" "install" "setup" "dev" "test" "clean" "check-env")

    for target in "${targets[@]}"; do
        if grep -q "^$target:" Makefile; then
            print_success "Makefile has '$target' target"
        else
            print_fail "Makefile missing '$target' target"
        fi
    done
}

# Test: Docker files
test_docker() {
    print_test "Testing Docker setup..."

    if [ -f "Dockerfile" ]; then
        print_success "Dockerfile exists"

        # Check if it's valid
        if grep -q "FROM pytorch/pytorch" Dockerfile; then
            print_success "Dockerfile uses PyTorch base image"
        else
            print_fail "Dockerfile doesn't use expected base image"
        fi
    else
        print_fail "Dockerfile missing"
    fi

    if [ -f ".dockerignore" ]; then
        print_success ".dockerignore exists"
    else
        print_skip ".dockerignore not found"
    fi
}

# Test: Network connectivity
test_network() {
    print_test "Testing network connectivity..."

    # Test HuggingFace
    if curl -s --head --max-time 5 https://huggingface.co >/dev/null 2>&1; then
        print_success "Can reach HuggingFace"
    else
        print_fail "Cannot reach HuggingFace"
        echo "  Check your internet connection"
    fi

    # Test Google (for Gemini API)
    if curl -s --head --max-time 5 https://generativelanguage.googleapis.com >/dev/null 2>&1; then
        print_success "Can reach Google AI APIs"
    else
        print_fail "Cannot reach Google AI APIs"
    fi
}

# Test: Python version
test_python_version() {
    print_test "Testing Python version..."

    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 10 ]; then
        print_success "Python $PYTHON_VERSION (3.10+ required)"
    else
        print_fail "Python $PYTHON_VERSION (3.10+ required)"
    fi
}

# Print summary
print_summary() {
    print_header "Test Summary"

    local TOTAL=$((TESTS_PASSED + TESTS_FAILED))

    echo -e "Total tests: ${BLUE}$TOTAL${NC}"
    echo -e "Passed: ${GREEN}$TESTS_PASSED${NC}"
    echo -e "Failed: ${RED}$TESTS_FAILED${NC}"
    echo ""

    if [ $TESTS_FAILED -eq 0 ]; then
        echo -e "${GREEN}✓ All tests passed!${NC}"
        echo ""
        echo "Your Text2Gaussian installation is working correctly."
        echo ""
        echo "Next steps:"
        echo "  1. Configure .env with your API keys"
        echo "  2. Run: make dev"
        echo "  3. Start generating 3D models!"
        return 0
    else
        echo -e "${RED}✗ Some tests failed${NC}"
        echo ""
        echo "Please fix the issues above and run again."
        echo ""
        echo "Helpful commands:"
        echo "  ./install.sh        - Re-run installation"
        echo "  make check-env      - Check environment"
        echo "  make help           - See all commands"
        return 1
    fi
}

# Main execution
main() {
    print_header "Text2Gaussian Setup Tests"

    test_python_version
    test_structure
    test_env_file
    test_submodules
    test_python_imports
    test_stage1
    test_scripts
    test_makefile
    test_docker
    test_network

    echo ""
    print_summary
}

# Run tests
main
