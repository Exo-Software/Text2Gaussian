# Text2Gaussian Deployment Guide

This comprehensive guide covers all deployment scenarios for Text2Gaussian, from local development to production deployments on cloud platforms.

## Table of Contents

- [Overview](#overview)
- [Prerequisites](#prerequisites)
- [Local Development Setup](#local-development-setup)
- [RunPod Deployment](#runpod-deployment)
- [Docker Deployment](#docker-deployment)
- [AWS Deployment](#aws-deployment)
- [Production Considerations](#production-considerations)
- [Troubleshooting](#troubleshooting)

## Overview

Text2Gaussian consists of multiple components that can be deployed separately or together:

1. **Stage 1 (Image Generation)**: Can run locally or on any Python-capable machine
2. **RunPod Server (3D Generation)**: Requires GPU, typically deployed on RunPod
3. **Viewer**: Static web app, can be served anywhere
4. **Stage 0 (Batch Processing)**: Orchestration scripts, run locally

## Prerequisites

### Hardware Requirements

| Component | CPU | RAM | GPU | Storage |
|-----------|-----|-----|-----|---------|
| Stage 1 | 2+ cores | 4GB+ | None | 10GB |
| RunPod Server | 8+ cores | 32GB+ | A100 40/80GB | 100GB |
| Viewer | 1 core | 1GB | None | 1GB |

### Software Requirements

- **Python**: 3.11 or higher
- **Docker**: 20.10+ (for containerized deployment)
- **CUDA**: 12.1 (for GPU deployment)
- **Git**: For cloning repository

### API Keys and Accounts

- **Gemini API Key**: [Get from Google AI Studio](https://aistudio.google.com/app/apikey)
- **HuggingFace Account**: [Sign up](https://huggingface.co/join)
  - Request access to [facebook/sam-3d-objects](https://huggingface.co/facebook/sam-3d-objects)
  - Create a token with read access
- **RunPod Account**: [Sign up](https://www.runpod.io/) (for GPU hosting)
- **AWS Account**: Optional, for ECR/CodeBuild CI/CD

## Local Development Setup

Perfect for development and testing the image generation pipeline.

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/Text2Gaussian.git
cd Text2Gaussian
```

### 2. Set Up Stage 1 (Image Generation)

```bash
cd stage1

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cat > .env << EOF
GEMINI_API_KEY=your_gemini_api_key_here
DEFAULT_MODEL=gemini-2.5-flash-image
OUTPUT_DIR=output
GENERATE_MASKS=true
EOF

# Test image generation
python generate.py "A vintage brass teapot"

# Or start web UI
streamlit run app.py
```

**Expected Result**: Image and mask saved to `stage1/output/`

### 3. Set Up Viewer

```bash
cd ../viewer

# Start local server
python serve.py

# Open browser
open http://localhost:8080/viewer/
```

### 4. Test End-to-End (Requires RunPod Server)

```bash
# Generate image
cd ../stage1
python generate.py "A rustic wooden chair"

# Convert to 3D (replace URL with your RunPod server)
curl -X POST "https://YOUR_RUNPOD_URL/generate" \
  -F "image=@output/LATEST_IMAGE.png" \
  -F "mask=@output/LATEST_IMAGE_mask.png" \
  -F "seed=42" \
  --output chair.ply

# View
cd ../viewer
python serve.py
# Load chair.ply in browser
```

## RunPod Deployment

RunPod provides on-demand GPU instances ideal for the 3D generation server.

### Option A: Pre-built Docker Image (Recommended)

This method uses a pre-built Docker image with all dependencies.

#### Step 1: Build and Push Docker Image

First, you need to push the Docker image to a container registry accessible from RunPod.

**Using Docker Hub**:

```bash
# Build image
docker build -t your-dockerhub-username/text2gaussian:latest .

# Login to Docker Hub
docker login

# Push image
docker push your-dockerhub-username/text2gaussian:latest
```

**Using AWS ECR**:

```bash
# Get AWS account ID
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Create ECR repository
aws ecr create-repository --repository-name text2gaussian --region us-east-1

# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  $AWS_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Build and push
docker build -t text2gaussian:latest .
docker tag text2gaussian:latest \
  $AWS_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/text2gaussian:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/text2gaussian:latest
```

#### Step 2: Create RunPod Pod

1. **Log in to RunPod**: https://www.runpod.io/
2. **Navigate to Pods** → **+ Deploy**
3. **Select GPU**:
   - GPU Type: **A100 80GB** (recommended) or **A100 40GB**
   - Region: Choose closest to you
4. **Configure Pod**:
   - **Container Image**: `your-registry/text2gaussian:latest`
   - **Container Disk**: 20 GB
   - **Volume Disk**: 75 GB
   - **Expose HTTP Ports**: `8000`
   - **Environment Variables**:
     ```
     HF_TOKEN=your_huggingface_token
     PORT=8000
     ```
5. **Deploy Pod**

#### Step 3: Start Server

Once the pod is running:

```bash
# Connect via SSH (use RunPod's SSH command)
ssh root@YOUR_POD_IP -p YOUR_POD_PORT -i ~/.ssh/id_ed25519

# Navigate to workspace
cd /workspace

# Start server (HF_TOKEN can be set as env var or passed here)
HF_TOKEN=your_token ./startup.sh
```

**What `startup.sh` does**:
1. Copies files from Docker image to /workspace
2. Installs CUDA dependencies (first run only, ~15-20 min)
3. Downloads SAM 3D Objects checkpoints (~10GB)
4. Starts FastAPI server on port 8000

**Monitor logs**:
```bash
tail -f /workspace/outputs/*.log
```

#### Step 4: Test Server

Get your pod's public URL from RunPod dashboard:

```bash
# Health check
curl https://YOUR_RUNPOD_URL/health

# Expected response:
{
  "status": "ok",
  "model_loaded": true,
  "gpu": {
    "name": "NVIDIA A100-SXM4-80GB",
    "total_gb": 80.0,
    "allocated_gb": 12.5,
    "cached_gb": 0.5
  }
}
```

**Your server is now ready!** Save the URL for API calls.

### Option B: Manual Setup

For more control or troubleshooting.

#### Step 1: Create RunPod Pod

1. Create a pod with these settings:
   - **GPU**: A100 80GB or 40GB
   - **Template**: RunPod PyTorch 2.1+
   - **Volume**: 75 GB
   - **Expose HTTP Ports**: 8000

#### Step 2: Manual Installation

SSH into your pod:

```bash
cd /workspace

# Clone SAM 3D Objects
git clone https://github.com/facebookresearch/sam-3d-objects.git

# Clone Text2Gaussian (or upload files)
git clone https://github.com/YOUR_USERNAME/Text2Gaussian.git
cd Text2Gaussian/runpod-server

# Install system dependencies
apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1

# Set pip indexes for CUDA wheels
export PIP_EXTRA_INDEX_URL="https://pypi.ngc.nvidia.com https://download.pytorch.org/whl/cu121"
export PIP_FIND_LINKS="https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html"

# Install SAM 3D Objects
cd /workspace/sam-3d-objects
pip install -e '.[dev]' --no-cache-dir
pip install -e '.[p3d]' --no-cache-dir      # PyTorch3D (~15-20 min)
pip install -e '.[inference]' --no-cache-dir

# Apply Hydra patch
chmod +x ./patching/hydra
./patching/hydra || true

# Install FastAPI server
cd /workspace/Text2Gaussian/runpod-server
pip install -r requirements.txt

# Download model checkpoints
python download_model.py --token YOUR_HF_TOKEN

# Start server
python main.py
```

The server will start on http://0.0.0.0:8000

#### Step 3: Make Server Accessible

In RunPod dashboard:
- Note your pod's ID
- Use the proxy URL: `https://YOUR_POD_ID-8000.proxy.runpod.net`

Or set up a custom domain if you have one.

### Persistent Storage

RunPod volumes persist between pod restarts:

```bash
# Checkpoints are saved to:
/workspace/sam-3d-objects/checkpoints/hf/

# Output files (temporary):
/workspace/outputs/

# To save outputs permanently, sync to S3:
aws s3 sync /workspace/outputs/ s3://your-bucket/outputs/
```

## Docker Deployment

Deploy the server using Docker on any GPU-capable machine.

### Prerequisites

- NVIDIA GPU with CUDA 12.1 support
- NVIDIA Docker runtime installed
- Docker and docker-compose

### Install NVIDIA Docker Runtime

```bash
# Ubuntu/Debian
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# Test
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

### Build and Run

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/Text2Gaussian.git
cd Text2Gaussian

# Build image
docker build -t text2gaussian:latest .

# Run container
docker run -d \
  --name text2gaussian \
  --gpus all \
  -p 8000:8000 \
  -v $(pwd)/workspace:/workspace \
  -e HF_TOKEN=your_huggingface_token \
  text2gaussian:latest

# View logs
docker logs -f text2gaussian

# Check health
curl http://localhost:8000/health
```

### Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  text2gaussian:
    build: .
    container_name: text2gaussian
    restart: unless-stopped
    ports:
      - "8000:8000"
    volumes:
      - ./workspace:/workspace
    environment:
      - HF_TOKEN=${HF_TOKEN}
      - PORT=8000
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

Run with:

```bash
export HF_TOKEN=your_token
docker-compose up -d
docker-compose logs -f
```

## AWS Deployment

### AWS ECR + CodeBuild CI/CD

Automated Docker image builds and deployment.

#### Step 1: Set Up ECR Repository

```bash
# Create repository
aws ecr create-repository \
  --repository-name text2gaussian \
  --region us-east-1 \
  --image-scanning-configuration scanOnPush=true

# Get repository URI
export ECR_REPO=$(aws ecr describe-repositories \
  --repository-names text2gaussian \
  --query 'repositories[0].repositoryUri' \
  --output text)

echo "ECR Repository: $ECR_REPO"
```

#### Step 2: Create CodeBuild Project

```bash
# Create service role
aws iam create-role \
  --role-name CodeBuildServiceRole \
  --assume-role-policy-document file://codebuild-trust-policy.json

# Attach policies
aws iam attach-role-policy \
  --role-name CodeBuildServiceRole \
  --policy-arn arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser

# Create CodeBuild project
aws codebuild create-project \
  --cli-input-json file://codebuild-project.json
```

#### Step 3: Set Up S3 for Source Code

```bash
# Create S3 bucket
aws s3 mb s3://text2gaussian-builds

# Package source code
zip -r text2gaussian-source.zip . \
  -x "*.git*" \
  -x "sam-3d-objects/*" \
  -x "*.ply" \
  -x "stage0/output/*" \
  -x "stage1/output/*"

# Upload to S3
aws s3 cp text2gaussian-source.zip s3://text2gaussian-builds/
```

#### Step 4: Trigger Build

```bash
# Start build
aws codebuild start-build \
  --project-name text2gaussian-build

# Monitor build
aws codebuild batch-get-builds \
  --ids YOUR_BUILD_ID
```

The `buildspec.yml` file defines the build process:
1. Login to ECR
2. Build Docker image with `--no-cache`
3. Tag image
4. Push to ECR

#### Step 5: Deploy to RunPod

Use the ECR image URL in RunPod deployment (see RunPod section above).

### AWS ECS Deployment (Advanced)

For running on AWS infrastructure instead of RunPod:

**Note**: Requires GPU-enabled EC2 instances (g4dn, p3, p4d families).

```bash
# Create ECS cluster with GPU instances
# Create task definition with GPU requirements
# Create service with auto-scaling
```

See [AWS ECS GPU guide](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs-gpu.html) for details.

## Production Considerations

### High Availability

For production deployments:

1. **Multiple GPU Servers**: Deploy 2+ RunPod instances
2. **Load Balancer**: Use nginx or AWS ALB
3. **Health Checks**: Monitor `/health` endpoint
4. **Auto-Restart**: Use supervisord or systemd

Example nginx configuration:

```nginx
upstream text2gaussian_backend {
    least_conn;
    server runpod1.example.com:8000;
    server runpod2.example.com:8000;
    server runpod3.example.com:8000;
}

server {
    listen 80;
    server_name api.text2gaussian.com;

    location / {
        proxy_pass http://text2gaussian_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
        client_max_body_size 50M;
    }

    location /health {
        proxy_pass http://text2gaussian_backend/health;
        access_log off;
    }
}
```

### Security

1. **API Authentication**:
   ```python
   # Add to main.py
   from fastapi import Security, HTTPException
   from fastapi.security import HTTPBearer

   security = HTTPBearer()

   async def verify_token(credentials = Security(security)):
       if credentials.credentials != "your-secret-token":
           raise HTTPException(status_code=403)
       return credentials
   ```

2. **HTTPS/TLS**:
   - Use Let's Encrypt for SSL certificates
   - Configure nginx to terminate SSL

3. **Rate Limiting**:
   ```python
   from slowapi import Limiter
   from slowapi.util import get_remote_address

   limiter = Limiter(key_func=get_remote_address)
   app.state.limiter = limiter

   @app.post("/generate")
   @limiter.limit("10/minute")
   async def generate_gaussian(...):
       ...
   ```

4. **Network Security**:
   - Use VPC for private networking (if on AWS)
   - Restrict inbound ports (only 8000 and SSH)
   - Use security groups/firewall rules

### Monitoring

#### Prometheus + Grafana

```python
# Add to main.py
from prometheus_client import Counter, Histogram, make_asgi_app

REQUEST_COUNT = Counter('requests_total', 'Total requests', ['endpoint', 'status'])
REQUEST_DURATION = Histogram('request_duration_seconds', 'Request duration')

# Mount metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)
```

Configure Prometheus:

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'text2gaussian'
    scrape_interval: 15s
    static_configs:
      - targets: ['runpod1:8000', 'runpod2:8000']
```

#### CloudWatch (AWS)

```python
import boto3

cloudwatch = boto3.client('cloudwatch')

def log_metric(name, value, unit='Count'):
    cloudwatch.put_metric_data(
        Namespace='Text2Gaussian',
        MetricData=[{
            'MetricName': name,
            'Value': value,
            'Unit': unit
        }]
    )
```

### Cost Optimization

#### RunPod Costs

| GPU | On-Demand | Spot | Recommended For |
|-----|-----------|------|-----------------|
| A100 80GB | $1.89/hr | $0.79/hr | Production |
| A100 40GB | $1.39/hr | $0.69/hr | Development |

**Tips**:
- Use spot instances for batch processing
- Stop pods when not in use
- Use auto-scaling based on queue depth

#### AWS Costs

- **ECR**: $0.10/GB/month storage
- **S3**: $0.023/GB/month storage
- **CodeBuild**: $0.005/build minute

### Backup and Disaster Recovery

1. **Regular Backups**:
   ```bash
   # Backup checkpoints to S3
   aws s3 sync /workspace/sam-3d-objects/checkpoints/ \
     s3://text2gaussian-backups/checkpoints/

   # Automated with cron
   0 2 * * * /usr/local/bin/backup-to-s3.sh
   ```

2. **Configuration Backup**:
   ```bash
   # Backup environment and configs
   tar -czf config-backup.tar.gz \
     runpod-server/.env \
     stage1/.env \
     docker-compose.yml
   ```

3. **Disaster Recovery Plan**:
   - Keep Dockerfiles in version control
   - Document all deployment steps
   - Test recovery procedure monthly
   - Maintain list of dependencies and versions

## Troubleshooting

### Common Issues

#### 1. CUDA Out of Memory

**Symptoms**: `RuntimeError: CUDA out of memory`

**Solutions**:
```bash
# Check GPU memory
nvidia-smi

# Clear CUDA cache
python -c "import torch; torch.cuda.empty_cache()"

# Use A100 80GB instead of 40GB
# Reduce batch size (if implementing batching)
```

#### 2. Model Download Fails

**Symptoms**: `403 Forbidden` or `401 Unauthorized`

**Solutions**:
```bash
# Verify HF token
huggingface-cli whoami

# Request access to model
# https://huggingface.co/facebook/sam-3d-objects

# Re-download with correct token
HF_TOKEN=xxx python download_model.py --token $HF_TOKEN
```

#### 3. Docker Build Fails

**Symptoms**: `Failed to build pytorch3d`

**Solutions**:
```bash
# Use pre-built wheels
pip install pytorch3d -f https://dl.fbaipublicfiles.com/pytorch3d/packaging/wheels/py311_cu121_pyt251/download.html

# Or build with more memory
docker build --memory=8g --memory-swap=16g -t text2gaussian .

# Check CUDA version matches
nvcc --version  # Should be 12.1
```

#### 4. Server Not Accessible

**Symptoms**: Can't reach server URL

**Solutions**:
```bash
# Check server is running
curl http://localhost:8000/health

# Check port forwarding in RunPod
# Ensure port 8000 is exposed

# Check firewall
sudo ufw status
sudo ufw allow 8000/tcp

# Use correct URL format
# https://POD_ID-8000.proxy.runpod.net
```

#### 5. Slow Inference

**Symptoms**: >30 seconds per generation

**Solutions**:
- Ensure using A100, not lower-end GPU
- Check GPU utilization: `nvidia-smi`
- Monitor CPU/RAM: `htop`
- Check network bandwidth for large uploads
- Verify no other processes using GPU

### Debug Mode

Enable debug logging:

```python
# In main.py
import logging
logging.basicConfig(level=logging.DEBUG)

# Or via environment
export LOG_LEVEL=DEBUG
python main.py
```

### Health Check Script

```bash
#!/bin/bash
# health-check.sh

URL="https://YOUR_RUNPOD_URL"

# Check health endpoint
if curl -f "$URL/health" > /dev/null 2>&1; then
    echo "✓ Server is healthy"
else
    echo "✗ Server is down!"
    exit 1
fi

# Check generation works
curl -X POST "$URL/generate" \
  -F "image=@test_image.png" \
  -F "mask=@test_mask.png" \
  -F "seed=42" \
  -o test_output.ply

if [ -f test_output.ply ] && [ -s test_output.ply ]; then
    echo "✓ Generation working"
else
    echo "✗ Generation failed!"
    exit 1
fi
```

### Getting Help

If you encounter issues:

1. Check logs: `docker logs text2gaussian` or `tail -f /workspace/*.log`
2. Search GitHub issues
3. Open a new issue with:
   - System info (GPU, OS, Docker version)
   - Full error message and stack trace
   - Steps to reproduce
   - Relevant logs

---

For additional support, see:
- [Architecture Documentation](ARCHITECTURE.md)
- [API Reference](API.md)
- [Contributing Guide](../CONTRIBUTING.md)
