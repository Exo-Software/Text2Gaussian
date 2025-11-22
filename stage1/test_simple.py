#!/usr/bin/env python3
"""
Simple test script to verify the API works.
"""
from src.image_generator import ImageGenerator

print("Testing Text2Image Generator...")
print("Note: This test will wait if rate limited.\n")

try:
    generator = ImageGenerator(model='flash')

    print("Generating test image...")
    results = generator.generate(
        prompt="Red apple",
        num_images=1
    )

    if results and 'path' in results[0]:
        print(f"\nSuccess! Image saved to: {results[0]['path']}")
        print("\nThe implementation is working correctly!")
    else:
        print("\nWarning: Image generated but no path returned")

except Exception as e:
    print(f"\nError during test: {e}")
    print("\nThis might be due to:")
    print("1. Rate limiting - wait a few minutes and try again")
    print("2. API key issues - check your .env file")
    print("3. Network connectivity issues")
