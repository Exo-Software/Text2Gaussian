#!/usr/bin/env python3
"""
Batch 3D Gaussian Splat Generator

Converts images + masks from stage0/output/ into 3D Gaussian splats (.ply)
using the Text2Gaussian RunPod API.

Usage:
    python batch_convert_to_3d.py
    python batch_convert_to_3d.py --start-index 0 --end-index 10
"""
import argparse
import sys
import time
import requests
from pathlib import Path
from datetime import datetime
from typing import List, Tuple, Optional


class Batch3DConverter:
    """Batch converter for image + mask -> 3D Gaussian splats."""

    def __init__(
        self,
        input_dir: Path,
        output_dir: Path,
        api_url: str,
        delay: float = 2.0,
        skip_existing: bool = True
    ):
        """
        Initialize batch 3D converter.

        Args:
            input_dir: Directory with images and masks
            output_dir: Directory to save .ply files
            api_url: Text2Gaussian API endpoint
            delay: Seconds to wait between API calls
            skip_existing: Skip already-converted files
        """
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.output_dir.mkdir(exist_ok=True, parents=True)
        self.api_url = api_url
        self.delay = delay
        self.skip_existing = skip_existing

        # Statistics
        self.total_items = 0
        self.successful = 0
        self.failed = 0
        self.skipped = 0
        self.errors = []

        # Error log
        self.error_log = self.output_dir / 'conversion_errors.log'

        # Progress tracking
        self.progress_file = self.output_dir / 'conversion_progress.json'

    def find_image_mask_pairs(self) -> List[Tuple[Path, Path, str]]:
        """
        Find all image + mask pairs in input directory.

        Returns:
            List of tuples: (image_path, mask_path, base_name)
        """
        pairs = []

        # Find all non-mask images
        for image_path in sorted(self.input_dir.glob('*.png')):
            if '_mask' in image_path.name:
                continue  # Skip mask files

            # Look for corresponding mask
            base_name = image_path.stem
            mask_path = self.input_dir / f"{base_name}_mask.png"

            if mask_path.exists():
                pairs.append((image_path, mask_path, base_name))
            else:
                print(f"⚠️  Warning: No mask found for {image_path.name}")

        return pairs

    def check_already_converted(self, base_name: str) -> bool:
        """
        Check if .ply file already exists.

        Args:
            base_name: Base filename without extension

        Returns:
            True if .ply file exists
        """
        ply_path = self.output_dir / f"{base_name}.ply"
        return ply_path.exists()

    def check_api_health(self) -> bool:
        """
        Check if API is healthy and ready.

        Returns:
            True if API is healthy
        """
        try:
            health_url = self.api_url.replace('/generate', '/health')
            response = requests.get(health_url, timeout=10)
            response.raise_for_status()

            data = response.json()
            is_healthy = data.get('status') == 'ok' and data.get('model_loaded', False)

            if is_healthy:
                gpu = data.get('gpu', {})
                print(f"✓ API is healthy")
                print(f"  GPU: {gpu.get('name', 'Unknown')}")
                print(f"  VRAM: {gpu.get('allocated_gb', 0):.1f}GB / {gpu.get('total_gb', 0):.1f}GB")
            else:
                print(f"✗ API not ready: {data}")

            return is_healthy

        except Exception as e:
            print(f"✗ API health check failed: {e}")
            return False

    def convert_to_3d(
        self,
        image_path: Path,
        mask_path: Path,
        base_name: str,
        index: int,
        total: int
    ) -> Tuple[bool, str]:
        """
        Convert single image + mask to 3D Gaussian splat.

        Args:
            image_path: Path to image file
            mask_path: Path to mask file
            base_name: Base filename for output
            index: Current index (0-based)
            total: Total number of items

        Returns:
            Tuple of (success, message)
        """
        # Check if already converted
        if self.skip_existing and self.check_already_converted(base_name):
            self.skipped += 1
            return True, f"Skipped (already exists): {base_name}.ply"

        # Display progress
        print(f"\n[{index + 1}/{total}] Converting: {base_name}")

        try:
            # Prepare files
            with open(image_path, 'rb') as img_file, open(mask_path, 'rb') as mask_file:
                files = {
                    'image': (image_path.name, img_file, 'image/png'),
                    'mask': (mask_path.name, mask_file, 'image/png')
                }

                data = {
                    'seed': 42,
                    'cleanup': True
                }

                # Make API request
                print(f"  Sending to API...")
                start_time = time.time()

                response = requests.post(
                    self.api_url,
                    files=files,
                    data=data,
                    timeout=180  # 3 minute timeout
                )

                response.raise_for_status()

                inference_time = time.time() - start_time

                # Save .ply file
                output_path = self.output_dir / f"{base_name}.ply"
                output_path.write_bytes(response.content)

                # Get metadata from headers
                request_id = response.headers.get('X-Request-ID', 'unknown')
                server_time = response.headers.get('X-Inference-Time', 'N/A')

                self.successful += 1

                success_msg = (
                    f"✓ Converted: {output_path.name} "
                    f"({len(response.content) / 1024 / 1024:.1f}MB) "
                    f"in {inference_time:.1f}s"
                )

                print(f"  {success_msg}")
                print(f"  Request ID: {request_id}")
                print(f"  Server inference: {server_time}s")

                return True, success_msg

        except requests.exceptions.Timeout:
            self.failed += 1
            error_msg = "Request timeout (>3 minutes)"
            self.log_error(index, base_name, error_msg)
            return False, f"✗ Timeout: {base_name}"

        except requests.exceptions.HTTPError as e:
            self.failed += 1
            error_msg = f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            self.log_error(index, base_name, error_msg)
            return False, f"✗ API Error: {base_name}"

        except Exception as e:
            self.failed += 1
            error_msg = f"Unexpected error: {str(e)}"
            self.log_error(index, base_name, error_msg)
            return False, f"✗ Error: {base_name} - {str(e)}"

    def log_error(self, index: int, base_name: str, error: str):
        """Log error to file."""
        timestamp = datetime.now().isoformat()
        error_entry = f"[{timestamp}] Index {index} ({base_name}): {error}\n\n"

        with open(self.error_log, 'a') as f:
            f.write(error_entry)

        self.errors.append({
            'index': index,
            'base_name': base_name,
            'error': error,
            'timestamp': timestamp
        })

    def save_progress(self):
        """Save current progress to JSON."""
        import json

        progress = {
            'last_updated': datetime.now().isoformat(),
            'total_items': self.total_items,
            'successful': self.successful,
            'failed': self.failed,
            'skipped': self.skipped
        }

        with open(self.progress_file, 'w') as f:
            json.dump(progress, f, indent=2)

    def convert_batch(self, start_index: int = 0, end_index: Optional[int] = None):
        """
        Convert all image + mask pairs to 3D.

        Args:
            start_index: Starting index (inclusive, 0-based)
            end_index: Ending index (exclusive, None = all)
        """
        # Check API health first
        print("\n" + "=" * 60)
        print("Checking API Health...")
        print("=" * 60)

        if not self.check_api_health():
            print("\n❌ API is not healthy. Please check the server and try again.")
            sys.exit(1)

        # Find all pairs
        pairs = self.find_image_mask_pairs()
        self.total_items = len(pairs)

        # Determine range
        if end_index is None or end_index > len(pairs):
            end_index = len(pairs)

        pairs_to_process = pairs[start_index:end_index]

        # Print configuration
        print("\n" + "=" * 60)
        print("Batch 3D Conversion - Text2Gaussian API")
        print("=" * 60)
        print(f"Total image/mask pairs found: {len(pairs)}")
        print(f"Processing range: {start_index} to {end_index - 1}")
        print(f"Pairs to process: {len(pairs_to_process)}")
        print(f"Input directory: {self.input_dir}")
        print(f"Output directory: {self.output_dir}")
        print(f"API URL: {self.api_url}")
        print(f"Delay between requests: {self.delay}s")
        print(f"Skip existing: {self.skip_existing}")

        # Estimate time
        estimated_time = len(pairs_to_process) * (20 + self.delay)  # ~20s per conversion + delay
        estimated_minutes = estimated_time / 60
        print(f"Estimated time: ~{estimated_minutes:.0f} minutes")
        print("=" * 60 + "\n")

        # Track timing
        start_time = time.time()

        # Process each pair
        for i, (image_path, mask_path, base_name) in enumerate(pairs_to_process):
            actual_index = start_index + i

            # Convert
            success, message = self.convert_to_3d(
                image_path=image_path,
                mask_path=mask_path,
                base_name=base_name,
                index=actual_index,
                total=len(pairs)
            )

            # Save progress after each attempt
            self.save_progress()

            # Delay before next (unless it's the last one)
            if i < len(pairs_to_process) - 1:
                print(f"  Waiting {self.delay}s before next conversion...")
                time.sleep(self.delay)

        # Final summary
        elapsed_time = time.time() - start_time
        elapsed_minutes = elapsed_time / 60

        print("\n" + "=" * 60)
        print("Batch 3D Conversion Complete!")
        print("=" * 60)
        print(f"Total processed: {len(pairs_to_process)}")
        print(f"Successful: {self.successful}")
        print(f"Skipped (existing): {self.skipped}")
        print(f"Failed: {self.failed}")
        print(f"Total time: {elapsed_minutes:.1f} minutes")

        if self.errors:
            print(f"\nErrors logged to: {self.error_log}")
            print("Failed conversions:")
            for error in self.errors[:5]:  # Show first 5 errors
                print(f"  [{error['index']}] {error['base_name']}: {error['error']}")
            if len(self.errors) > 5:
                print(f"  ... and {len(self.errors) - 5} more")

        print("=" * 60 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Batch convert images + masks to 3D Gaussian splats',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--input-dir',
        type=str,
        default='output',
        help='Input directory with images and masks (default: output)'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default='gaussians',
        help='Output directory for .ply files (default: gaussians)'
    )

    parser.add_argument(
        '--api-url',
        type=str,
        default='https://qsa3pc8jtgwhnw-8000.proxy.runpod.net/generate',
        help='Text2Gaussian API endpoint'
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
        '--delay',
        type=float,
        default=2.0,
        help='Seconds to wait between API calls. Default: 2.0'
    )

    parser.add_argument(
        '--no-skip-existing',
        action='store_true',
        help='Regenerate .ply files even if they already exist'
    )

    args = parser.parse_args()

    # Setup paths
    script_dir = Path(__file__).parent
    input_dir = script_dir / args.input_dir
    output_dir = script_dir / args.output_dir

    # Validate input directory exists
    if not input_dir.exists():
        print(f"Error: Input directory not found: {input_dir}")
        sys.exit(1)

    # Create converter
    converter = Batch3DConverter(
        input_dir=input_dir,
        output_dir=output_dir,
        api_url=args.api_url,
        delay=args.delay,
        skip_existing=not args.no_skip_existing
    )

    try:
        # Run batch conversion
        converter.convert_batch(
            start_index=args.start_index,
            end_index=args.end_index
        )

    except KeyboardInterrupt:
        print("\n\n⚠️  Conversion interrupted by user")
        print(f"Progress saved. Successful so far: {converter.successful}")
        print("Run the script again to resume from where you left off.")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
