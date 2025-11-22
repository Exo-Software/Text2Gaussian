"""
SAM 3D Objects FastAPI Server
Converts single images to 3D Gaussian Splats (.ply)
"""

import os
import sys
import time
import logging
from datetime import datetime

# Fix CONDA_PREFIX if not set (needed by sam3d)
if "CONDA_PREFIX" not in os.environ:
    os.environ["CONDA_PREFIX"] = "/opt/conda"

import uuid
import asyncio
from pathlib import Path
from contextlib import asynccontextmanager

import torch
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from PIL import Image
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

# Add sam3d-objects to path
SAM3D_PATH = Path("/workspace/sam-3d-objects")
if not SAM3D_PATH.exists():
    SAM3D_PATH = Path("/app/sam-3d-objects")
sys.path.insert(0, str(SAM3D_PATH))
sys.path.insert(0, str(SAM3D_PATH / "notebook"))

# Global state
model = None
model_lock = asyncio.Lock()

# Stats tracking
stats = {
    "started_at": None,
    "requests_total": 0,
    "requests_success": 0,
    "requests_failed": 0,
    "total_inference_time": 0.0,
}

# Output directory
OUTPUT_DIR = Path("/workspace/outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

# Config
MAX_IMAGE_SIZE = 2048  # Max dimension
MIN_IMAGE_SIZE = 64    # Min dimension
SUPPORTED_FORMATS = {"PNG", "JPEG", "JPG", "WEBP"}


def load_model():
    """Load the SAM 3D Objects model."""
    global model
    from inference import Inference

    config_path = SAM3D_PATH / "checkpoints" / "hf" / "pipeline.yaml"

    if not config_path.exists():
        raise FileNotFoundError(
            f"Model config not found at {config_path}. "
            "Run download_model.py first to download checkpoints."
        )

    logger.info("Loading SAM 3D Objects model...")
    model = Inference(str(config_path), compile=False)
    logger.info("Model loaded successfully")
    return model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model on startup."""
    global model
    stats["started_at"] = datetime.now().isoformat()

    try:
        model = load_model()
    except Exception as e:
        logger.warning(f"Could not load model on startup: {e}")
        logger.info("Model will be loaded on first request")
    yield

    # Cleanup
    logger.info("Shutting down...")
    if model is not None:
        del model
        torch.cuda.empty_cache()


app = FastAPI(
    title="SAM 3D Objects API",
    description="Convert single images to 3D Gaussian Splats",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def validate_image(image_bytes: bytes, name: str) -> Image.Image:
    """Validate and open an image."""
    try:
        img = Image.open(io.BytesIO(image_bytes))
    except Exception as e:
        raise ValueError(f"Invalid {name}: could not open image - {e}")

    # Check format
    if img.format and img.format.upper() not in SUPPORTED_FORMATS:
        raise ValueError(f"Invalid {name}: unsupported format {img.format}")

    # Check dimensions
    w, h = img.size
    if w > MAX_IMAGE_SIZE or h > MAX_IMAGE_SIZE:
        raise ValueError(f"Invalid {name}: dimensions {w}x{h} exceed max {MAX_IMAGE_SIZE}")
    if w < MIN_IMAGE_SIZE or h < MIN_IMAGE_SIZE:
        raise ValueError(f"Invalid {name}: dimensions {w}x{h} below min {MIN_IMAGE_SIZE}")

    return img


def process_image(image_bytes: bytes) -> np.ndarray:
    """Process uploaded image to RGBA numpy array."""
    img = validate_image(image_bytes, "image")

    if img.mode != "RGBA":
        img = img.convert("RGBA")

    return np.array(img, dtype=np.uint8)


def process_mask(mask_bytes: bytes, target_size: tuple = None) -> np.ndarray:
    """Process uploaded mask to binary numpy array."""
    img = validate_image(mask_bytes, "mask")

    if img.mode != "L":
        img = img.convert("L")

    # Resize mask if needed
    if target_size and img.size != target_size:
        img = img.resize(target_size, Image.NEAREST)

    mask_array = np.array(img, dtype=np.uint8)

    # Binarize - model expects 0 or 1
    mask_array = (mask_array > 128).astype(np.uint8)

    # Validate mask has content
    if mask_array.sum() == 0:
        raise ValueError("Invalid mask: mask is empty (all black)")

    return mask_array


async def run_inference(image: np.ndarray, mask: np.ndarray, seed: int, request_id: str) -> tuple[Path, float]:
    """Run model inference and return path to output .ply file."""
    global model

    async with model_lock:
        if model is None:
            model = load_model()

        loop = asyncio.get_event_loop()

        def _inference():
            start = time.time()

            # Clear cache before inference
            torch.cuda.empty_cache()

            output = model(image, mask, seed=seed)

            output_path = OUTPUT_DIR / f"gs_{request_id}.ply"
            output["gs"].save_ply(str(output_path))

            elapsed = time.time() - start
            return output_path, elapsed

        output_path, elapsed = await loop.run_in_executor(None, _inference)

    return output_path, elapsed


def cleanup_file(path: Path):
    """Background task to cleanup temporary files."""
    try:
        if path.exists():
            path.unlink()
            logger.debug(f"Cleaned up {path.name}")
    except Exception as e:
        logger.error(f"Cleanup error for {path}: {e}")


@app.get("/")
async def root():
    """API info."""
    return {
        "name": "SAM 3D Objects API",
        "version": "1.1.0",
        "model_loaded": model is not None,
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check with GPU status."""
    gpu_available = torch.cuda.is_available()
    gpu_info = None

    if gpu_available:
        gpu_info = {
            "name": torch.cuda.get_device_name(0),
            "total_gb": round(torch.cuda.get_device_properties(0).total_memory / 1e9, 2),
            "allocated_gb": round(torch.cuda.memory_allocated(0) / 1e9, 2),
            "cached_gb": round(torch.cuda.memory_reserved(0) / 1e9, 2),
        }

    return {
        "status": "ok",
        "model_loaded": model is not None,
        "gpu": gpu_info,
    }


@app.get("/stats")
async def get_stats():
    """Get processing statistics."""
    avg_time = 0
    if stats["requests_success"] > 0:
        avg_time = round(stats["total_inference_time"] / stats["requests_success"], 2)

    return {
        **stats,
        "avg_inference_seconds": avg_time,
        "success_rate": round(stats["requests_success"] / max(stats["requests_total"], 1) * 100, 1),
    }


@app.post("/generate")
async def generate_gaussian(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(..., description="Input image (PNG/JPG)"),
    mask: UploadFile = File(..., description="Binary mask (white=object)"),
    seed: int = Form(default=42, description="Random seed"),
    cleanup: bool = Form(default=True, description="Delete file after download"),
):
    """Generate a 3D Gaussian Splat from an image and mask."""
    request_id = str(uuid.uuid4())[:8]
    stats["requests_total"] += 1

    logger.info(f"[{request_id}] Generate request - seed={seed}")

    if model is None:
        try:
            load_model()
        except Exception as e:
            stats["requests_failed"] += 1
            logger.error(f"[{request_id}] Model load failed: {e}")
            raise HTTPException(status_code=503, detail=f"Model not loaded: {e}")

    try:
        # Read files
        image_bytes = await image.read()
        mask_bytes = await mask.read()

        logger.info(f"[{request_id}] Processing image={len(image_bytes)} bytes, mask={len(mask_bytes)} bytes")

        # Process and validate
        image_array = process_image(image_bytes)
        mask_array = process_mask(mask_bytes, target_size=(image_array.shape[1], image_array.shape[0]))

        logger.info(f"[{request_id}] Image shape={image_array.shape}, mask pixels={mask_array.sum()}")

        # Run inference
        output_path, elapsed = await run_inference(image_array, mask_array, seed, request_id)

        if not output_path.exists():
            raise RuntimeError("Output file not created")

        file_size = output_path.stat().st_size
        stats["requests_success"] += 1
        stats["total_inference_time"] += elapsed

        logger.info(f"[{request_id}] Success - {elapsed:.1f}s, {file_size/1e6:.1f}MB")

        if cleanup:
            background_tasks.add_task(cleanup_file, output_path)

        return FileResponse(
            path=str(output_path),
            media_type="application/octet-stream",
            filename=f"gaussian_{request_id}.ply",
            headers={"X-Request-ID": request_id, "X-Inference-Time": f"{elapsed:.2f}"}
        )

    except ValueError as e:
        stats["requests_failed"] += 1
        logger.warning(f"[{request_id}] Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        stats["requests_failed"] += 1
        raise
    except Exception as e:
        stats["requests_failed"] += 1
        logger.error(f"[{request_id}] Inference failed: {e}")
        raise HTTPException(status_code=500, detail=f"Inference failed: {e}")


@app.post("/generate-mesh")
async def generate_mesh(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(...),
    mask: UploadFile = File(...),
    seed: int = Form(default=42),
    cleanup: bool = Form(default=True),
):
    """Generate a 3D Mesh (GLB) from an image and mask."""
    request_id = str(uuid.uuid4())[:8]
    stats["requests_total"] += 1

    logger.info(f"[{request_id}] Mesh request - seed={seed}")

    if model is None:
        try:
            load_model()
        except Exception as e:
            stats["requests_failed"] += 1
            raise HTTPException(status_code=503, detail=f"Model not loaded: {e}")

    try:
        image_bytes = await image.read()
        mask_bytes = await mask.read()

        image_array = process_image(image_bytes)
        mask_array = process_mask(mask_bytes, target_size=(image_array.shape[1], image_array.shape[0]))

        async with model_lock:
            loop = asyncio.get_event_loop()

            def _inference():
                start = time.time()
                torch.cuda.empty_cache()

                output = model(image_array, mask_array, seed=seed)

                if "mesh" not in output:
                    raise ValueError("Mesh output not available")

                output_path = OUTPUT_DIR / f"mesh_{request_id}.glb"
                output["mesh"].export(str(output_path))

                return output_path, time.time() - start

            output_path, elapsed = await loop.run_in_executor(None, _inference)

        stats["requests_success"] += 1
        stats["total_inference_time"] += elapsed
        logger.info(f"[{request_id}] Mesh success - {elapsed:.1f}s")

        if cleanup:
            background_tasks.add_task(cleanup_file, output_path)

        return FileResponse(
            path=str(output_path),
            media_type="model/gltf-binary",
            filename=f"mesh_{request_id}.glb",
            headers={"X-Request-ID": request_id}
        )

    except ValueError as e:
        stats["requests_failed"] += 1
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        stats["requests_failed"] += 1
        logger.error(f"[{request_id}] Mesh failed: {e}")
        raise HTTPException(status_code=500, detail=f"Inference failed: {e}")


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))

    logger.info(f"Starting server on port {port}")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        workers=1,
        access_log=False,  # We have custom logging
    )
