# Text2Image - Gemini AI Image Generator

Generate stunning images from text descriptions using Google's Gemini AI (NanoBanana). This tool provides a simple CLI and Python API for creating images with automatic white backgrounds, batch processing, and high-quality outputs.

## Features

- **Fast Image Generation**: Uses Gemini 2.5 Flash for quick results (under 10 seconds)
- **High-Quality Output**: Optional Pro model for professional-grade images up to 4K
- **Automatic White Backgrounds**: All images generated with clean white backgrounds by default
- **Batch Processing**: Generate multiple images from a list of prompts
- **Multiple Aspect Ratios**: Support for 1:1, 16:9, 4:3, 21:9, and more
- **Smart Error Handling**: Automatic retries with exponential backoff
- **Metadata Tracking**: JSON metadata saved with each image
- **CLI & Python API**: Use from command line or import as a library

## Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Your API key is already configured in `.env`:
```
GEMINI_API_KEY=AIzaSyCxS0bcow_r8NS95XvruCh9eY6gKToY5OQ
```

**Check if your API key is working:**
```bash
python check_api.py
```

### 3. Generate Your First Image

**Option A: Web UI (Easiest)**
```bash
streamlit run app.py
```
Opens a browser with a simple interface to enter prompts and see images!

**Option B: Command Line**
```bash
# Simple generation
python generate.py "A cute robot playing guitar"

# With custom aspect ratio
python generate.py "Mountain landscape at sunset" --aspect-ratio 16:9

# Multiple variations
python generate.py "Abstract art with vibrant colors" --num-images 4
```

## Usage

### Web UI (Recommended for Beginners)

Launch the web interface:
```bash
streamlit run app.py
# or
./start_ui.sh
```

Features:
- 🎨 Simple text input box
- 👀 Instant image preview
- ⚙️ Easy settings (model, aspect ratio, white background)
- 📥 Download button for each image
- 📸 View all generated images in session
- 💡 Built-in tips and help

See `RUN_UI.md` for detailed UI guide.

### Command Line Interface

**Basic Usage:**
```bash
python generate.py "Your prompt here"
```

**Advanced Options:**
```bash
python generate.py "Professional product photo of a watch" \
  --model pro \
  --aspect-ratio 4:5 \
  --image-size 2K \
  --output my_watch.png
```

**Batch Generation:**
```bash
# Create a file with prompts (one per line)
python generate.py --batch examples/prompts.txt --aspect-ratio 16:9
```

**Available Arguments:**
- `--model {flash,pro}`: Choose model (flash=fast, pro=high-quality)
- `--aspect-ratio`: 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9
- `--image-size {1K,2K,4K}`: Image resolution (4K requires Pro model)
- `--num-images N`: Generate N variations from one prompt
- `--output PATH`: Custom output filename
- `--output-dir DIR`: Custom output directory
- `--no-white-background`: Disable automatic white background
- `--batch FILE`: Batch mode with prompts from file

### Python API

```python
from src.image_generator import ImageGenerator

# Initialize generator
generator = ImageGenerator(model='flash')

# Generate a single image
results = generator.generate(
    prompt="A serene Japanese garden with cherry blossoms",
    aspect_ratio="16:9"
)

print(f"Saved to: {results[0]['path']}")

# Generate multiple variations
results = generator.generate(
    prompt="Abstract geometric pattern",
    num_images=3
)

# Batch generation
prompts = [
    "Sunset over mountains",
    "Futuristic cityscape",
    "Cozy coffee shop interior"
]
results = generator.generate_batch(prompts, aspect_ratio="16:9")

# High quality with Pro model
generator = ImageGenerator(model='pro')
results = generator.generate(
    prompt="Professional product photography",
    image_size="2K"
)
```

## Project Structure

