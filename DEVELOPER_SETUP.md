# Developer Setup - Text2Gaussian

**Complete guide to setting up Text2Gaussian for development.**

## Files Created for Developer Experience

This setup includes the following new files to streamline development:

### Core Setup Files

1. **install.sh** - Automated installation script
   - Checks prerequisites (Python 3.10+, Git)
   - Creates virtual environment
   - Installs dependencies
   - Initializes submodules
   - Sets up environment variables
   - Provides helpful error messages

2. **Makefile** - Developer convenience commands
   - `make help` - Show all available commands
   - `make install` - Run installation
   - `make setup` - Quick environment setup
   - `make dev` - Start development server
   - `make test` - Run tests
   - `make test-setup` - Verify installation
   - `make check-env` - Validate environment
   - `make download-models` - Download model weights
   - And many more...

3. **.env.example** - Environment variable template
   - Comprehensive list of all configuration options
   - Comments explaining each variable
   - Organized by category
   - Safe default values

4. **dev-requirements.txt** - Development dependencies
   - Code quality tools (black, flake8, isort)
   - Testing frameworks (pytest)
   - Type checking (mypy)
   - Debugging tools (ipdb, ipython)
   - Documentation tools (sphinx)

### Utility Scripts (scripts/)

5. **scripts/check-env.sh** - Environment validator
   - Checks Python version
   - Verifies Git setup
   - Validates environment variables
   - Tests package imports
   - Checks project structure
   - Verifies Docker (optional)
   - Tests network connectivity
   - Provides detailed error messages

6. **scripts/download-models.sh** - Model downloader
   - Downloads SAM 3D Objects checkpoints
   - Validates HF_TOKEN
   - Checks disk space
   - Provides progress updates
   - Handles errors gracefully

7. **scripts/test-setup.sh** - Setup verification
   - Runs comprehensive tests
   - Validates installation
   - Checks all dependencies
   - Tests Python syntax
   - Verifies network access
   - Provides detailed summary

8. **scripts/README.md** - Scripts documentation
   - Usage instructions
   - Script descriptions
   - Troubleshooting guide

### Documentation

9. **CONTRIBUTING.md** - Contribution guide
   - Quick start for contributors
   - Development setup
   - Project structure
   - Common tasks
   - Code style guidelines
   - Testing guide
   - Git workflow
   - Helpful tips

10. **QUICKSTART.md** - 5-minute setup guide
    - Prerequisites
    - Installation steps
    - Basic usage
    - Common commands
    - Troubleshooting
    - Next steps

11. **DEVELOPER_SETUP.md** (this file) - Complete developer reference

## Quick Start (30 seconds)

```bash
# Clone and install
git clone https://github.com/your-username/Text2Gaussian.git
cd Text2Gaussian
./install.sh

# Configure
cp .env.example .env
nano .env  # Add your API keys

# Verify
make test-setup

# Start developing
make dev
```

## Detailed Setup Guide

### 1. Prerequisites

Before starting, ensure you have:

