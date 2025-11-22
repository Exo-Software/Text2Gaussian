# Text2Gaussian - Quick Start Guide

Get up and running with Text2Gaussian in 5 minutes.

## Prerequisites

Before you begin, ensure you have:

- **Python 3.10+** installed ([download](https://www.python.org/downloads/))
- **Git** installed ([download](https://git-scm.com/))
- **10GB+ free disk space** for dependencies and models

## Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/your-username/Text2Gaussian.git
cd Text2Gaussian
```

### Step 2: Run Installation Script

```bash
./install.sh
```

This will:
- Check prerequisites (Python, Git)
- Create virtual environment
- Install dependencies
- Initialize SAM 3D Objects submodule
- Create `.env` file from template

**Alternative (manual setup):**
```bash
make install
```

### Step 3: Configure Environment

Edit `.env` file with your credentials:

```bash
nano .env  # or use your preferred editor
```

**Required credentials:**

1. **HF_TOKEN** - HuggingFace token
   - Visit: https://huggingface.co/settings/tokens
   - Request access: https://huggingface.co/facebook/sam-3d-objects

2. **GEMINI_API_KEY** - Google Gemini API key
   - Visit: https://aistudio.google.com/app/apikey

3. **RUNPOD_API_URL** - RunPod pod URL (after deployment)
   - Deploy to RunPod first, then add the URL here

### Step 4: Activate Virtual Environment

```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

### Step 5: Verify Setup

```bash
make check-env
```

All checks should pass or show only warnings for optional components.

## Usage

### Text-to-Image Generation (Stage 1)

#### Option A: Web UI (Recommended)

```bash
make dev
```

Opens Gradio interface at http://localhost:7860

Features:
- Enter text prompt
- Generate image
- Remove background
- Download RGBA + mask

#### Option B: Command Line

```bash
cd stage1
python generate.py
```

Follow the interactive prompts.

### Batch Processing (Stage 0)

Generate multiple images from prompts list:

```bash
# Edit stage0/main200.json with your prompts
make batch-generate
```

Convert images to 3D models:

```bash
# Requires RUNPOD_API_URL to be set
make batch-convert
```

### 3D Viewer

View generated 3D models:

```bash
make viewer
```

Opens at http://localhost:8080

## RunPod Deployment (for 3D Generation)

SAM 3D Objects requires GPU. Deploy to RunPod for 3D generation:

### Option A: Pre-built Docker Image

1. Create RunPod pod:
   - GPU: A100 80GB (or 40GB)
   - Container Image: `535574334512.dkr.ecr.us-east-1.amazonaws.com/text2gaussian:latest`
   - Container Disk: 20GB
   - Volume Disk: 75GB

2. SSH into pod and start server:
   ```bash
   cd /workspace
   HF_TOKEN=your_token ./startup.sh
   ```

3. Copy the pod URL and add to `.env`:
   ```
   RUNPOD_API_URL=https://your-pod-id.runpod.net
   ```

### Option B: Build from Source

```bash
# Build Docker image
make docker-build

# Push to registry (requires AWS setup)
make docker-push
```

## Common Commands

```bash
make help              # Show all available commands
make dev               # Start development server
make viewer            # Start 3D viewer
make test              # Run tests
make lint              # Check code style
make format            # Auto-format code
make check-env         # Validate environment
make clean             # Remove caches
make status            # Show project status
```

## Project Structure

```
Text2Gaussian/
├── stage1/            # Text-to-image (local)
│   ├── app.py         # Gradio UI
│   └── generate.py    # CLI
├── stage0/            # Batch processing
│   ├── batch_generate.py    # Batch images
│   └── batch_convert_to_3d.py  # Batch 3D
├── viewer/            # 3D model viewer
├── runpod-server/     # GPU deployment
└── sam-3d-objects/    # Submodule
```

## Development Workflow

### 1. Make Changes

```bash
# Edit files
nano stage1/generate.py
```

### 2. Test Changes

```bash
make test
```

### 3. Format Code

```bash
make format
```

### 4. Commit

```bash
git add .
git commit -m "feat: your description"
git push
```

## Troubleshooting

### Import Errors

```bash
# Reinstall dependencies
source venv/bin/activate
pip install -r stage1/requirements.txt
pip install -r dev-requirements.txt
```

### Submodule Issues

```bash
git submodule update --init --recursive
```

### Environment Variables Not Loading

```bash
# Ensure .env exists
cp .env.example .env

# Edit with your credentials
nano .env

# Verify
make check-env
```

### HuggingFace Access Denied

1. Request access: https://huggingface.co/facebook/sam-3d-objects
2. Wait for approval (usually instant)
3. Create token: https://huggingface.co/settings/tokens
4. Add to `.env`: `HF_TOKEN=your_token`

### RunPod Connection Failed

1. Verify pod is running
2. Check `RUNPOD_API_URL` in `.env`
3. Test endpoint:
   ```bash
   curl https://your-pod-id.runpod.net/health
   ```

### Docker Build Fails

```bash
# Clean build
docker system prune -a

# Rebuild without cache
make docker-build
```

## Next Steps

1. **Read Documentation**
   - [README.md](README.md) - Project overview
   - [CONTRIBUTING.md](CONTRIBUTING.md) - Development guide

2. **Explore Examples**
   - Check `stage0/main200.json` for prompt examples
   - View `stage1/examples/` for sample outputs

3. **Deploy to Production**
   - Set up RunPod for GPU inference
   - Configure AWS for CI/CD (optional)

4. **Customize**
   - Modify prompts in `stage0/main200.json`
   - Adjust image generation settings
   - Tune 3D generation parameters

## Getting Help

- **Environment check**: `make check-env`
- **GitHub Issues**: Report bugs or request features
- **Documentation**: Check `README.md` and inline code comments

## Performance Notes

- **Text-to-Image**: ~5-10 seconds per image (local)
- **Background Removal**: ~2-3 seconds per image (local)
- **3D Generation**: ~17 seconds per model (A100 GPU)
- **Output Size**: ~15MB PLY files, 200K+ Gaussian vertices

## API Endpoints (RunPod)

Once deployed:

```bash
# Health check
curl https://your-pod.runpod.net/health

# Generate 3D Gaussian
curl -X POST "https://your-pod.runpod.net/generate" \
  -F "image=@photo.png" \
  -F "mask=@mask.png" \
  -F "seed=42" \
  --output result.ply

# Generate 3D Mesh
curl -X POST "https://your-pod.runpod.net/generate-mesh" \
  -F "image=@photo.png" \
  -F "mask=@mask.png" \
  --output result.glb
```

## Resources

- [SAM 3D Objects Paper](https://arxiv.org/abs/2511.16624)
- [Meta SAM3D Website](https://ai.meta.com/sam3d/)
- [RunPod Documentation](https://docs.runpod.io/)
- [HuggingFace Hub](https://huggingface.co/docs/hub)

---

**Ready to start developing!** Run `make dev` to launch the UI.