```
Text2Gaussian/
├── .env                      # API configuration (DO NOT COMMIT)
├── .gitignore               # Git ignore rules
├── requirements.txt         # Python dependencies
├── generate.py              # CLI entry point
├── README.md                # This file
├── config/
│   └── settings.py          # Configuration management
├── src/
│   ├── __init__.py
│   ├── gemini_client.py     # Core API client
│   ├── image_generator.py   # High-level generator
│   └── utils.py             # Helper functions
├── output/                  # Generated images saved here
│   └── .gitkeep
└── examples/
    ├── example_prompts.py   # Python usage examples
    └── prompts.txt          # Example batch prompts
```

## Examples

Run the example script to see various use cases:

```bash
python examples/example_prompts.py
```

This demonstrates:
- Basic image generation
- Multiple variations
- Batch processing
- High-quality Pro model
- Custom background control

## White Background

By default, all prompts are automatically modified to ensure white backgrounds. This is perfect for:
- Product photography
- Logo design
- Clean illustrations
- Professional assets

To disable this feature:
```bash
python generate.py "Your prompt" --no-white-background
```

Or in Python:
```python
generator = ImageGenerator(force_white_background=False)
```

## Models

### Gemini 2.5 Flash (flash)
- **Speed**: Under 10 seconds per image
- **Resolution**: Up to 1K (1024px)
- **Best for**: Quick iterations, testing, high-volume generation
- **Cost**: Lower cost per image

### Gemini 3 Pro (pro)
- **Speed**: Slower but higher quality
- **Resolution**: Up to 4K
- **Best for**: Final assets, professional work, detailed images
- **Features**: Google Search grounding, advanced reasoning

## Rate Limiting & Error Handling

The client includes:
- Automatic retry with exponential backoff
- Rate limit detection and handling
- Configurable timeout (60s default)
- Maximum 3 retry attempts
- Graceful error messages

## Output Files

Each generation creates:
- **Image file**: `YYYYMMDD_HHMMSS_prompt.png`
- **Metadata file**: `YYYYMMDD_HHMMSS_prompt.json`

Metadata includes:
- Original prompt
- Model used
- Aspect ratio
- Image size
- Generation timestamp
- Generation time

## Tips for Better Results

1. **Be Specific**: Detailed prompts produce better results
2. **Include Style**: Mention art style, lighting, mood
3. **Use References**: "in the style of...", "like a...", "similar to..."
4. **Aspect Ratio**: Choose appropriate ratio for your use case
5. **Model Selection**: Use Flash for iteration, Pro for final output

## Troubleshooting

### Rate Limit Exceeded (Most Common)

If you see: `Rate limit exceeded. Please try again later.`

**Solution:**
1. **Check your API status**: `python check_api.py`
2. **Wait 5-10 minutes**: Rate limits reset automatically
3. **Read the guide**: See `RATE_LIMITS.md` for detailed info
4. **Check your quota**: https://aistudio.google.com/app/apikey

The free tier has limited requests per minute. Our code automatically:
- Retries up to 5 times with increasing delays
- Waits 60+ seconds when rate limited
- Adds 3-second delays between batch requests

### Other Issues

**"API key not found"**
- Check that `.env` file exists and contains `GEMINI_API_KEY`

**"Invalid API key"**
- Run `python check_api.py` to verify your key
- Get a new key at: https://aistudio.google.com/app/apikey

**"4K only works with Pro model"**
- Use `--model pro` when requesting `--image-size 4K`

**Import errors**
- Ensure you're running from project root directory
- Install requirements: `pip install -r requirements.txt`

## Security

- API keys are stored in `.env` (git-ignored)
- Never commit `.env` to version control
- The `.gitignore` is configured to protect sensitive data

## License

This project uses Google's Gemini API. Review usage policies at:
https://ai.google.dev/gemini-api/docs/usage-policies

## Resources

- [Gemini API Documentation](https://ai.google.dev/gemini-api/docs/image-generation)
- [NanoBanana Overview](https://nanobnana.com/docs)
- [API Rate Limits](https://ai.google.dev/gemini-api/docs/rate-limits)