- **Python 3.10+** - [Download](https://www.python.org/downloads/)
- **Git** - [Download](https://git-scm.com/)
- **10GB+ disk space** - For dependencies and models
- **Internet connection** - For downloading packages

Optional:
- **Docker** - For deployment testing
- **Make** - For convenience commands (included on macOS/Linux)
- **GPU** - For local 3D generation (or use RunPod)

### 2. Installation

#### Option A: Automated (Recommended)

```bash
./install.sh
```

This script will:
1. Check prerequisites
2. Create virtual environment
3. Install dependencies
4. Initialize submodules
5. Create .env file
6. Set up directories

#### Option B: Manual

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r stage1/requirements.txt
pip install -r dev-requirements.txt

# Initialize submodule
git submodule update --init --recursive

# Setup environment
cp .env.example .env
```

#### Option C: Using Make

```bash
make install
```

### 3. Configuration

Edit `.env` with your credentials:

```bash
nano .env  # or code .env, vim .env, etc.
```

Required:
- `HF_TOKEN` - [HuggingFace token](https://huggingface.co/settings/tokens)
- `GEMINI_API_KEY` - [Gemini API key](https://aistudio.google.com/app/apikey)
- `RUNPOD_API_URL` - RunPod URL (after deployment)

### 4. Verification

Verify your setup:

```bash
# Comprehensive environment check
make check-env

# Test installation
make test-setup

# Check project status
make status
```

All checks should pass or show only warnings for optional components.

### 5. Model Weights (Optional)

Download SAM 3D Objects model weights:

```bash
make download-models
```

This downloads ~15GB of model checkpoints. You can skip this for now if:
- You only need text-to-image generation
- You plan to use RunPod for 3D generation

## Development Workflow

### Daily Development

```bash
# 1. Activate environment
source venv/bin/activate

# 2. Start development server
make dev

# 3. Make changes to code
# ... edit files ...

# 4. Test changes
make test

# 5. Format code
make format

# 6. Check code style
make lint

# 7. Commit changes
git add .
git commit -m "feat: your description"
git push
```

### Common Tasks

#### Start Development Server (Gradio UI)

```bash
make dev
# Opens at http://localhost:7860
```

#### Run Batch Processing

```bash
# Generate images
make batch-generate

# Convert to 3D
make batch-convert
```

#### View 3D Models

```bash
make viewer
# Opens at http://localhost:8080
```

#### Clean Up

```bash
# Remove caches
make clean

# Remove everything (including venv)
make clean-all

# Remove outputs only
make clean-outputs
```

### Docker Development

```bash
# Build image
make docker-build

# Run locally (requires GPU)
make docker-run HF_TOKEN=your_token

# Open shell in container
make docker-shell
```

## Project Structure

```
Text2Gaussian/
├── install.sh              # Installation script
├── Makefile                # Developer commands
├── .env.example            # Environment template
├── .env                    # Your credentials (not in git)
├── dev-requirements.txt    # Dev dependencies
│
├── scripts/
│   ├── check-env.sh        # Validate environment
│   ├── download-models.sh  # Download models
│   ├── test-setup.sh       # Test installation
│   └── README.md           # Scripts docs
│
├── stage0/                 # Batch processing
│   ├── batch_generate.py   # Batch image gen
│   ├── batch_convert_to_3d.py  # Batch 3D
│   └── main200.json        # Prompt dataset
│
├── stage1/                 # Text-to-image
│   ├── generate.py         # CLI
│   ├── app.py              # Gradio UI
│   ├── requirements.txt    # Dependencies
│   └── src/                # Image clients
│
├── viewer/                 # 3D viewer
│   ├── serve.py            # Web server
│   └── index.html          # Viewer UI
│
├── runpod-server/          # GPU deployment
│   ├── main.py             # FastAPI server
│   ├── startup.sh          # RunPod startup
│   ├── download_model.py   # Model downloader
│   └── requirements.txt    # Server deps
│
└── sam-3d-objects/         # Submodule
    └── (Meta's model code)
```

## Makefile Commands Reference

### Setup & Installation
- `make help` - Show all commands
- `make install` - Run installation script
- `make setup` - Quick setup (venv + deps)
- `make check-env` - Validate environment
- `make download-models` - Download model weights
- `make test-setup` - Test installation

### Development
- `make dev` - Start Gradio UI
- `make viewer` - Start 3D viewer
- `make stage1` - Run CLI image generator
- `make batch-generate` - Batch image generation
- `make batch-convert` - Batch 3D conversion

### Testing & Quality
- `make test` - Run tests
- `make lint` - Check code style
- `make format` - Auto-format code

### Docker
- `make docker-build` - Build image
- `make docker-build-cached` - Build with cache
- `make docker-run` - Run container
- `make docker-push` - Push to ECR
- `make docker-shell` - Open shell

### Maintenance
- `make clean` - Remove caches
- `make clean-all` - Remove venv too
- `make clean-outputs` - Remove outputs
- `make update` - Update dependencies
- `make status` - Show project status

## Troubleshooting

### Installation Issues

#### "Python 3.10+ required"
```bash
# Check version
python3 --version

# Install Python 3.10+
# Visit: https://www.python.org/downloads/
```

#### "Virtual environment not found"
```bash
# Create venv
python3 -m venv venv

# Or use make
make setup
```

#### "Submodule not initialized"
```bash
git submodule update --init --recursive
```

### Environment Issues

#### "HF_TOKEN not set"
```bash
# 1. Get token from HuggingFace
# https://huggingface.co/settings/tokens

# 2. Request access to model
# https://huggingface.co/facebook/sam-3d-objects

# 3. Add to .env
echo "HF_TOKEN=your_token_here" >> .env
```

#### "Import errors"
```bash
# Reinstall dependencies
source venv/bin/activate
pip install -r stage1/requirements.txt
pip install -r dev-requirements.txt
```

### Runtime Issues

#### "Port already in use"
```bash
# Gradio (port 7860)
lsof -ti:7860 | xargs kill -9

# Viewer (port 8080)
lsof -ti:8080 | xargs kill -9
```

#### "CUDA not available"
SAM 3D Objects requires GPU. Options:
1. Deploy to RunPod (recommended)
2. Use cloud GPU provider
3. Focus on Stage 1 (text-to-image) development

### Docker Issues

#### "Docker daemon not running"
```bash
# Start Docker Desktop
open -a Docker
```

#### "Permission denied"
```bash
# Add user to docker group (Linux)
sudo usermod -aG docker $USER
```

## Best Practices

### Code Style

- **Black** for formatting (line length: 120)
- **isort** for import sorting
- **flake8** for linting
- Type hints for functions
- Docstrings for public APIs

```python
def generate_image(prompt: str, seed: int = 42) -> Image.Image:
    """Generate image from text prompt.

    Args:
        prompt: Text description
        seed: Random seed

    Returns:
        Generated PIL Image
    """
    pass
```

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/your-feature

# Make changes
# ... edit files ...

# Format and test
make format
make test

# Commit with conventional commits
git commit -m "feat: add new feature"
git commit -m "fix: correct bug"
git commit -m "docs: update readme"

# Push
git push origin feature/your-feature
```

### Testing

```bash
# Run all tests
make test

# Run specific test
pytest tests/test_generate.py

# With coverage
pytest --cov=stage1 tests/
```

## Getting Help

1. **Check documentation**
   - README.md
   - CONTRIBUTING.md
   - QUICKSTART.md
   - This file

2. **Run diagnostics**
   ```bash
   make check-env
   make test-setup
   make status
   ```

3. **Search issues**
   - GitHub Issues
   - GitHub Discussions

4. **Ask for help**
   - Open new issue
   - Include output of `make check-env`
   - Describe what you tried

## Additional Resources

- [SAM 3D Objects Paper](https://arxiv.org/abs/2511.16624)
- [Meta SAM3D Website](https://ai.meta.com/sam3d/)
- [RunPod Docs](https://docs.runpod.io/)
- [HuggingFace Hub](https://huggingface.co/docs/hub)
- [Python Virtual Environments](https://docs.python.org/3/tutorial/venv.html)
- [Make Tutorial](https://makefiletutorial.com/)

## What's Next?

After setup:

1. **Try the examples**
   ```bash
   make dev  # Open UI and generate an image
   ```

2. **Explore the code**
   - Stage 1: Text-to-image pipeline
   - Stage 0: Batch processing
   - Viewer: 3D visualization

3. **Deploy to RunPod**
   - Follow README.md deployment guide
   - Test 3D generation API

4. **Contribute**
   - Read CONTRIBUTING.md
   - Pick an issue
   - Submit a PR

---

**Happy coding!** If you run into issues, run `make check-env` first.
