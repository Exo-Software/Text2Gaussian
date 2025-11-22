# Text2Gaussian Architecture

This document provides a comprehensive overview of the Text2Gaussian system architecture, component interaction, and technical implementation details.

## Table of Contents

- [System Overview](#system-overview)
- [Component Architecture](#component-architecture)
- [Data Flow](#data-flow)
- [Technology Stack](#technology-stack)
- [Design Decisions](#design-decisions)
- [Scalability](#scalability)
- [Security Considerations](#security-considerations)

## System Overview

Text2Gaussian is a distributed system that converts text descriptions into 3D Gaussian Splats through a multi-stage pipeline:

```
┌─────────────────────────────────────────────────────────────────┐
│                        Text2Gaussian Pipeline                    │
└─────────────────────────────────────────────────────────────────┘

┌──────────┐      ┌──────────┐      ┌──────────┐      ┌──────────┐
│  Stage 1 │      │  Stage 2 │      │ Stage 2  │      │  Viewer  │
│  Text to │─────▶│  Image + │─────▶│  3D Gen  │─────▶│  Web 3D  │
│  Image   │      │  Mask    │      │  Server  │      │  Display │
└──────────┘      └──────────┘      └──────────┘      └──────────┘
   Gemini         Auto-generated     SAM 3D Objects   Three.js +
   API            Masks              (RunPod GPU)     GaussianSplats3D
```

### High-Level Architecture

The system consists of four main components:

1. **Stage 1 (Image Generation)**: Converts text prompts to images using Gemini API
2. **Stage 0 (Batch Processing)**: Orchestrates batch generation and 3D conversion
3. **RunPod Server (3D Generation)**: GPU-accelerated 3D model generation
4. **Viewer (Visualization)**: Web-based 3D model viewer

## Component Architecture

### 1. Stage 1: Image Generation

**Location**: `stage1/`

**Purpose**: Generate high-quality images from text descriptions with automatic white backgrounds and optional mask generation.

#### Components

```
stage1/
├── src/
│   ├── gemini_client.py       # Gemini API client with retry logic
│   ├── bria_client.py          # Bria RMBG API client (optional)
│   ├── image_generator.py      # High-level generator orchestration
│   └── utils.py                # Utility functions
├── config/
│   └── settings.py             # Configuration management
├── generate.py                 # CLI interface
└── app.py                      # Streamlit web UI
```

#### Key Classes

**GeminiClient** (`gemini_client.py`)
```python
class GeminiClient:
    """
    Low-level client for Gemini API with automatic retries,
    rate limit handling, and error recovery.
    """
    - generate_image()          # Single image generation
    - _make_request()           # HTTP request with retries
    - _handle_rate_limit()      # Exponential backoff
```

**ImageGenerator** (`image_generator.py`)
```python
class ImageGenerator:
    """
    High-level orchestrator that combines image generation
    with optional mask generation.
    """
    - generate()                # Generate single image
    - generate_batch()          # Process multiple prompts
    - _ensure_white_background() # Auto-append background directive
    - _generate_mask()          # Create binary mask
```

#### Design Patterns

- **Dependency Injection**: Configuration injected via settings.py
- **Retry Pattern**: Exponential backoff for API failures
- **Strategy Pattern**: Pluggable mask generation (Bria RMBG or fallback)

#### API Integration

**Gemini API Flow**:
```
1. Construct prompt with white background directive
2. Send POST request to Gemini API
3. Poll for completion (async generation)
4. Download generated image
5. Save image + metadata
6. (Optional) Generate mask via Bria RMBG
```

**Configuration** (`.env`):
```bash
GEMINI_API_KEY=xxx                    # Required
DEFAULT_MODEL=gemini-2.5-flash-image  # Flash or Pro
BRIA_API_KEY=xxx                      # Optional for masks
GENERATE_MASKS=true                   # Enable mask generation
```

### 2. Stage 0: Batch Processing

**Location**: `stage0/`

**Purpose**: Orchestrate large-scale batch processing of prompts through the entire pipeline.

#### Components

```
stage0/
├── batch_generate.py          # Batch image generation
├── batch_convert_to_3d.py     # Batch 3D conversion
├── main200.json               # Example prompt dataset
├── output/                    # Generated images + masks
└── gaussians/                 # Generated 3D models
```

#### Key Scripts

**BatchImageGenerator** (`batch_generate.py`)
```python
class BatchImageGenerator:
    """
    Process multiple prompts from JSON file with progress
    tracking and error recovery.
    """
    - generate_batch()          # Main batch loop
    - generate_single()         # Single prompt handler
    - save_progress()           # Checkpoint progress
    - log_error()               # Error logging
```

**Batch3DConverter** (`batch_convert_to_3d.py`)
```python
class Batch3DConverter:
    """
    Convert image/mask pairs to 3D models via RunPod API.
    """
    - convert_batch()           # Main conversion loop
    - convert_to_3d()           # Single conversion
    - check_api_health()        # Server health check
```

#### Progress Tracking

Both batch processors maintain progress files:
- `batch_progress.json`: Current status, success/fail counts
- `batch_errors.log`: Detailed error logs
- **Resume Capability**: Automatic skip of completed items

### 3. RunPod Server: 3D Generation

**Location**: `runpod-server/`

**Purpose**: FastAPI server running SAM 3D Objects model on GPU for 3D generation.

#### Components

```
runpod-server/
├── main.py                    # FastAPI application
├── startup.sh                 # Docker entrypoint
├── setup.sh                   # Manual setup script
├── download_model.py          # HuggingFace checkpoint downloader
└── requirements.txt           # Python dependencies
```

#### Architecture

**FastAPI Application** (`main.py`):
```python
app = FastAPI(
    title="SAM 3D Objects API",
    version="1.1.0",
    lifespan=lifespan           # Model loading on startup
)

# Endpoints
@app.get("/health")             # Health check + GPU stats
@app.post("/generate")          # Image → .ply Gaussian Splat
@app.post("/generate-mesh")     # Image → .glb Mesh
@app.get("/stats")              # Processing statistics
```

#### Request Flow

```
1. Receive POST /generate with image + mask
2. Validate image format and dimensions
3. Process mask (binarize, resize if needed)
4. Acquire model lock (single inference at a time)
5. Run SAM 3D Objects inference:
   - 25 steps sparse structure generation
   - 25 steps structured latent refinement
6. Save Gaussian Splat to .ply file
7. Return FileResponse with cleanup task
8. Background: Delete temporary file
```

#### Model Loading

**Lazy Loading**:
- Model loaded on first request (or startup if successful)
- Downloaded from HuggingFace using `HF_TOKEN`
- Cached in `/workspace/sam-3d-objects/checkpoints/hf/`
- ~10GB checkpoint data

**Inference Configuration**:
```python
from inference import Inference

model = Inference(
    config_path="checkpoints/hf/pipeline.yaml",
    compile=False  # TorchScript compilation disabled
)

output = model(
    image=image_array,  # (H, W, 4) RGBA
    mask=mask_array,    # (H, W) binary
    seed=42             # Reproducibility
)
```

#### GPU Resource Management

- **Single Worker**: One inference at a time (model lock)
- **Memory Cleanup**: `torch.cuda.empty_cache()` after each request
- **VRAM Usage**: ~12-15GB for A100 during inference
- **Cleanup Tasks**: Background deletion of temporary files

### 4. Viewer: Web-Based 3D Visualization

**Location**: `viewer/`

**Purpose**: Interactive web viewer for Gaussian Splat models.

#### Components

```
viewer/
├── index.html                 # Main viewer UI
├── js/
│   └── viewer.js              # Viewer logic + controls
├── css/
│   └── style.css              # UI styling
└── serve.py                   # Local HTTP server with CORS
```

#### Technology Stack

- **Three.js**: 3D scene management, camera, lighting
- **GaussianSplats3D**: Gaussian splatting renderer
- **Vanilla JavaScript**: No build step required

#### Viewer Architecture

```javascript
class GaussianSplatViewer {
    constructor() {
        this.scene = new THREE.Scene();
        this.camera = new THREE.PerspectiveCamera(...);
        this.renderer = new THREE.WebGLRenderer(...);
        this.viewer = new GaussianSplats.Viewer(...);
    }

    async loadPLY(file) {
        // Load .ply file
        // Parse Gaussian splat data
        // Add to scene
        // Update camera
    }

    animate() {
        // Render loop
        // Auto-rotate if enabled
        // Update FPS counter
    }
}
```

#### Features

- **Drag-and-Drop**: Load .ply files from file system
- **Camera Controls**: OrbitControls for interaction
- **Quality Presets**: Low/Medium/High rendering quality
- **Auto-Rotate**: Configurable rotation speed
- **Screenshots**: PNG export of current view
- **FPS Monitoring**: Real-time performance tracking

## Data Flow

### End-to-End Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. Text Prompt                                                   │
│    "A vintage brass teapot with patina"                          │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. Image Generation (Stage 1)                                   │
│    Gemini API: gemini-2.5-flash-image                           │
│    Prompt: "A vintage brass teapot with patina, white background"│
│    Output: teapot.png (1024x1024 RGBA)                          │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. Mask Generation (Auto/Optional)                              │
│    Bria RMBG API or Auto-generated                              │
│    Output: teapot_mask.png (binary, white=object)               │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. Preprocessing (RunPod Server)                                │
│    - Validate image format (PNG/JPG)                            │
│    - Convert to RGBA if needed                                  │
│    - Binarize mask (threshold > 128)                            │
│    - Resize mask to match image dimensions                      │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. SAM 3D Objects Inference (GPU)                               │
│    ┌─────────────────────────────────────────────────────────┐ │
│    │ Step 1: Sparse Structure Flow (25 steps)                │ │
│    │ - Generate coarse 3D structure                          │ │
│    │ - Point cloud initialization                            │ │
│    └──────────────────────────┬──────────────────────────────┘ │
│                               │                                  │
│    ┌──────────────────────────▼──────────────────────────────┐ │
│    │ Step 2: Structured Latent Flow (25 steps)               │ │
│    │ - Refine Gaussian parameters                            │ │
│    │ - Optimize positions, scales, rotations, colors, opacity│ │
│    └──────────────────────────┬──────────────────────────────┘ │
│                               │                                  │
│    ┌──────────────────────────▼──────────────────────────────┐ │
│    │ Output: Gaussian Splat Representation                   │ │
│    │ - ~200K Gaussians                                       │ │
│    │ - Each: position (x,y,z), scale, rotation, color, alpha │ │
│    └─────────────────────────────────────────────────────────┘ │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. PLY File Generation                                          │
│    Format: Binary PLY with vertex properties                    │
│    Size: ~15MB                                                   │
│    Properties per vertex:                                       │
│    - x, y, z (position)                                         │
│    - nx, ny, nz (normal)                                        │
│    - f_dc_0, f_dc_1, f_dc_2 (color)                            │
│    - opacity                                                     │
│    - scale_0, scale_1, scale_2                                  │
│    - rot_0, rot_1, rot_2, rot_3 (quaternion)                   │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 7. Viewer Rendering                                             │
│    - Parse PLY file                                             │
│    - Load Gaussian data into GPU buffers                        │
│    - Render using splatting technique                           │
│    - Interactive camera controls                                │
└─────────────────────────────────────────────────────────────────┘
```

## Technology Stack

### Backend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Python | CPython | 3.11+ | Core runtime |
| FastAPI | FastAPI | 0.104+ | Web framework |
| PyTorch | PyTorch | 2.5.1 | Deep learning |
| CUDA | CUDA Toolkit | 12.1 | GPU acceleration |
| PyTorch3D | PyTorch3D | Latest | 3D operations |
| Uvicorn | Uvicorn | 0.24+ | ASGI server |

### AI/ML Models

| Model | Provider | Purpose | Size |
|-------|----------|---------|------|
| Gemini 2.5 Flash | Google | Image generation | API |
| Gemini 3 Pro | Google | High-quality images | API |
| SAM 3D Objects | Meta Research | 3D generation | ~10GB |
| Bria RMBG | Bria AI | Background removal | API |

### Frontend

| Component | Technology | Purpose |
|-----------|------------|---------|
| Three.js | Three.js r150+ | 3D rendering |
| GaussianSplats3D | @mkkellogg | Gaussian renderer |
| JavaScript | ES6+ | Viewer logic |
| HTML5/CSS3 | - | UI structure |

### Infrastructure

| Component | Technology | Purpose |
|-----------|------------|---------|
| Docker | Docker | Containerization |
| RunPod | GPU Cloud | GPU hosting |
| AWS ECR | Container Registry | Image storage |
| AWS CodeBuild | CI/CD | Automated builds |
| AWS S3 | Object Storage | Asset storage |

## Design Decisions

### 1. Why Two-Stage Pipeline?

**Decision**: Separate image generation and 3D conversion into distinct stages.

**Rationale**:
- **Flexibility**: Use any image generation backend (Gemini, DALL-E, SD, etc.)
- **Cost**: Image generation is cheap, 3D is expensive (GPU required)
- **Iteration**: Easy to regenerate images without 3D processing
- **Debugging**: Clear separation of concerns

### 2. Why FastAPI?

**Decision**: Use FastAPI for the 3D generation server.

**Rationale**:
- **Async Support**: Handle concurrent requests efficiently
- **Type Safety**: Automatic validation with Pydantic
- **Documentation**: Auto-generated OpenAPI/Swagger docs
- **Performance**: Fast, based on Starlette and Uvicorn
- **Easy Integration**: Simple file upload handling

### 3. Why Single Worker Model?

**Decision**: Process one 3D generation request at a time (model lock).

**Rationale**:
- **GPU Memory**: SAM 3D Objects uses 12-15GB VRAM
- **A100 Limits**: Even 80GB can't handle many concurrent inferences
- **Simplicity**: No complex batching or queue management
- **Predictability**: Consistent inference times

**Trade-off**: Lower throughput, but more stable and predictable.

### 4. Why Flow Matching vs Diffusion?

**Decision**: SAM 3D Objects uses Flow Matching algorithm.

**Advantages**:
- **Speed**: Faster than traditional diffusion (50 vs 100+ steps)
- **Quality**: Better results with fewer steps
- **Efficiency**: Straight-line paths vs curved trajectories
- **Stability**: More stable training and inference

### 5. Why Gaussian Splatting?

**Decision**: Use Gaussian Splats as 3D representation.

**Advantages**:
- **Quality**: High-quality rendering with novel view synthesis
- **Speed**: Real-time rendering in web browsers
- **Size**: Efficient representation (~15MB for 200K splats)
- **Compatibility**: Works with standard 3D viewers

**Comparison with alternatives**:

| Format | Quality | Size | Browser Support | Editing |
|--------|---------|------|-----------------|---------|
| Gaussian Splat | High | ~15MB | Yes (WebGL) | Limited |
| Mesh (.glb) | Medium | ~5MB | Yes (Three.js) | Easy |
| NeRF | Very High | Large | No (requires renderer) | No |
| Point Cloud | Low | ~10MB | Yes | Easy |

### 6. Why Docker for Deployment?

**Decision**: Provide pre-built Docker images for RunPod.

**Rationale**:
- **Reproducibility**: Same environment everywhere
- **Dependencies**: Complex CUDA/PyTorch3D setup automated
- **Versioning**: Tag images for different versions
- **Deployment**: One-command deployment on RunPod

## Scalability

### Current Limitations

1. **Single GPU Processing**: One request at a time
2. **No Queue System**: Requests handled synchronously
3. **No Caching**: Each request generates from scratch
4. **No Load Balancing**: Single server instance

### Scaling Strategies

#### Horizontal Scaling

```
┌──────────────┐
│ Load Balancer│
│   (nginx)    │
└──────┬───────┘
       │
       ├─────────┬─────────┬─────────┐
       │         │         │         │
       ▼         ▼         ▼         ▼
   ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐
   │GPU 1│   │GPU 2│   │GPU 3│   │GPU N│
   └─────┘   └─────┘   └─────┘   └─────┘
```

**Implementation**:
- Deploy multiple RunPod instances
- Use nginx or AWS ALB for load balancing
- Distribute requests across GPU servers

**Cost**: $1-2/hour per A100 GPU on RunPod

#### Queue-Based Processing

```
┌────────┐    ┌─────────┐    ┌────────┐    ┌─────────┐
│ Client │───▶│ Redis   │───▶│ Worker │───▶│ S3      │
│        │    │ Queue   │    │ (GPU)  │    │ Storage │
└────────┘    └─────────┘    └────────┘    └─────────┘
     │                             │             │
     │        ┌────────────────────┘             │
     │        │                                  │
     └────────┴──────────────────────────────────┘
              Poll for results
```

**Implementation**:
- Use Redis or SQS for job queue
- Workers pull from queue when available
- Store results in S3
- Client polls for completion

**Benefits**:
- Better GPU utilization
- Handle traffic spikes
- Retry failed jobs

#### Caching

**Strategy**: Cache generated 3D models by image hash

```python
def generate_with_cache(image_bytes, mask_bytes, seed):
    # Compute hash
    cache_key = hashlib.sha256(
        image_bytes + mask_bytes + str(seed).encode()
    ).hexdigest()

    # Check cache (S3 or Redis)
    if cached := cache.get(cache_key):
        return cached

    # Generate
    result = generate_3d(image_bytes, mask_bytes, seed)

    # Store in cache
    cache.set(cache_key, result, ttl=86400)

    return result
```

**Benefits**:
- Instant results for repeated requests
- Reduced GPU costs
- Better user experience

## Security Considerations

### API Security

**Current State**: No authentication

**Recommendations for Production**:

1. **API Keys**:
   ```python
   from fastapi import Security, HTTPException
   from fastapi.security import APIKeyHeader

   api_key_header = APIKeyHeader(name="X-API-Key")

   async def verify_api_key(api_key: str = Security(api_key_header)):
       if api_key not in valid_api_keys:
           raise HTTPException(status_code=403, detail="Invalid API key")
       return api_key
   ```

2. **Rate Limiting**:
   ```python
   from slowapi import Limiter
   from slowapi.util import get_remote_address

   limiter = Limiter(key_func=get_remote_address)

   @app.post("/generate")
   @limiter.limit("10/minute")
   async def generate_gaussian(...):
       ...
   ```

3. **Input Validation**:
   - Max file sizes (current: 2048x2048)
   - Supported formats (PNG, JPG, WEBP)
   - Content-type checking
   - Malware scanning for uploaded files

### Data Privacy

**Current Practices**:
- Temporary files deleted after download
- No logging of image content
- No persistent storage of user data

**Recommendations**:
- Encrypt files at rest (S3 encryption)
- Encrypt data in transit (HTTPS/TLS)
- Implement data retention policies
- GDPR compliance for EU users

### Infrastructure Security

**Docker**:
- Use official base images
- Scan for vulnerabilities
- Don't run as root
- Minimal attack surface

**AWS**:
- Use IAM roles (not keys)
- Enable VPC for private networking
- Enable CloudWatch logging
- Regular security audits

## Performance Optimizations

### Current Optimizations

1. **Model Compilation**: Disabled (TorchScript compilation unstable)
2. **Memory Cleanup**: `torch.cuda.empty_cache()` after each request
3. **File Streaming**: Use `FileResponse` for large PLY files
4. **Background Cleanup**: Delete temporary files async

### Future Optimizations

1. **Model Quantization**: Reduce model size and VRAM usage
2. **Batch Processing**: Group similar-sized images
3. **Mixed Precision**: Use FP16 for faster inference
4. **ONNX Export**: Export model to ONNX for faster inference
5. **Flash Attention**: Use flash attention for memory efficiency

## Monitoring and Observability

### Current Metrics

- `/health`: GPU status, VRAM usage
- `/stats`: Request counts, success rate, avg time

### Recommended Additions

1. **Prometheus Metrics**:
   ```python
   from prometheus_client import Counter, Histogram

   request_counter = Counter('requests_total', 'Total requests')
   request_duration = Histogram('request_duration_seconds', 'Request duration')
   ```

2. **Structured Logging**:
   ```python
   import structlog

   logger = structlog.get_logger()
   logger.info("inference_complete",
               request_id=request_id,
               duration=elapsed,
               gpu_memory=gpu_mem)
   ```

3. **Distributed Tracing**:
   - OpenTelemetry for end-to-end tracing
   - Track request flow across services
   - Identify bottlenecks

---

This architecture is designed to be simple, maintainable, and scalable. The modular design allows for easy replacement or enhancement of individual components without affecting the entire system.
