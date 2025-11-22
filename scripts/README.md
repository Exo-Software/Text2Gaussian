# Scripts Directory

Utility scripts for Text2Gaussian development and deployment.

## Available Scripts

### check-env.sh

Validates your development environment setup.

```bash
./scripts/check-env.sh
```

**Checks:**
- Python version (3.10+)
- Git installation
- Virtual environment
- Environment variables (.env)
- Python packages
- Project structure
- Docker (optional)
- GPU availability (optional)
- Network connectivity

**Exit codes:**
- `0`: All checks passed or only warnings
- `1`: Critical errors found

### download-models.sh

Downloads required model weights from HuggingFace.

```bash
./scripts/download-models.sh
```

**Requirements:**
- HF_TOKEN environment variable (set in .env)
- ~20GB free disk space
- Active internet connection

**Downloads:**
- SAM 3D Objects checkpoints (~15GB)

**Note:** Other models (RMBG, MoGe, DINOv2) are auto-downloaded on first use.

## Usage

### Standalone

Scripts can be run directly:

```bash
# Make executable (if needed)
chmod +x scripts/*.sh

# Run
./scripts/check-env.sh
./scripts/download-models.sh
```

### Via Makefile

Recommended approach:

```bash
make check-env
make download-models
```

### From Root Directory

Always run from project root:

```bash
# Good
./scripts/check-env.sh

# Bad (will fail)
cd scripts && ./check-env.sh
```

## Adding New Scripts

When adding new utility scripts:

1. Place in `scripts/` directory
2. Make executable: `chmod +x scripts/your-script.sh`
3. Add shebang: `#!/bin/bash`
4. Use colors for output (see existing scripts)
5. Add to Makefile if appropriate
6. Document in this README

### Script Template

```bash
#!/bin/bash

# Description of what this script does

set -e

# Colors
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

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Main script logic
main() {
    print_info "Starting script..."
    # Your code here
    print_success "Done!"
}

main "$@"
```

## Troubleshooting

### Permission Denied

```bash
chmod +x scripts/*.sh
```

### Scripts Not Found

Ensure you're in the project root:

```bash
cd /path/to/Text2Gaussian
./scripts/check-env.sh
```

### Environment Variables Not Loaded

Scripts automatically load `.env` file. Ensure it exists:

```bash
cp .env.example .env
# Edit .env with your credentials
```

## Future Scripts

Potential additions:

- `scripts/setup-docker.sh` - Docker environment setup
- `scripts/deploy-runpod.sh` - Automated RunPod deployment
- `scripts/backup-outputs.sh` - Backup generated files
- `scripts/clean-cache.sh` - Clean model caches
- `scripts/run-benchmarks.sh` - Performance benchmarking
