#!/usr/bin/env python3
"""
Example usage of the Text2Image library.
"""
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.image_generator import ImageGenerator


def example_basic():
    """Basic image generation example."""
    print("Example 1: Basic Image Generation\n")

    generator = ImageGenerator(model='flash')

    # Generate a single image
    results = generator.generate(
        prompt="A cute robot playing guitar on stage",
        aspect_ratio="16:9"
    )

    print(f"Generated image saved to: {results[0]['path']}\n")


def example_multiple_images():
    """Generate multiple variations."""
    print("Example 2: Multiple Image Variations\n")

    generator = ImageGenerator(model='flash')

    # Generate 3 variations of the same prompt
    results = generator.generate(
        prompt="Abstract geometric pattern with blue and gold",
        num_images=3,
        aspect_ratio="1:1"
    )

    print(f"Generated {len(results)} variations\n")


def example_batch():
    """Batch generation from multiple prompts."""
    print("Example 3: Batch Generation\n")

    generator = ImageGenerator(model='flash')

    prompts = [
        "A serene Japanese garden with cherry blossoms",
        "Futuristic cyberpunk city at night with neon lights",
        "Minimalist product photo of a coffee mug",
        "Watercolor painting of a sunset over mountains"
    ]

    results = generator.generate_batch(
        prompts=prompts,
        aspect_ratio="16:9"
    )

    print(f"Generated {len(results)} images from {len(prompts)} prompts\n")


def example_high_quality():
    """High quality generation with Pro model."""
    print("Example 4: High Quality with Pro Model\n")

    generator = ImageGenerator(model='pro')

    results = generator.generate(
        prompt="Professional product photography of a luxury watch",
        aspect_ratio="4:5",
        image_size="2K"
    )

    print(f"High quality image saved to: {results[0]['path']}\n")


def example_custom_background():
    """Example with custom background control."""
    print("Example 5: Custom Background Control\n")

    # Disable automatic white background
    generator = ImageGenerator(model='flash', force_white_background=False)

    results = generator.generate(
        prompt="Magical fairy in an enchanted forest, dreamy purple background"
    )

    print(f"Image with custom background saved to: {results[0]['path']}\n")


if __name__ == '__main__':
    print("=" * 60)
    print("Text2Image Examples - Using Gemini AI (NanoBanana)")
    print("=" * 60)
    print()

    try:
        # Run examples
        example_basic()
        example_multiple_images()
        example_batch()

        # Uncomment to try Pro model (slower but higher quality)
        # example_high_quality()

        example_custom_background()

        print("=" * 60)
        print("All examples completed!")
        print("Check the 'output' directory for generated images.")
        print("=" * 60)

    except Exception as e:
        print(f"\nError running examples: {e}")
        print("\nMake sure you have:")
        print("1. Set your GEMINI_API_KEY in the .env file")
        print("2. Installed requirements: pip install -r requirements.txt")
