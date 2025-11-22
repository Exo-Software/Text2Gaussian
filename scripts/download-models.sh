#!/bin/bash

# Model Download Script for Text2Gaussian
# Downloads required model weights from HuggingFace

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Check for HF_TOKEN
check_token() {
    # Check .env file first
    if [ -f ".env" ]; then
        export $(cat .env | grep -v '^#' | grep HF_TOKEN | xargs) 2>/dev/null || true
    fi

    if [ -z "$HF_TOKEN" ]; then
        print_error "HF_TOKEN not set"
        echo ""
        echo "HuggingFace token is required to download SAM 3D Objects model weights."
        echo ""
        echo "To get a token:"
        echo "  1. Request access: https://huggingface.co/facebook/sam-3d-objects"
        echo "  2. Create token: https://huggingface.co/settings/tokens"
        echo "  3. Add to .env file: HF_TOKEN=your_token_here"
        echo ""
        echo "Or run this script with:"
        echo "  HF_TOKEN=your_token ./scripts/download-models.sh"
        exit 1
    fi

    print_success "HuggingFace token found"
}

# Download SAM 3D Objects checkpoints
download_sam3d() {
    print_header "SAM 3D Objects Model Weights"

    # Check if already downloaded
    if [ -f "sam-3d-objects/checkpoints/hf/pipeline.yaml" ]; then
        print_warning "SAM 3D Objects checkpoints already exist"
        read -p "Re-download? This will replace existing checkpoints. (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_info "Skipping download"
            return 0
        fi
    fi

    print_info "Downloading SAM 3D Objects checkpoints (~15GB)"
    print_info "This may take 15-30 minutes depending on your connection..."
    echo ""

    # Check if sam-3d-objects directory exists
    if [ ! -d "sam-3d-objects" ]; then
        print_error "sam-3d-objects directory not found"
        print_info "Run: git submodule update --init --recursive"
        exit 1
    fi

    # Determine download script location
    if [ -f "runpod-server/download_model.py" ]; then
        DOWNLOAD_SCRIPT="runpod-server/download_model.py"
    else
        print_error "download_model.py not found"
        exit 1
    fi

    # Activate virtual environment if it exists
    if [ -d "venv" ]; then
        print_info "Activating virtual environment..."
        source venv/bin/activate
    fi

    # Install huggingface-hub if needed
    if ! python3 -c "import huggingface_hub" 2>/dev/null; then
        print_info "Installing huggingface-hub..."
        pip install huggingface-hub
    fi

    # Create a temporary adapted version for local use
    print_info "Starting download..."

    # Create temp download script for local environment
    cat > /tmp/download_sam3d.py << 'EOFPYTHON'
#!/usr/bin/env python3
import os
import sys
import shutil
from pathlib import Path

try:
    from huggingface_hub import snapshot_download, login
except ImportError:
    print("Installing huggingface-hub...")
    os.system("pip install huggingface-hub")
    from huggingface_hub import snapshot_download, login

REPO_ID = "facebook/sam-3d-objects"
BASE_PATH = Path.cwd() / "sam-3d-objects"
CHECKPOINT_DIR = BASE_PATH / "checkpoints" / "hf"

def download_checkpoints(token):
    """Download model checkpoints from HuggingFace."""

    print(f"Logging in to HuggingFace...")
    login(token=token)

    download_dir = BASE_PATH / "checkpoints" / "hf-download"

    print(f"Downloading {REPO_ID}...")
    print(f"Destination: {CHECKPOINT_DIR}")
    print(f"This may take a while (~15GB)...")
    print("")

    try:
        snapshot_download(
            repo_id=REPO_ID,
            repo_type="model",
            local_dir=str(download_dir),
            max_workers=4,
        )
    except Exception as e:
        print(f"Download failed: {e}")
        print("")
        print("Make sure you have access to the model:")
        print("https://huggingface.co/facebook/sam-3d-objects")
        sys.exit(1)

    # Move checkpoints to correct location
    source_checkpoints = download_dir / "checkpoints"

    if source_checkpoints.exists():
        if CHECKPOINT_DIR.exists():
            print(f"Removing existing checkpoints...")
            shutil.rmtree(CHECKPOINT_DIR)

        print(f"Moving checkpoints to final location...")
        CHECKPOINT_DIR.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source_checkpoints), str(CHECKPOINT_DIR))
        shutil.rmtree(download_dir)
    else:
        if CHECKPOINT_DIR.exists():
            shutil.rmtree(CHECKPOINT_DIR)
        CHECKPOINT_DIR.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(download_dir), str(CHECKPOINT_DIR))

    # Verify download
    pipeline_yaml = CHECKPOINT_DIR / "pipeline.yaml"
    if pipeline_yaml.exists():
        print("")
        print("✓ Download complete!")
        print(f"Checkpoints saved to: {CHECKPOINT_DIR}")
    else:
        print("")
        print("⚠ Warning: pipeline.yaml not found")
        print(f"Contents of {CHECKPOINT_DIR}:")
        for item in CHECKPOINT_DIR.iterdir():
            print(f"  {item.name}")

