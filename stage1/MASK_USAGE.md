# Mask Generation - Usage Guide

## Overview

Generate binary masks (object=white, background=black) for each image using Bria's RMBG 2.0 API. Perfect for Text2Gaussian 3D reconstruction and game asset pipelines!

## Setup

### 1. Get Bria API Key

1. Sign up at https://platform.bria.ai
2. Get your API token from the dashboard
3. Free tier: 500 API calls/month

### 2. Add API Key to .env

Edit `.env` file:
```bash
BRIA_API_KEY=your_api_key_here
```

### 3. Test Setup

```bash
python check_api.py
```

This verifies your Gemini API key is working. Bria will be tested when you generate your first mask.

## Usage

### Web UI

```bash
streamlit run app.py
```

1. Check **"Generate Mask"** checkbox in sidebar
2. Enter your prompt (e.g., "Medieval fantasy sword")
3. Click "Generate Image"
4. View original + mask side-by-side
5. Download both images

### Command Line

```bash
# Single image with mask
python generate.py "Medieval fantasy sword" --mask

# Batch - all 20 objects with masks
python generate.py --batch examples/prompts.txt --mask

# High quality Pro model + masks
python generate.py "Golden crown" --model pro --mask
```

### Python API

```python
from src.image_generator import ImageGenerator

# Initialize with mask generation enabled
generator = ImageGenerator(
    model='pro',
    generate_masks=True
)

# Generate image + mask
results = generator.generate("Crystal potion bottle")

# Access results
print(results[0]['path'])         # Original image path
print(results[0]['mask_path'])    # Mask path
```

## Output Files

For each generation:

```
output/
  20241122_120000_sword.png        # Original (white background)
  20241122_120000_sword_mask.png   # Binary mask (object=white, bg=black)
  20241122_120000_sword.json       # Metadata
```

### Metadata Example

```json
{
  "prompt": "Medieval fantasy sword with ornate handle, white background",
  "model": "gemini-3-pro-image-preview",
  "has_mask": true,
  "mask_path": "output/20241122_120000_sword_mask.png",
  "mask_method": "bria_rmbg_2.0",
  "generation_time_seconds": 25.3
}
```

## How It Works

1. **Generate Image** with Gemini Pro (white background)
2. **Send to Bria API** for background removal
3. **Receive Alpha Matte** (transparency levels 0-255)
4. **Convert to Binary Mask**:
   - Alpha > 128 → WHITE (255) = object
   - Alpha ≤ 128 → BLACK (0) = background
5. **Save Both Files** (original + mask)

## Use Cases

### Text2Gaussian (3D Reconstruction)
```bash
# Generate 20 game assets with masks
python generate.py --batch examples/prompts.txt --mask

# Use masks for 3D reconstruction pipeline
# Masks help isolate objects for better 3D models
```

### Game Development
```bash
# Perfect for Unity/Unreal asset import
python generate.py "Stone statue of guardian lion" --mask

# Mask helps with:
# - Collision detection
# - LOD generation
# - Texture mapping
```

### Training Data
```python
# Generate training data for segmentation models
generator = ImageGenerator(generate_masks=True)

objects = ["apple", "sword", "crown", "bottle", "chair"]
for obj in objects:
    generator.generate(f"Realistic {obj}")
# Creates paired image + ground truth mask
```

## Error Handling

### No Bria API Key
```
Warning: Bria API key is required...
Mask generation will be disabled.
```
**Fix**: Add BRIA_API_KEY to `.env` file

### Rate Limit Exceeded
```
Warning: Mask generation failed: Bria API rate limit exceeded.
Continuing without mask...
```
**Fix**: Wait a few minutes. Free tier: 500 calls/month

### API Error
```
Warning: Mask generation failed: [error message]
Continuing without mask...
```
The image is still saved, just without the mask.

## Cost Estimate

### Free Tier (500 calls/month)
- **Cost**: $0
- **Use case**: Perfect for 20 game assets
- **Remaining**: 480 calls for testing

### Starter Plan (1,000 calls + $0.08/extra)
- **Cost**: Included calls cover 1,000 images
- **Extra**: $0.08 per additional image
- **Use case**: Regular development work

### Your Project (20 game assets)
- **Total cost**: $0 (within free tier)
- **Just need**: Sign up + API key

## Tips

1. **Batch Processing**: Use `--batch` for multiple images
2. **White Backgrounds**: Keep enabled for better masks
3. **Pro Model**: Better input = better masks
4. **Check Quota**: Monitor at https://platform.bria.ai
5. **Error Recovery**: Images save even if mask fails

## Troubleshooting

### Masks look wrong?
- Ensure white background is enabled
- Try Pro model for better quality input
- Check that object has good contrast

### Slow generation?
- Mask adds ~10-20 seconds per image
- Bria API is asynchronous (polls for result)
- Normal for high-quality segmentation

### Import errors?
Try:
```bash
pip install -r requirements.txt
python check_api.py
```

## Examples

### CLI Examples
```bash
# Simple object
python generate.py "Red apple" --mask

# Fantasy weapon
python generate.py "Medieval sword with ornate handle" --mask

# All 20 game assets
python generate.py --batch examples/prompts.txt --mask

# High quality 4K with mask
python generate.py "Golden crown" --model pro --image-size 4K --mask
```

### Web UI Workflow
1. `streamlit run app.py`
2. Check "Generate Mask"
3. Enter: "Vintage wooden treasure chest"
4. Generate
5. See original + mask side-by-side
6. Download both

### Python Automation
```python
from src.image_generator import ImageGenerator

generator = ImageGenerator(
    model='pro',
    generate_masks=True
)

# Generate entire asset library
assets = [
    "Medieval fantasy sword",
    "Golden crown with gemstones",
    "Crystal potion bottle",
    "Stone statue of guardian lion",
    "Rusty metal lantern"
]

for asset in assets:
    print(f"Generating {asset}...")
    results = generator.generate(asset)
    print(f"  Image: {results[0]['path']}")
    print(f"  Mask: {results[0]['mask_path']}")
```

## Next Steps

1. **Sign up**: https://platform.bria.ai
2. **Get API key**: From dashboard
3. **Add to .env**: `BRIA_API_KEY=your_key`
4. **Test**: `python generate.py "Red apple" --mask`
5. **Generate assets**: `python generate.py --batch examples/prompts.txt --mask`

---

**Ready to generate professional masks for your game assets!** 🎮
