# Quick Start Guide

## Installation

```bash
pip install -r requirements.txt
```

## Basic Usage

### Generate a Single Image

```bash
python generate.py "Medieval fantasy sword"
```

The image will be saved in the `output/` directory with automatic white background.

### Generate with Aspect Ratio

```bash
python generate.py "Vintage wooden treasure chest" --aspect-ratio 16:9
```

### Generate Multiple Variations

```bash
python generate.py "Crystal potion bottle" --num-images 3
```

### Batch Generation

```bash
python generate.py --batch examples/prompts.txt
```

This will generate images for all 20 object prompts in the file.

### Python API

```python
from src.image_generator import ImageGenerator

# Initialize
generator = ImageGenerator(model='flash')

# Generate
results = generator.generate(
    prompt="Golden crown with precious gemstones"
)

print(f"Saved to: {results[0]['path']}")
```

## Important Notes

1. **Rate Limiting**: The API has rate limits. If you get rate limited, wait a few minutes before retrying.

2. **White Background**: All images automatically get white backgrounds by default (perfect for game assets). Disable with `--no-white-background`.

3. **Aspect Ratios**: Aspect ratios are added as text hints to prompts since the API doesn't support them directly in the configuration.

4. **Models**:
   - `flash` (default): Fast generation, under 10 seconds
   - `pro`: Higher quality, slower

## Test the Setup

```bash
python test_simple.py
```

This will generate a simple test image to verify everything works.

## Output Files

Each generation creates:
- Image file: `YYYYMMDD_HHMMSS_description.png`
- Metadata file: `YYYYMMDD_HHMMSS_description.json` (contains prompt, model, timestamp)

## Troubleshooting

**Rate limit exceeded**: Wait 2-5 minutes and try again

**Import errors**: Make sure you're in the project root directory

**API key error**: Check that `.env` file exists with your `GEMINI_API_KEY`

## Next Steps

- Check `examples/prompts.txt` for 20 ready-to-use object prompts
- Run `python examples/example_prompts.py` for more examples
- Read `README.md` for complete documentation
