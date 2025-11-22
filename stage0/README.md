# Stage 0: Batch Image Generation

Batch image generation from `main200.json` using NanoBanana (Gemini) API.

## Overview

This stage processes 103 prompts from `main200.json` and generates:
- High-quality images with white backgrounds
- Binary masks (object=white, background=black)
- Metadata JSON files for each image

All images are generated with white backgrounds automatically, making them suitable for 3D conversion in subsequent stages.

## Quick Start

### Basic Usage

```bash
cd stage0
python batch_generate.py
```

This will:
- Process all 103 prompts
- Generate images + masks using Flash model
- Save to `stage0/output/`
- Take approximately 25-30 minutes
- Skip already-generated images on re-run

### Advanced Usage

**Process a subset:**
```bash
# Generate first 10 images
python batch_generate.py --start-index 0 --end-index 10

# Generate images 50-60
python batch_generate.py --start-index 50 --end-index 60
```

**Use Pro model (slower, higher quality):**
```bash
python batch_generate.py --model pro
```

**Adjust delay between generations:**
```bash
# Faster (risky for rate limits)
python batch_generate.py --delay 2

# Slower (safer)
python batch_generate.py --delay 10
```

**Regenerate existing images:**
```bash
python batch_generate.py --no-skip-existing
```

**Generate without masks:**
```bash
python batch_generate.py --no-masks
```

**Custom output directory:**
```bash
python batch_generate.py --output-dir my_custom_output
```

## Output Structure

```
stage0/
├── main200.json                  # Input prompts (103 items)
├── batch_generate.py             # This script
└── output/                       # Generated images
    ├── 001_scandinavian_minimal.png
    ├── 001_scandinavian_minimal_mask.png
    ├── 001_scandinavian_minimal.json
    ├── 002_industrial_rustic.png
    ├── 002_industrial_rustic_mask.png
    ├── 002_industrial_rustic.json
    ├── ...
    ├── batch_progress.json       # Progress tracking
    └── batch_errors.log          # Error log (if any)
```

## File Naming Convention

- **Images**: `{index:03d}_{prompt_snippet}.png`
  - Example: `001_scandinavian_minimal_brushed.png`
- **Masks**: `{index:03d}_{prompt_snippet}_mask.png`
  - Example: `001_scandinavian_minimal_brushed_mask.png`
- **Metadata**: `{index:03d}_{prompt_snippet}.json`
  - Example: `001_scandinavian_minimal_brushed.json`

Index is 3-digit zero-padded (001-103).

## Features

### White Background Addition

All prompts automatically get `, white background` appended using the `ensure_white_background()` function. This ensures:
- Clean backgrounds for mask generation
- Consistent lighting
- Better 3D conversion results

### Resume Capability

If the script is interrupted:
1. Progress is saved after each image
2. Re-run the script with the same parameters
3. Already-generated images are skipped automatically
4. Generation continues from where it left off

### Error Handling

- Continues on individual failures (doesn't stop entire batch)
- Logs errors to `output/batch_errors.log`
- Shows error summary at the end
- Handles rate limits with automatic backoff

### Rate Limiting

- Default 5-second delay between generations
- Automatic 60-second wait on rate limit errors
- Exponential backoff for retries
- Configurable via `--delay` parameter

## Progress Tracking

During execution, you'll see:

```
Batch Image Generator for main200.json
============================================================
Total prompts in file: 103
Processing range: 0 to 102
Prompts to process: 103
Output directory: stage0/output
Model: flash
Generate masks: True
White background: Enabled (automatic)
Delay between images: 5.0s
Skip existing: True
Estimated time: ~26 minutes
============================================================

[1/103] Processing...
Original: Scandinavian minimal brushed copper matte sage green teakettle...
✓ Generated: stage0/output/001_scandinavian_minimal_brushed.png
  Mask: stage0/output/001_scandinavian_minimal_brushed_mask.png
Waiting 5.0s before next generation...

[2/103] Processing...
...
```

## Performance

### Flash Model (Default)
- Speed: ~10-15 seconds per image
- Resolution: ~1024px
- Quality: Good for most use cases
- Total time: ~25-30 minutes for all 103 prompts

### Pro Model
- Speed: ~20-30 seconds per image
- Resolution: Up to 4K
- Quality: Highest available
- Total time: ~40-50 minutes for all 103 prompts

## Troubleshooting

**Rate limit errors:**
- Wait 5-10 minutes
- Reduce `--delay` value
- Script will auto-retry with backoff

**Out of memory:**
- Use Flash model instead of Pro
- Process in smaller batches with `--start-index` and `--end-index`

**Interrupted generation:**
- Simply re-run the script
- Already-generated images will be skipped
- Progress resumes automatically

**Missing dependencies:**
```bash
cd ../stage1
pip install -r requirements.txt
```

## Command Line Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--start-index` | int | 0 | Starting index (inclusive) |
| `--end-index` | int | all | Ending index (exclusive) |
| `--model` | flash/pro | flash | Model to use |
| `--delay` | float | 5.0 | Seconds between generations |
| `--no-skip-existing` | flag | - | Regenerate existing images |
| `--no-masks` | flag | - | Don't generate masks |
| `--output-dir` | str | output | Output directory name |

## Next Steps

After generating all images:
1. Review generated images in `output/`
2. Check `batch_errors.log` for any failures
3. Use images + masks for 3D conversion pipeline
4. Process through SAM 3D Objects model

## API Usage

This script uses the NanoBanana (Gemini) API:
- **API Key**: Loaded from `stage1/.env`
- **Rate Limits**: ~15 requests per minute (free tier)
- **Costs**: Free tier has generous limits

## See Also

- `stage1/` - Text-to-image generation UI and CLI
- `viewer/` - 3D Gaussian splat viewer
- `README.md` - Main project documentation
