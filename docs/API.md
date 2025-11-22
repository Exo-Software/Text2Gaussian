# Text2Gaussian API Reference

Complete API documentation for the Text2Gaussian RunPod server.

## Table of Contents

- [Overview](#overview)
- [Base URL](#base-url)
- [Authentication](#authentication)
- [Endpoints](#endpoints)
  - [GET /](#get-)
  - [GET /health](#get-health)
  - [GET /stats](#get-stats)
  - [POST /generate](#post-generate)
  - [POST /generate-mesh](#post-generate-mesh)
- [Request/Response Formats](#requestresponse-formats)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [Code Examples](#code-examples)

## Overview

The Text2Gaussian API is a FastAPI-based REST API that converts 2D images with masks into 3D Gaussian Splats or Meshes using Meta's SAM 3D Objects model.

**API Version**: 1.1.0

**Technology Stack**:
- FastAPI 0.104+
- Uvicorn ASGI server
- PyTorch 2.5.1
- CUDA 12.1
- SAM 3D Objects model

## Base URL

The base URL depends on your deployment:

**RunPod Deployment**:
```
https://YOUR_POD_ID-8000.proxy.runpod.net
```

**Local/Docker Deployment**:
```
http://localhost:8000
```

**Production (with custom domain)**:
```
https://api.yourdomain.com
```

## Authentication

**Current Version**: No authentication required

**Recommendations for Production**:

Add API key authentication:

```python
# Example header-based authentication
headers = {
    "X-API-Key": "your-api-key-here"
}
```

See [DEPLOYMENT.md](DEPLOYMENT.md#security) for implementation details.

## Endpoints

### GET /

Get API information and status.

**URL**: `/`

**Method**: `GET`

**Success Response**:

```json
{
  "name": "SAM 3D Objects API",
  "version": "1.1.0",
  "model_loaded": true,
  "docs": "/docs"
}
```

**Response Fields**:
- `name` (string): API name
- `version` (string): API version
- `model_loaded` (boolean): Whether SAM 3D Objects model is loaded
- `docs` (string): URL to interactive API documentation

**Example**:

```bash
curl https://YOUR_RUNPOD_URL/
```

---

### GET /health

Health check endpoint with GPU status information.

**URL**: `/health`

**Method**: `GET`

**Success Response**:

```json
{
  "status": "ok",
  "model_loaded": true,
  "gpu": {
    "name": "NVIDIA A100-SXM4-80GB",
    "total_gb": 80.0,
    "allocated_gb": 12.5,
    "cached_gb": 0.8
  }
}
```

**Response Fields**:
- `status` (string): Overall health status ("ok" or "error")
- `model_loaded` (boolean): Whether the 3D generation model is loaded
- `gpu` (object, nullable): GPU information
  - `name` (string): GPU model name
  - `total_gb` (float): Total VRAM in GB
  - `allocated_gb` (float): Currently allocated VRAM in GB
  - `cached_gb` (float): Cached VRAM in GB

**Example**:

```bash
curl https://YOUR_RUNPOD_URL/health
```

**Use Cases**:
- Load balancer health checks
- Monitoring and alerting
- Pre-flight checks before sending requests
- Debugging VRAM issues

---

### GET /stats

Get processing statistics and performance metrics.

**URL**: `/stats`

**Method**: `GET`

**Success Response**:

```json
{
  "started_at": "2024-01-15T10:30:00.000Z",
  "requests_total": 1523,
  "requests_success": 1487,
  "requests_failed": 36,
  "total_inference_time": 25419.5,
  "avg_inference_seconds": 17.1,
  "success_rate": 97.6
}
```

**Response Fields**:
- `started_at` (string): ISO 8601 timestamp when server started
- `requests_total` (integer): Total number of requests received
- `requests_success` (integer): Number of successful generations
- `requests_failed` (integer): Number of failed requests
- `total_inference_time` (float): Cumulative inference time in seconds
- `avg_inference_seconds` (float): Average inference time per successful request
- `success_rate` (float): Success rate percentage

**Example**:

```bash
curl https://YOUR_RUNPOD_URL/stats
```

**Use Cases**:
- Performance monitoring
- Capacity planning
- Debugging slow inference
- Billing and usage tracking

---

### POST /generate

Generate a 3D Gaussian Splat (.ply) from an image and mask.

**URL**: `/generate`

**Method**: `POST`

**Content-Type**: `multipart/form-data`

**Request Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | File | Yes | Input image (PNG/JPG/WEBP) |
| `mask` | File | Yes | Binary mask (white=object, black=background) |
| `seed` | Integer | No | Random seed for reproducibility (default: 42) |
| `cleanup` | Boolean | No | Delete file after download (default: true) |

**Image Requirements**:
- **Formats**: PNG, JPEG, JPG, WEBP
- **Dimensions**: 64-2048 pixels (width and height)
- **Color Mode**: RGB or RGBA (will be converted to RGBA)
- **File Size**: < 50MB recommended

**Mask Requirements**:
- **Format**: PNG (grayscale or RGB)
- **Values**: Binary (0=background, 255=object)
- **Dimensions**: Will be resized to match image dimensions
- **Content**: Must not be entirely black (empty mask)

**Success Response**:

**Status Code**: `200 OK`

**Content-Type**: `application/octet-stream`

**Body**: Binary PLY file data

**Headers**:
- `Content-Disposition`: `attachment; filename="gaussian_<request-id>.ply"`
- `X-Request-ID`: Unique request identifier
- `X-Inference-Time`: Inference time in seconds (e.g., "17.23")

**PLY File Specifications**:
- **Format**: Binary PLY with Gaussian splat properties
- **Size**: ~15MB typical
- **Vertices**: ~200,000 Gaussians
- **Properties per vertex**:
  - Position: x, y, z
  - Normal: nx, ny, nz
  - Color: f_dc_0, f_dc_1, f_dc_2 (spherical harmonics)
  - Opacity: opacity
  - Scale: scale_0, scale_1, scale_2
  - Rotation: rot_0, rot_1, rot_2, rot_3 (quaternion)

**Error Responses**:

**400 Bad Request** - Invalid input:
```json
{
  "detail": "Invalid image: could not open image - file is corrupted"
}
```

**503 Service Unavailable** - Model not loaded:
```json
{
  "detail": "Model not loaded: checkpoint files missing"
}
```

**500 Internal Server Error** - Inference failed:
```json
{
  "detail": "Inference failed: CUDA out of memory"
}
```

**Examples**:

**cURL**:
```bash
curl -X POST "https://YOUR_RUNPOD_URL/generate" \
  -F "image=@photo.png" \
  -F "mask=@mask.png" \
  -F "seed=42" \
  --output result.ply
```

**Python**:
```python
import requests

url = "https://YOUR_RUNPOD_URL/generate"

with open("photo.png", "rb") as img, open("mask.png", "rb") as msk:
    files = {
        "image": ("photo.png", img, "image/png"),
        "mask": ("mask.png", msk, "image/png")
    }
    data = {
        "seed": 42,
        "cleanup": True
    }

    response = requests.post(url, files=files, data=data)

    if response.status_code == 200:
        with open("result.ply", "wb") as f:
            f.write(response.content)

        request_id = response.headers.get("X-Request-ID")
        inference_time = response.headers.get("X-Inference-Time")
        print(f"Success! Request ID: {request_id}")
        print(f"Inference time: {inference_time}s")
    else:
        print(f"Error: {response.status_code}")
        print(response.json())
```

**JavaScript (Node.js)**:
```javascript
const fs = require('fs');
const FormData = require('form-data');
const axios = require('axios');

const form = new FormData();
form.append('image', fs.createReadStream('photo.png'));
form.append('mask', fs.createReadStream('mask.png'));
form.append('seed', 42);

axios.post('https://YOUR_RUNPOD_URL/generate', form, {
  headers: form.getHeaders(),
  responseType: 'arraybuffer'
})
.then(response => {
  fs.writeFileSync('result.ply', response.data);
  console.log('Request ID:', response.headers['x-request-id']);
  console.log('Inference time:', response.headers['x-inference-time']);
})
.catch(error => {
  console.error('Error:', error.response?.data || error.message);
});
```

---

### POST /generate-mesh

Generate a 3D Mesh (.glb) from an image and mask.

**URL**: `/generate-mesh`

**Method**: `POST`

**Content-Type**: `multipart/form-data`

**Request Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | File | Yes | Input image (PNG/JPG/WEBP) |
| `mask` | File | Yes | Binary mask (white=object, black=background) |
| `seed` | Integer | No | Random seed for reproducibility (default: 42) |
| `cleanup` | Boolean | No | Delete file after download (default: true) |

**Success Response**:

**Status Code**: `200 OK`

**Content-Type**: `model/gltf-binary`

**Body**: Binary GLB file data

**Headers**:
- `Content-Disposition`: `attachment; filename="mesh_<request-id>.glb"`
- `X-Request-ID`: Unique request identifier

**GLB File Specifications**:
- **Format**: glTF 2.0 Binary (.glb)
- **Size**: ~5MB typical (smaller than PLY)
- **Content**: Textured 3D mesh
- **Compatibility**: Most 3D software (Blender, Unity, Three.js, etc.)

**Error Responses**:

Same as `/generate` endpoint, plus:

**400 Bad Request** - Mesh not available:
```json
{
  "detail": "Mesh output not available"
}
```

**Examples**:

**cURL**:
```bash
curl -X POST "https://YOUR_RUNPOD_URL/generate-mesh" \
  -F "image=@photo.png" \
  -F "mask=@mask.png" \
  -F "seed=42" \
  --output result.glb
```

**Python**:
```python
import requests

url = "https://YOUR_RUNPOD_URL/generate-mesh"

with open("photo.png", "rb") as img, open("mask.png", "rb") as msk:
    files = {
        "image": ("photo.png", img, "image/png"),
        "mask": ("mask.png", msk, "image/png")
    }
    data = {"seed": 42}

    response = requests.post(url, files=files, data=data)

    if response.status_code == 200:
        with open("result.glb", "wb") as f:
            f.write(response.content)
        print(f"Mesh saved! Size: {len(response.content) / 1024 / 1024:.1f}MB")
    else:
        print(f"Error: {response.json()}")
```

---

## Request/Response Formats

### Multipart Form Data

All POST endpoints use `multipart/form-data` for file uploads:

```http
POST /generate HTTP/1.1
Host: YOUR_RUNPOD_URL
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="image"; filename="photo.png"
Content-Type: image/png

[binary PNG data]
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="mask"; filename="mask.png"
Content-Type: image/png

[binary PNG data]
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="seed"

42
------WebKitFormBoundary7MA4YWxkTrZu0gW--
```

### Error Response Format

All errors return JSON with a `detail` field:

```json
{
  "detail": "Error message describing what went wrong"
}
```

HTTP status codes:
- `400`: Bad Request (invalid input)
- `403`: Forbidden (authentication failed, if enabled)
- `500`: Internal Server Error (server/model error)
- `503`: Service Unavailable (model not loaded)

## Error Handling

### Common Errors

#### Invalid Image Format

**Status**: 400

**Response**:
```json
{
  "detail": "Invalid image: unsupported format TIFF"
}
```

**Solution**: Use PNG, JPEG, or WEBP format

#### Image Too Large

**Status**: 400

**Response**:
```json
{
  "detail": "Invalid image: dimensions 4096x4096 exceed max 2048"
}
```

**Solution**: Resize image to 2048x2048 or smaller

#### Empty Mask

**Status**: 400

**Response**:
```json
{
  "detail": "Invalid mask: mask is empty (all black)"
}
```

**Solution**: Ensure mask has white pixels where the object is

#### Model Not Loaded

**Status**: 503

**Response**:
```json
{
  "detail": "Model not loaded: checkpoint files missing"
}
```

**Solution**:
- Wait for model to load (check logs)
- Verify HF_TOKEN is set
- Re-run `download_model.py`

#### CUDA Out of Memory

**Status**: 500

**Response**:
```json
{
  "detail": "Inference failed: CUDA out of memory"
}
```

**Solution**:
- Use A100 80GB instead of 40GB
- Wait for current request to complete
- Check GPU memory with `/health`

### Retry Logic

Recommended retry strategy:

```python
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def create_session_with_retries():
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["POST"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    return session

session = create_session_with_retries()
response = session.post(url, files=files, data=data, timeout=300)
```

## Rate Limiting

**Current Version**: No rate limiting

**Recommendations for Production**:

Implement rate limiting to prevent abuse:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/generate")
@limiter.limit("10/minute")
async def generate_gaussian(...):
    ...
```

**Recommended Limits**:
- **Free Tier**: 10 requests/minute, 100 requests/day
- **Paid Tier**: 60 requests/minute, unlimited daily
- **Enterprise**: Custom limits

## Code Examples

### Complete Python Example

```python
#!/usr/bin/env python3
"""
Complete example of using the Text2Gaussian API.
"""
import requests
from pathlib import Path
import sys

class Text2GaussianClient:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')

    def health_check(self):
        """Check if server is healthy."""
        response = requests.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()

    def generate_gaussian(
        self,
        image_path: str,
        mask_path: str,
        output_path: str,
        seed: int = 42
    ):
        """
        Generate 3D Gaussian Splat from image and mask.

        Args:
            image_path: Path to input image
            mask_path: Path to binary mask
            output_path: Path to save .ply file
            seed: Random seed for reproducibility

        Returns:
            Dict with request_id and inference_time
        """
        with open(image_path, 'rb') as img, open(mask_path, 'rb') as msk:
            files = {
                'image': (Path(image_path).name, img, 'image/png'),
                'mask': (Path(mask_path).name, msk, 'image/png')
            }
            data = {'seed': seed, 'cleanup': True}

            print(f"Sending request to {self.base_url}/generate...")
            response = requests.post(
                f"{self.base_url}/generate",
                files=files,
                data=data,
                timeout=300  # 5 minute timeout
            )

            response.raise_for_status()

            # Save PLY file
            with open(output_path, 'wb') as f:
                f.write(response.content)

            # Extract metadata from headers
            return {
                'request_id': response.headers.get('X-Request-ID'),
                'inference_time': float(response.headers.get('X-Inference-Time', 0)),
                'file_size': len(response.content)
            }

    def generate_mesh(
        self,
        image_path: str,
        mask_path: str,
        output_path: str,
        seed: int = 42
    ):
        """Generate 3D mesh (.glb) from image and mask."""
        with open(image_path, 'rb') as img, open(mask_path, 'rb') as msk:
            files = {
                'image': (Path(image_path).name, img, 'image/png'),
                'mask': (Path(mask_path).name, msk, 'image/png')
            }
            data = {'seed': seed}

            response = requests.post(
                f"{self.base_url}/generate-mesh",
                files=files,
                data=data,
                timeout=300
            )

            response.raise_for_status()

            with open(output_path, 'wb') as f:
                f.write(response.content)

            return {
                'request_id': response.headers.get('X-Request-ID'),
                'file_size': len(response.content)
            }

def main():
    # Configuration
    API_URL = "https://YOUR_RUNPOD_URL"
    IMAGE_PATH = "photo.png"
    MASK_PATH = "mask.png"
    OUTPUT_PATH = "result.ply"

    # Create client
    client = Text2GaussianClient(API_URL)

    # Health check
    try:
        health = client.health_check()
        print(f"✓ Server is healthy")
        print(f"  Model loaded: {health['model_loaded']}")
        if health['gpu']:
            print(f"  GPU: {health['gpu']['name']}")
            print(f"  VRAM: {health['gpu']['allocated_gb']:.1f}GB / {health['gpu']['total_gb']:.1f}GB")
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        sys.exit(1)

    # Generate Gaussian Splat
    try:
        result = client.generate_gaussian(
            image_path=IMAGE_PATH,
            mask_path=MASK_PATH,
            output_path=OUTPUT_PATH,
            seed=42
        )

        print(f"\n✓ Generation successful!")
        print(f"  Request ID: {result['request_id']}")
        print(f"  Inference time: {result['inference_time']:.1f}s")
        print(f"  File size: {result['file_size'] / 1024 / 1024:.1f}MB")
        print(f"  Saved to: {OUTPUT_PATH}")

    except requests.exceptions.HTTPError as e:
        print(f"✗ API error: {e}")
        if e.response:
            print(f"  {e.response.json()}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
```

### JavaScript/TypeScript Example

```typescript
// text2gaussian-client.ts
import axios, { AxiosInstance } from 'axios';
import FormData from 'form-data';
import fs from 'fs';

interface HealthResponse {
  status: string;
  model_loaded: boolean;
  gpu?: {
    name: string;
    total_gb: number;
    allocated_gb: number;
    cached_gb: number;
  };
}

interface GenerationResult {
  requestId: string;
  inferenceTime: number;
  fileSize: number;
  data: Buffer;
}

class Text2GaussianClient {
  private client: AxiosInstance;

  constructor(baseUrl: string) {
    this.client = axios.create({
      baseURL: baseUrl,
      timeout: 300000, // 5 minutes
    });
  }

  async healthCheck(): Promise<HealthResponse> {
    const response = await this.client.get<HealthResponse>('/health');
    return response.data;
  }

  async generateGaussian(
    imagePath: string,
    maskPath: string,
    seed: number = 42
  ): Promise<GenerationResult> {
    const form = new FormData();
    form.append('image', fs.createReadStream(imagePath));
    form.append('mask', fs.createReadStream(maskPath));
    form.append('seed', seed.toString());

    const response = await this.client.post('/generate', form, {
      headers: form.getHeaders(),
      responseType: 'arraybuffer',
    });

    return {
      requestId: response.headers['x-request-id'],
      inferenceTime: parseFloat(response.headers['x-inference-time'] || '0'),
      fileSize: response.data.length,
      data: Buffer.from(response.data),
    };
  }

  async generateMesh(
    imagePath: string,
    maskPath: string,
    seed: number = 42
  ): Promise<GenerationResult> {
    const form = new FormData();
    form.append('image', fs.createReadStream(imagePath));
    form.append('mask', fs.createReadStream(maskPath));
    form.append('seed', seed.toString());

    const response = await this.client.post('/generate-mesh', form, {
      headers: form.getHeaders(),
      responseType: 'arraybuffer',
    });

    return {
      requestId: response.headers['x-request-id'],
      inferenceTime: 0,
      fileSize: response.data.length,
      data: Buffer.from(response.data),
    };
  }
}

// Usage
async function main() {
  const client = new Text2GaussianClient('https://YOUR_RUNPOD_URL');

  // Health check
  const health = await client.healthCheck();
  console.log('✓ Server is healthy');
  console.log(`  Model loaded: ${health.model_loaded}`);

  // Generate
  const result = await client.generateGaussian(
    'photo.png',
    'mask.png',
    42
  );

  fs.writeFileSync('result.ply', result.data);
  console.log(`✓ Generated in ${result.inferenceTime}s`);
  console.log(`  File size: ${(result.fileSize / 1024 / 1024).toFixed(1)}MB`);
}

main().catch(console.error);
```

---

## Interactive API Documentation

The API provides interactive Swagger documentation:

**URL**: `https://YOUR_RUNPOD_URL/docs`

Features:
- Try endpoints directly in browser
- See request/response schemas
- Download OpenAPI specification
- Test with your own files

**Alternative ReDoc UI**: `https://YOUR_RUNPOD_URL/redoc`

---

For more information:
- [Architecture Documentation](ARCHITECTURE.md)
- [Deployment Guide](DEPLOYMENT.md)
- [Main README](../README.md)