if __name__ == "__main__":
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("Error: HF_TOKEN environment variable not set")
        sys.exit(1)
    download_checkpoints(token)
EOFPYTHON

    # Run download
    python3 /tmp/download_sam3d.py

    # Cleanup
    rm /tmp/download_sam3d.py

    print_success "SAM 3D Objects checkpoints downloaded"
}

# Download other models (optional)
download_optional_models() {
    print_header "Optional Model Downloads"

    print_info "The following models are optional and will be auto-downloaded when needed:"
    echo ""
    echo "  - RMBG (Background Removal): briaai/RMBG-1.4"
    echo "    Auto-downloaded by HuggingFace Transformers"
    echo ""
    echo "  - MoGe (Depth Estimation): microsoft/MoGe"
    echo "    Included in SAM 3D Objects dependencies"
    echo ""
    echo "  - DINOv2 (Feature Extraction): facebookresearch/dinov2"
    echo "    Auto-downloaded by torch.hub"
    echo ""

    print_info "These models will be cached in ~/.cache/ on first use"
    print_success "No action needed for optional models"
}

# Check disk space
check_disk_space() {
    print_header "Disk Space Check"

    # Get available disk space (in GB)
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        AVAIL=$(df -g . | tail -1 | awk '{print $4}')
    else
        # Linux
        AVAIL=$(df -BG . | tail -1 | awk '{print $4}' | sed 's/G//')
    fi

    REQUIRED=20

    if [ "$AVAIL" -lt "$REQUIRED" ]; then
        print_warning "Low disk space: ${AVAIL}GB available"
        print_info "Recommended: At least ${REQUIRED}GB free for model downloads"
        read -p "Continue anyway? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_info "Download cancelled"
            exit 0
        fi
    else
        print_success "${AVAIL}GB available (${REQUIRED}GB required)"
    fi
}

# Print summary
print_summary() {
    print_header "Download Complete"

    echo -e "${GREEN}Model weights are ready!${NC}"
    echo ""
    echo "Downloaded models:"

    if [ -f "sam-3d-objects/checkpoints/hf/pipeline.yaml" ]; then
        echo -e "  ${GREEN}✓${NC} SAM 3D Objects (~15GB)"
    else
        echo -e "  ${RED}✗${NC} SAM 3D Objects"
    fi

    echo ""
    echo "Next steps:"
    echo "  1. Verify environment: make check-env"
    echo "  2. Start development: make dev"
    echo "  3. Deploy to RunPod for GPU inference"
    echo ""
}

# Main execution
main() {
    print_header "Text2Gaussian - Model Download"

    echo "This script will download required model weights:"
    echo "  - SAM 3D Objects (~15GB) from HuggingFace"
    echo ""
    read -p "Continue? (Y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        print_info "Download cancelled"
        exit 0
    fi

    check_token
    check_disk_space
    download_sam3d
    download_optional_models
    print_summary
}

# Run main
main
