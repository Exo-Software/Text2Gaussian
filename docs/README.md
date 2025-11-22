# Text2Gaussian Documentation

Welcome to the Text2Gaussian documentation! This directory contains comprehensive guides for understanding, deploying, and using the Text2Gaussian system.

## Documentation Overview

### Getting Started

1. **[Main README](../README.md)** - Start here!
   - Project overview and features
   - Quick start guide
   - Installation instructions
   - Basic usage examples

2. **[Contributing Guide](../CONTRIBUTING.md)**
   - How to contribute to the project
   - Development setup
   - Code standards and best practices
   - Pull request process

### Technical Documentation

3. **[Architecture](ARCHITECTURE.md)** - Understand the system
   - System architecture and design
   - Component interaction
   - Data flow diagrams
   - Technology stack details
   - Performance considerations

4. **[Deployment Guide](DEPLOYMENT.md)** - Get it running
   - Local development setup
   - RunPod deployment (GPU)
   - Docker deployment
   - AWS infrastructure setup
   - Production considerations

5. **[API Reference](API.md)** - Use the API
   - Complete endpoint documentation
   - Request/response formats
   - Error handling
   - Code examples (Python, JavaScript)

### Component-Specific Docs

- **[stage1/README.md](../stage1/README.md)** - Text-to-image generation
- **[stage0/README.md](../stage0/README.md)** - Batch processing
- **[viewer/README.md](../viewer/README.md)** - 3D viewer

## Quick Links

### For Users

- **First time here?** → [Main README](../README.md#quick-start)
- **Want to generate images?** → [stage1 README](../stage1/README.md)
- **Need to deploy the server?** → [Deployment Guide](DEPLOYMENT.md)
- **Using the API?** → [API Reference](API.md)
- **Viewing 3D models?** → [Viewer README](../viewer/README.md)

### For Developers

- **Want to contribute?** → [Contributing Guide](../CONTRIBUTING.md)
- **Understanding the code?** → [Architecture](ARCHITECTURE.md)
- **Setting up dev environment?** → [Deployment Guide](DEPLOYMENT.md#local-development-setup)

### For Deployers

- **RunPod deployment?** → [Deployment: RunPod](DEPLOYMENT.md#runpod-deployment)
- **Docker deployment?** → [Deployment: Docker](DEPLOYMENT.md#docker-deployment)
- **AWS/Production setup?** → [Deployment: Production](DEPLOYMENT.md#production-considerations)

## Documentation Structure

```
Text2Gaussian/
├── README.md                   # Project overview & quick start
├── LICENSE                     # MIT License
├── CONTRIBUTING.md             # Contribution guidelines
│
├── docs/                       # Technical documentation
│   ├── README.md              # This file
│   ├── ARCHITECTURE.md        # System design & architecture
│   ├── DEPLOYMENT.md          # Deployment instructions
│   └── API.md                 # API reference
│
├── stage1/
│   └── README.md              # Image generation guide
│
├── stage0/
│   └── README.md              # Batch processing guide
│
└── viewer/
    └── README.md              # 3D viewer guide
```

## Common Tasks

### Generate a 3D Model from Text

```bash
# 1. Generate image (see stage1/README.md)
cd stage1
python generate.py "A vintage brass teapot"

# 2. Convert to 3D (see API.md)
curl -X POST "https://YOUR_RUNPOD_URL/generate" \
  -F "image=@output/LATEST_IMAGE.png" \
  -F "mask=@output/LATEST_IMAGE_mask.png" \
  --output teapot.ply

# 3. View (see viewer/README.md)
cd ../viewer
python serve.py
# Open browser and load teapot.ply
```

### Batch Process 100 Objects

```bash
# See stage0/README.md for details
cd stage0
python batch_generate.py --end-index 100
python batch_convert_to_3d.py --api-url https://YOUR_RUNPOD_URL/generate
```

### Deploy on RunPod

See [DEPLOYMENT.md](DEPLOYMENT.md#runpod-deployment) for complete instructions.

## Getting Help

### Troubleshooting

1. **Check the relevant README** for your component
2. **Search existing issues** on GitHub
3. **Review error messages** in the troubleshooting sections
4. **Check server health**: `curl https://YOUR_URL/health`

### Documentation Issues

- **Typos or errors?** → Open a PR with fixes
- **Missing information?** → Open an issue describing what's needed
- **Unclear explanations?** → Open an issue with questions

### Support Channels

- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: Questions and community support
- **Documentation PRs**: Improvements and corrections welcome

## Contributing to Documentation

We welcome documentation improvements! See [CONTRIBUTING.md](../CONTRIBUTING.md#documentation) for guidelines.

**Quick tips**:
- Use clear, concise language
- Include code examples
- Add screenshots where helpful
- Test all instructions
- Link to related documentation

## Documentation Roadmap

Planned additions:

- [ ] Video tutorials
- [ ] Jupyter notebook examples
- [ ] Performance tuning guide
- [ ] Advanced use cases
- [ ] FAQ section
- [ ] Multi-language support

Want to help? See [CONTRIBUTING.md](../CONTRIBUTING.md)!

## License

All documentation is licensed under MIT License - see [LICENSE](../LICENSE) for details.

---

**Need something specific?** Check the table of contents above or use GitHub search to find relevant sections.
