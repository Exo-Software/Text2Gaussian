#!/usr/bin/env python3
"""
CLI tool for generating images from text prompts using Gemini AI.
"""
import argparse
import sys
from pathlib import Path

from src.image_generator import ImageGenerator
from src.gemini_client import GeminiAPIError
from config.settings import ASPECT_RATIOS, IMAGE_SIZES


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Generate images from text using Gemini AI (NanoBanana)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate a single image
  python generate.py "A cute robot playing guitar"

  # Generate with specific aspect ratio
  python generate.py "Mountain landscape at sunset" --aspect-ratio 16:9

  # Generate multiple images from one prompt
  python generate.py "Abstract art with vibrant colors" --num-images 4

  # Use Pro model with higher quality
  python generate.py "Professional product photo" --model pro --image-size 2K

  # Batch generation from file
  python generate.py --batch prompts.txt

  # Custom output location
  python generate.py "Futuristic cityscape" --output my_image.png
        """
    )

    # Prompt arguments
    prompt_group = parser.add_mutually_exclusive_group(required=True)
    prompt_group.add_argument(
        'prompt',
        nargs='?',
        help='Text description of the image to generate'
    )
    prompt_group.add_argument(
        '--batch',
        type=str,
        metavar='FILE',
        help='Path to file containing multiple prompts (one per line)'
    )

    # Generation options
    parser.add_argument(
        '--model',
        choices=['flash', 'pro'],
        default='flash',
        help='Model to use (flash=fast, pro=high-quality). Default: flash'
    )
    parser.add_argument(
        '--aspect-ratio',
        choices=ASPECT_RATIOS,
        default='1:1',
        help='Aspect ratio of generated image. Default: 1:1'
    )
    parser.add_argument(
        '--image-size',
        choices=IMAGE_SIZES,
        help='Image size (1K, 2K, 4K). 4K only works with Pro model'
    )
    parser.add_argument(
        '--num-images',
        type=int,
        default=1,
        metavar='N',
        help='Number of images to generate from the prompt. Default: 1'
    )

    # Output options
    parser.add_argument(
        '--output',
        '-o',
        type=str,
        metavar='PATH',
        help='Custom output filename or path'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        metavar='DIR',
        help='Directory to save generated images'
    )
    parser.add_argument(
        '--no-white-background',
        action='store_true',
        help='Disable automatic white background (default: enabled)'
    )
    parser.add_argument(
        '--mask',
        action='store_true',
        help='Generate binary mask (object=white, background=black) using Gemini AI'
    )

    args = parser.parse_args()

    # Validate arguments
    if args.image_size == '4K' and args.model != 'pro':
        parser.error("4K image size is only available with --model pro")

    try:
        # Initialize generator
        generator = ImageGenerator(
            model=args.model,
            output_dir=args.output_dir,
            force_white_background=not args.no_white_background,
            generate_masks=args.mask
        )

        # Batch mode
        if args.batch:
            batch_file = Path(args.batch)
            if not batch_file.exists():
                print(f"Error: Batch file '{args.batch}' not found")
                sys.exit(1)

            # Read prompts from file
            with open(batch_file, 'r') as f:
                prompts = [line.strip() for line in f if line.strip()]

            if not prompts:
                print(f"Error: No prompts found in '{args.batch}'")
                sys.exit(1)

            print(f"Loaded {len(prompts)} prompts from {args.batch}\n")

            # Generate batch
            results = generator.generate_batch(
                prompts=prompts,
                aspect_ratio=args.aspect_ratio,
                image_size=args.image_size
            )

            print(f"\nSuccess! Generated {len(results)} images")
            sys.exit(0)

        # Single/multi-image mode
        results = generator.generate(
            prompt=args.prompt,
            aspect_ratio=args.aspect_ratio,
            image_size=args.image_size,
            num_images=args.num_images,
            filename=args.output
        )

        print(f"\nSuccess! Generated {len(results)} image(s)")
        for result in results:
            if 'path' in result:
                print(f"  - {result['path']}")

    except GeminiAPIError as e:
        print(f"\nError: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
