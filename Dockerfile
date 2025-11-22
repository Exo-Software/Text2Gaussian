# Text2Gaussian - SAM 3D Objects FastAPI Server
# Base: PyTorch 2.5.1 + CUDA 12.1
FROM pytorch/pytorch:2.5.1-cuda12.1-cudnn9-devel

# Set environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV CONDA_PREFIX=/opt/conda
ENV PIP_EXTRA_INDEX_URL="https://pypi.ngc.nvidia.com https://download.pytorch.org/whl/cu121"
ENV PIP_FIND_LINKS="https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html"

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Use /app for image files (RunPod mounts volume to /workspace, overwriting it)
WORKDIR /app

# Clone SAM 3D Objects to /app
RUN git clone https://github.com/facebookresearch/sam-3d-objects.git

# Install sam3d-objects dependencies (non-CUDA parts only)
WORKDIR /app/sam-3d-objects
RUN pip install --no-cache-dir -e '.[dev]'
# Skip p3d and inference - they need CUDA to compile (pytorch3d, gsplat)
# These will be installed on first run via startup.sh

# Apply Hydra patch
RUN chmod +x ./patching/hydra && ./patching/hydra || true

# Copy server files to /app
WORKDIR /app
COPY runpod-server/main.py .
COPY runpod-server/download_model.py .
COPY runpod-server/requirements.txt .
COPY runpod-server/startup.sh .
RUN chmod +x startup.sh

# Install FastAPI server dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s \
    CMD curl -f http://localhost:8000/health || exit 1

# Working directory for runtime
WORKDIR /workspace

# Default command - run startup script (copies files, installs CUDA deps, starts server)
CMD ["/app/startup.sh"]
