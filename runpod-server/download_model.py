#!/usr/bin/env python3
"""
Download SAM 3D Objects checkpoints from HuggingFace.

Usage:
    HF_TOKEN=your_token python download_model.py

Or:
    python download_model.py --token your_token

Requires access to: https://huggingface.co/facebook/sam-3d-objects
"""

import os
import sys
import shutil
import argparse
from pathlib import Path

try:
    from huggingface_hub import snapshot_download, login
except ImportError:
    print("huggingface_hub not installed. Installing...")
    os.system("pip install huggingface-hub")
    from huggingface_hub import snapshot_download, login


REPO_ID = "facebook/sam-3d-objects"
SAM3D_PATH = Path("/workspace/sam-3d-objects")
CHECKPOINT_DIR = SAM3D_PATH / "checkpoints" / "hf"


def download_checkpoints(token: str = None):
    """Download model checkpoints from HuggingFace."""

    # Get token from argument or environment
    if token is None:
        token = os.environ.get("HF_TOKEN")

    if token is None:
        print("Error: HuggingFace token required.")
        print("Set HF_TOKEN environment variable or use --token argument.")
        print("")
        print("To get a token:")
        print("1. Request access at: https://huggingface.co/facebook/sam-3d-objects")
        print("2. Create a token at: https://huggingface.co/settings/tokens")
        sys.exit(1)

    # Login to HuggingFace
    print(f"Logging in to HuggingFace...")
    login(token=token)

    # Download to temporary directory first
    download_dir = SAM3D_PATH / "checkpoints" / "hf-download"

    print(f"Downloading {REPO_ID}...")
    print(f"This may take a while (~15GB)...")

    try:
        snapshot_download(
            repo_id=REPO_ID,
            repo_type="model",
            local_dir=str(download_dir),
            max_workers=4,
        )
    except Exception as e:
        print(f"Download failed: {e}")
        print("")
        print("Make sure you have access to the model:")
        print("https://huggingface.co/facebook/sam-3d-objects")
        sys.exit(1)

    # Move checkpoints to correct location
    source_checkpoints = download_dir / "checkpoints"

    if source_checkpoints.exists():
        # Remove existing if present
        if CHECKPOINT_DIR.exists():
            print(f"Removing existing checkpoints at {CHECKPOINT_DIR}")
            shutil.rmtree(CHECKPOINT_DIR)

        print(f"Moving checkpoints to {CHECKPOINT_DIR}")
        shutil.move(str(source_checkpoints), str(CHECKPOINT_DIR))

        # Cleanup download directory
        shutil.rmtree(download_dir)
    else:
        # Checkpoints might be at root level
        print(f"Moving download to {CHECKPOINT_DIR}")
        if CHECKPOINT_DIR.exists():
            shutil.rmtree(CHECKPOINT_DIR)
        shutil.move(str(download_dir), str(CHECKPOINT_DIR))

    # Verify download
    pipeline_yaml = CHECKPOINT_DIR / "pipeline.yaml"
    if pipeline_yaml.exists():
        print("")
        print("Download complete!")
        print(f"Checkpoints saved to: {CHECKPOINT_DIR}")
        print(f"Pipeline config: {pipeline_yaml}")
    else:
        print("")
        print("Warning: pipeline.yaml not found at expected location.")
        print(f"Contents of {CHECKPOINT_DIR}:")
        for item in CHECKPOINT_DIR.iterdir():
            print(f"  {item.name}")


def main():
    parser = argparse.ArgumentParser(
        description="Download SAM 3D Objects checkpoints from HuggingFace"
    )
    parser.add_argument(
        "--token",
        type=str,
        help="HuggingFace access token (or set HF_TOKEN env var)",
    )

    args = parser.parse_args()
    download_checkpoints(token=args.token)


if __name__ == "__main__":
    main()
