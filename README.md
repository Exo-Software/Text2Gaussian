# Text2Gaussian

![Text to 3D Pipeline](pipeline_graphic.gif)

Text → Image → 3D Gaussian Splat. ~17 seconds per model.

## How It Works

```
"A vintage brass teapot" → Gemini AI → SAM 3D Objects → .ply file (200K+ vertices)
```

## Setup

```bash
# Clone with submodules
git clone --recursive https://github.com/Exo-Software/Text2Gaussian.git
cd Text2Gaussian

# Install
./install.sh

# Add your keys to .env
GEMINI_API_KEY=...
HF_TOKEN=...
```

## Usage

**Generate images:**
```bash
cd stage1
python generate.py "A rustic copper teapot"
```

**Convert to 3D** (requires RunPod GPU):
```bash
curl -X POST "https://YOUR_RUNPOD_URL/generate" \
  -F "image=@image.png" \
  -F "mask=@mask.png" \
  --output model.ply
```

**View results:**
```bash
cd viewer && python serve.py
# Open http://localhost:8080/viewer/
```

## Requirements

- Python 3.11+
- [Gemini API key](https://aistudio.google.com/app/apikey)
- [HuggingFace token](https://huggingface.co/settings/tokens) with access to [facebook/sam-3d-objects](https://huggingface.co/facebook/sam-3d-objects)
- NVIDIA A100 GPU (via RunPod) for 3D conversion

## Project Structure

```
stage0/          # Batch generation pipeline
stage1/          # Text-to-image (Gemini)
runpod-server/   # Image-to-3D API (SAM 3D Objects)
viewer/          # Web-based 3D viewer
```

## Docs

- [Architecture](docs/ARCHITECTURE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [API Reference](docs/API.md)

## References

- [SAM 3D Objects](https://github.com/facebookresearch/sam-3d-objects) by Meta
- [Gaussian Splatting](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/)

## License

MIT. See [LICENSE](LICENSE).
