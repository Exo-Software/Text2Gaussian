#!/bin/bash
# SAM 3D Objects - RunPod Setup Script
#
# Usage:
#   HF_TOKEN=your_huggingface_token bash setup.sh
#
# Prerequisites:
#   - RunPod with A100 GPU (40GB or 80GB)
#   - Docker image: pytorch/pytorch:2.5.1-cuda12.1-cudnn9-devel
#   - Volume mounted at /workspace (75GB recommended)
#
# Expected layout:
#   /workspace/
#   ├── sam-3d-objects/    (cloned from Facebook)
#   ├── main.py            (FastAPI server)
#   ├── download_model.py  (checkpoint downloader)
#   ├── requirements.txt   (server deps)
#   └── setup.sh           (this script)

set -e

echo "=================================="
echo "SAM 3D Objects - RunPod Setup"
echo "=================================="

# Check for HF token
if [ -z "$HF_TOKEN" ]; then
    echo "Warning: HF_TOKEN not set. You'll need to download checkpoints manually."
    echo "Set it with: export HF_TOKEN=your_token"
fi

# Navigate to workspace
cd /workspace

# ============================================
# Step 1: Clone sam-3d-objects if not present
# ============================================
if [ ! -d "sam-3d-objects" ]; then
    echo ""
    echo "[1/5] Cloning sam-3d-objects repository..."
    git clone https://github.com/facebookresearch/sam-3d-objects.git
else
    echo ""
    echo "[1/5] sam-3d-objects already exists, skipping clone..."
fi

cd sam-3d-objects

# ============================================
# Step 2: Install system dependencies
# ============================================
echo ""
echo "[2/5] Installing system dependencies..."
apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    git \
    wget \
    && rm -rf /var/lib/apt/lists/*

# ============================================
# Step 3: Set pip index for PyTorch/CUDA wheels
# ============================================
echo ""
echo "[3/5] Configuring pip for CUDA 12.1 wheels..."
export PIP_EXTRA_INDEX_URL="https://pypi.ngc.nvidia.com https://download.pytorch.org/whl/cu121"
export PIP_FIND_LINKS="https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html"

# ============================================
# Step 4: Install sam3d-objects dependencies
# ============================================
echo ""
echo "[4/5] Installing sam3d-objects dependencies..."
echo "This will take 10-20 minutes..."

# Install core package
pip install -e '.[dev]' --no-cache-dir

# Install PyTorch3D (may take a while to compile)
echo "Installing PyTorch3D (compiling from source)..."
pip install -e '.[p3d]' --no-cache-dir

# Install inference dependencies
echo "Installing inference dependencies..."
pip install -e '.[inference]' --no-cache-dir

# Apply Hydra patch
echo "Applying Hydra patch..."
chmod +x ./patching/hydra
./patching/hydra || echo "Hydra patch may have already been applied"

# ============================================
# Step 5: Install FastAPI & download checkpoints
# ============================================
echo ""
echo "[5/5] Installing FastAPI server dependencies..."
cd /workspace

pip install -r requirements.txt --no-cache-dir

# Download model checkpoints
if [ -n "$HF_TOKEN" ]; then
    echo "Downloading model checkpoints..."
    python download_model.py --token "$HF_TOKEN"
else
    echo "Skipping checkpoint download (HF_TOKEN not set)"
    echo "Run manually: HF_TOKEN=xxx python download_model.py"
fi

# Create outputs directory
mkdir -p /workspace/outputs

echo ""
echo "=================================="
echo "Setup complete!"
echo "=================================="
echo ""
echo "To start the server:"
echo "  cd /workspace"
echo "  python main.py"
echo ""
echo "Server will be available at:"
echo "  http://0.0.0.0:8000"
echo ""
echo "API Endpoints:"
echo "  GET  /health   - Health check"
echo "  POST /generate - Generate 3D Gaussian from image + mask"
echo ""
