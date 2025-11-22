#!/usr/bin/env python3
"""
Batch Image Generator for main200.json

Generates images with masks from all prompts in main200.json using NanoBanana.
Automatically adds white backgrounds to all prompts for clean 3D conversion.

Usage:
    python batch_generate.py
    python batch_generate.py --start-index 0 --end-index 10
    python batch_generate.py --model pro --delay 10
"""
import json
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple

# Add stage1 to path for imports
SCRIPT_DIR = Path(__file__).parent
STAGE1_DIR = SCRIPT_DIR.parent / 'stage1'
sys.path.insert(0, str(STAGE1_DIR))

from src.image_generator import ImageGenerator
from src.gemini_client import GeminiAPIError


class BatchImageGenerator:
    """Batch generator for processing multiple prompts."""

    def __init__(
        self,
        prompts_file: Path,
        output_dir: Path,
        model: str = 'flash',
        delay: float = 5.0,
        skip_existing: bool = True,
        generate_masks: bool = True
    ):
        """
        Initialize batch generator.

        Args:
            prompts_file: Path to JSON file with prompts
            output_dir: Directory to save generated images
            model: 'flash' or 'pro'
            delay: Seconds to wait between generations
            skip_existing: Skip already generated images
            generate_masks: Generate binary masks
        """
        self.prompts_file = prompts_file
        self.output_dir = output_dir
        self.output_dir.mkdir(exist_ok=True, parents=True)
        self.model = model
        self.delay = delay
        self.skip_existing = skip_existing
        self.generate_masks = generate_masks

        # Statistics
        self.total_prompts = 0
        self.successful = 0
        self.failed = 0
        self.skipped = 0
        self.errors = []

        # Error log
        self.error_log = self.output_dir / 'batch_errors.log'

        # Progress tracking
        self.progress_file = self.output_dir / 'batch_progress.json'

    def load_prompts(self) -> List[str]:
        """Load prompts from JSON file."""
        with open(self.prompts_file, 'r') as f:
            data = json.load(f)

        prompts = data.get('prompts', [])
        print(f"Loaded {len(prompts)} prompts from {self.prompts_file}")
        return prompts

    def sanitize_prompt_for_filename(self, prompt: str, index: int) -> str:
        """
        Create a numbered filename from prompt.

        Args:
            prompt: Original prompt text
            index: Prompt index (0-based)

        Returns:
            Sanitized filename without extension
        """
        # Create 3-digit index prefix
        prefix = f"{index + 1:03d}"

        # Take first 40 chars of prompt and sanitize
        safe_text = prompt[:40]
        safe_text = "".join(c if c.isalnum() or c in (' ', '-') else '_' for c in safe_text)
        safe_text = safe_text.replace(' ', '_').strip('_')

        return f"{prefix}_{safe_text}"

    def check_already_generated(self, base_filename: str) -> bool:
        """
        Check if image and mask already exist.

        Args:
            base_filename: Filename without extension

        Returns:
            True if both image and metadata exist
        """
        image_path = self.output_dir / f"{base_filename}.png"
        json_path = self.output_dir / f"{base_filename}.json"

        # Check if both exist
        return image_path.exists() and json_path.exists()

    def log_error(self, index: int, prompt: str, error: str):
        """Log error to file."""
        timestamp = datetime.now().isoformat()
        error_entry = f"[{timestamp}] Index {index}: {error}\nPrompt: {prompt}\n\n"

        with open(self.error_log, 'a') as f:
            f.write(error_entry)

        self.errors.append({
            'index': index,
            'prompt': prompt,
            'error': error,
            'timestamp': timestamp
        })

    def save_progress(self):
        """Save current progress to JSON."""
        progress = {
            'last_updated': datetime.now().isoformat(),
            'total_prompts': self.total_prompts,
            'successful': self.successful,
            'failed': self.failed,
            'skipped': self.skipped,
            'model': self.model,
            'generate_masks': self.generate_masks
        }

        with open(self.progress_file, 'w') as f:
            json.dump(progress, f, indent=2)

    def generate_single(
        self,
        generator: ImageGenerator,
        prompt: str,
        index: int,
        total: int
    ) -> Tuple[bool, str]:
        """
        Generate a single image with mask.

        Args:
            generator: ImageGenerator instance
            prompt: Text prompt
            index: Current index (0-based)
            total: Total number of prompts

        Returns:
            Tuple of (success, message)
        """
        # Create filename
        base_filename = self.sanitize_prompt_for_filename(prompt, index)

        # Check if already generated
        if self.skip_existing and self.check_already_generated(base_filename):
            self.skipped += 1
            return True, f"Skipped (already exists): {base_filename}.png"

        # Display progress
        print(f"\n[{index + 1}/{total}] Processing...")
        print(f"Original: {prompt[:80]}{'...' if len(prompt) > 80 else ''}")

        try:
            # Generate image with custom filename
            # The generator will automatically add white background
            results = generator.generate(
                prompt=prompt,
                aspect_ratio="1:1",
                num_images=1,
                save=True,
                filename=f"{base_filename}.png"
            )

            if results and len(results) > 0:
                result = results[0]
                self.successful += 1

                image_path = result.get('path', 'Unknown')
                mask_path = result.get('mask_path', None)

                success_msg = f"✓ Generated: {image_path}"
                if mask_path:
                    success_msg += f"\n  Mask: {mask_path}"

                return True, success_msg
            else:
                self.failed += 1
                error_msg = "No image generated (empty result)"
                self.log_error(index, prompt, error_msg)
                return False, f"✗ Failed: {error_msg}"

        except GeminiAPIError as e:
            self.failed += 1
            error_msg = str(e)
            self.log_error(index, prompt, error_msg)

            # Check if rate limit error
            if "rate limit" in error_msg.lower():
                print(f"⚠️  Rate limit hit. Waiting 60 seconds before continuing...")
                time.sleep(60)

            return False, f"✗ API Error: {error_msg}"

        except Exception as e:
            self.failed += 1
            error_msg = f"Unexpected error: {str(e)}"
            self.log_error(index, prompt, error_msg)
            return False, f"✗ {error_msg}"

    def generate_batch(self, start_index: int = 0, end_index: int = None):
        """
        Generate images for all prompts in range.

        Args:
            start_index: Starting index (inclusive, 0-based)
            end_index: Ending index (exclusive, None = all)
        """
        # Load prompts
        prompts = self.load_prompts()
        self.total_prompts = len(prompts)

        # Determine range
        if end_index is None or end_index > len(prompts):
            end_index = len(prompts)

        prompts_to_process = prompts[start_index:end_index]

        # Print configuration
        print("\n" + "=" * 60)
        print("Batch Image Generator for main200.json")
        print("=" * 60)
        print(f"Total prompts in file: {len(prompts)}")
        print(f"Processing range: {start_index} to {end_index - 1}")
        print(f"Prompts to process: {len(prompts_to_process)}")
        print(f"Output directory: {self.output_dir}")
        print(f"Model: {self.model}")
        print(f"Generate masks: {self.generate_masks}")
        print(f"White background: Enabled (automatic)")
        print(f"Delay between images: {self.delay}s")
        print(f"Skip existing: {self.skip_existing}")

        # Estimate time
        estimated_time = len(prompts_to_process) * (15 + self.delay)  # ~15s per generation + delay
        estimated_minutes = estimated_time / 60
        print(f"Estimated time: ~{estimated_minutes:.0f} minutes")
        print("=" * 60 + "\n")

        # Initialize generator
        generator = ImageGenerator(
            model=self.model,
            output_dir=self.output_dir,
            force_white_background=True,  # Force white backgrounds
            generate_masks=self.generate_masks
        )

        # Track timing
        start_time = time.time()

        # Process each prompt
        for i, prompt in enumerate(prompts_to_process):
            actual_index = start_index + i

            # Generate
            success, message = self.generate_single(
                generator=generator,
                prompt=prompt,
                index=actual_index,
                total=len(prompts)
            )

            print(message)

            # Save progress after each attempt
            self.save_progress()

            # Delay before next (unless it's the last one)
            if i < len(prompts_to_process) - 1:
                print(f"Waiting {self.delay}s before next generation...")
                time.sleep(self.delay)

        # Final summary
        elapsed_time = time.time() - start_time
        elapsed_minutes = elapsed_time / 60

        print("\n" + "=" * 60)
        print("Batch Generation Complete!")
        print("=" * 60)
        print(f"Total processed: {len(prompts_to_process)}")
        print(f"Successful: {self.successful}")
        print(f"Skipped (existing): {self.skipped}")
        print(f"Failed: {self.failed}")
        print(f"Total time: {elapsed_minutes:.1f} minutes")

        if self.errors:
            print(f"\nErrors logged to: {self.error_log}")
            print("Failed prompts:")
            for error in self.errors[:5]:  # Show first 5 errors
                print(f"  [{error['index']}] {error['error']}")
            if len(self.errors) > 5:
                print(f"  ... and {len(self.errors) - 5} more")

        print("=" * 60 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Batch generate images from main200.json',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--start-index',
        type=int,
        default=0,
        help='Starting index (0-based, inclusive). Default: 0'
    )

    parser.add_argument(
        '--end-index',
        type=int,
        default=None,
        help='Ending index (0-based, exclusive). Default: process all'
    )

    parser.add_argument(
        '--model',
        choices=['flash', 'pro'],
        default='flash',
        help='Model to use. Default: flash'
    )

    parser.add_argument(
        '--delay',
        type=float,
        default=5.0,
        help='Seconds to wait between generations. Default: 5.0'
    )

    parser.add_argument(
        '--no-skip-existing',
        action='store_true',
        help='Regenerate images even if they already exist'
    )

    parser.add_argument(
        '--no-masks',
        action='store_true',
        help='Do not generate masks'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default='output',
        help='Output directory name (relative to stage0). Default: output'
    )

    args = parser.parse_args()

    # Setup paths
    script_dir = Path(__file__).parent
    prompts_file = script_dir / 'main200.json'
    output_dir = script_dir / args.output_dir

    # Validate prompts file exists
    if not prompts_file.exists():
        print(f"Error: Prompts file not found: {prompts_file}")
        sys.exit(1)

    # Create batch generator
    generator = BatchImageGenerator(
        prompts_file=prompts_file,
        output_dir=output_dir,
        model=args.model,
        delay=args.delay,
        skip_existing=not args.no_skip_existing,
        generate_masks=not args.no_masks
    )

    try:
        # Run batch generation
        generator.generate_batch(
            start_index=args.start_index,
            end_index=args.end_index
        )

    except KeyboardInterrupt:
        print("\n\n⚠️  Generation interrupted by user")
        print(f"Progress saved. Successful so far: {generator.successful}")
        print("Run the script again to resume from where you left off.")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
