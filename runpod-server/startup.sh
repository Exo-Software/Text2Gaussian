#!/bin/bash
# Startup script for Text2Gaussian on RunPod
# Copies files from /app to /workspace, installs CUDA deps, starts server

set -e

echo "=================================="
echo "Text2Gaussian Startup"
echo "=================================="

# Copy files from /app to /workspace if not present
if [ ! -f "/workspace/main.py" ]; then
    echo "First run - copying files to /workspace..."
    cp /app/main.py /workspace/
    cp /app/download_model.py /workspace/
    cp /app/requirements.txt /workspace/
    cp /app/startup.sh /workspace/

    # Copy or link sam-3d-objects
    if [ ! -d "/workspace/sam-3d-objects" ]; then
        echo "Linking sam-3d-objects..."
        ln -s /app/sam-3d-objects /workspace/sam-3d-objects
    fi

    mkdir -p /workspace/outputs
    echo "Files copied!"
fi

cd /workspace

# Check if CUDA deps are installed
if ! python -c "import pytorch3d" 2>/dev/null; then
    echo ""
    echo "Installing CUDA dependencies (first run only)..."
    echo "This takes 15-20 minutes..."

    cd /app/sam-3d-objects
    pip install --no-cache-dir -e '.[p3d]'
    pip install --no-cache-dir -e '.[inference]'

    echo "CUDA dependencies installed!"
fi

cd /workspace

# Download checkpoints if not present
if [ ! -f "/workspace/sam-3d-objects/checkpoints/hf/pipeline.yaml" ]; then
    echo ""
    echo "Checkpoints not found."
    if [ -n "$HF_TOKEN" ]; then
        echo "Downloading checkpoints..."
        python download_model.py --token "$HF_TOKEN"
    else
        echo "ERROR: HF_TOKEN not set!"
        echo "Set HF_TOKEN environment variable to download checkpoints."
        echo "Or run: HF_TOKEN=xxx python download_model.py"
        exit 1
    fi
fi

# Start server
echo ""
echo "=================================="
echo "Starting FastAPI server..."
echo "=================================="
exec python main.py
