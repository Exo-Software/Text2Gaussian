"""
High-level image generation interface with file management.
"""
import time
from pathlib import Path
from typing import List, Optional, Dict, Any

from .gemini_client import GeminiImageClient, GeminiAPIError
from .utils import (
    generate_filename,
    save_image,
    create_metadata,
    ensure_white_background,
    add_aspect_ratio_to_prompt,
    save_mask,
    force_pure_white_background,
    force_binary_mask
)

import sys
sys.path.append(str(Path(__file__).parent.parent))

from config.settings import OUTPUT_DIR, BATCH_DELAY


class ImageGenerator:
    """
    High-level interface for generating and saving images.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = 'flash',
        output_dir: Optional[Path] = None,
        force_white_background: bool = True,
        generate_masks: bool = False
    ):
        """
        Initialize the image generator.

        Args:
            api_key: Gemini API key
            model: Model to use ('flash' or 'pro')
            output_dir: Directory to save images
            force_white_background: Always add white background to prompts
            generate_masks: Whether to generate binary masks using Gemini
        """
        self.client = GeminiImageClient(api_key=api_key, model=model)
        self.output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
        self.output_dir.mkdir(exist_ok=True)
        self.model = model
        self.force_white_background = force_white_background
        self.generate_masks = generate_masks

    def generate(
        self,
        prompt: str,
        aspect_ratio: str = "1:1",
        image_size: Optional[str] = None,
        num_images: int = 1,
        save: bool = True,
        filename: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate image(s) from a text prompt.

        Args:
            prompt: Text description of the image
            aspect_ratio: Aspect ratio (default "1:1")
            image_size: Image size - "1K", "2K", or "4K"
            num_images: Number of images to generate
            save: Whether to save images to disk
            filename: Custom filename (used as base for multiple images)

        Returns:
            List of dictionaries containing image data and paths
        """
        # Ensure white background if enabled
        if self.force_white_background:
            prompt = ensure_white_background(prompt)

        # Add aspect ratio to prompt since API doesn't support it in config
        if aspect_ratio and aspect_ratio != "1:1":
            prompt = add_aspect_ratio_to_prompt(prompt, aspect_ratio)

        print(f"Generating {num_images} image(s) with prompt: '{prompt}'")
        print(f"Model: {self.model}, Aspect ratio: {aspect_ratio}")

        start_time = time.time()

        try:
            # Generate images
            image_data_list = self.client.generate_image(
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                image_size=image_size,
                num_images=num_images
            )

            generation_time = time.time() - start_time
            print(f"Generated {len(image_data_list)} image(s) in {generation_time:.2f}s")

            results = []

            # Process each generated image
            for idx, image_data in enumerate(image_data_list):
                result = {
                    'image_data': image_data,
                    'prompt': prompt,
                    'metadata': create_metadata(
                        prompt=prompt,
                        model=self.client.model,
                        aspect_ratio=aspect_ratio,
                        image_size=image_size,
                        generation_time=generation_time / len(image_data_list)
                    )
                }

                # Save to disk if requested
                if save:
                    # POST-PROCESS: Force pure white background
                    print("Post-processing: Ensuring pure white background...")
                    image_data = force_pure_white_background(image_data, threshold=200)

                    if filename:
                        # Use custom filename
                        if num_images > 1:
                            base_name = Path(filename).stem
                            extension = Path(filename).suffix.lstrip('.') or 'png'
                            file_name = f"{base_name}_{idx}.{extension}"
                        else:
                            file_name = filename
                    else:
                        # Generate filename from prompt
                        file_name = generate_filename(prompt, idx if num_images > 1 else 0)

                    output_path = self.output_dir / file_name

                    # Save image and metadata
                    saved_path = save_image(
                        image_data=image_data,
                        output_path=output_path,
                        metadata=result['metadata']
                    )

                    result['path'] = saved_path
                    print(f"Saved: {saved_path}")

                    # Generate mask if requested
                    if self.generate_masks:
                        try:
                            print("Generating mask with Gemini...")

                            # Use Gemini to generate a binary mask
                            mask_prompt = (
                                "Create a binary segmentation mask of this image. "
                                "The object should be pure white (255, 255, 255) and "
                                "the background should be pure black (0, 0, 0). "
                                "Make it a clean, high-contrast black and white mask."
                            )

                            mask_images = self.client.generate_image(
                                prompt=mask_prompt,
                                input_image=image_data,
                                num_images=1
                            )

                            if mask_images:
                                mask_data = mask_images[0]

                                # POST-PROCESS: Force binary mask (black bg, white object)
                                print("Post-processing: Converting to binary mask...")
                                mask_data = force_binary_mask(mask_data, threshold=128)

                                # Save mask with _mask suffix
                                mask_filename = output_path.stem + '_mask' + output_path.suffix
                                mask_path = self.output_dir / mask_filename

                                save_mask(mask_data, mask_path)

                                result['mask_path'] = mask_path
                                result['metadata']['has_mask'] = True
                                result['metadata']['mask_path'] = str(mask_path)
                                result['metadata']['mask_method'] = 'gemini_mask'

                                print(f"Mask saved: {mask_path}")
                            else:
                                print("Warning: No mask generated")
                                result['metadata']['has_mask'] = False

                        except GeminiAPIError as e:
                            print(f"Warning: Mask generation failed: {e}")
                            print("Continuing without mask...")
                            result['metadata']['has_mask'] = False
                        except Exception as e:
                            print(f"Warning: Unexpected error during mask generation: {e}")
                            result['metadata']['has_mask'] = False

                results.append(result)

            return results

        except GeminiAPIError as e:
            print(f"Error generating image: {e}")
            raise

    def generate_batch(
        self,
        prompts: List[str],
        aspect_ratio: str = "1:1",
        image_size: Optional[str] = None,
        save: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate multiple images from different prompts.

        Args:
            prompts: List of text prompts
            aspect_ratio: Aspect ratio for all images
            image_size: Image size for all images
            save: Whether to save images to disk

        Returns:
            List of results for each prompt
        """
        all_results = []

        for i, prompt in enumerate(prompts, 1):
            print(f"\n[{i}/{len(prompts)}] Processing prompt...")
            try:
                results = self.generate(
                    prompt=prompt,
                    aspect_ratio=aspect_ratio,
                    image_size=image_size,
                    num_images=1,
                    save=save
                )
                all_results.extend(results)

                # Delay between requests to avoid rate limiting
                if i < len(prompts):
                    print(f"Waiting {BATCH_DELAY}s before next request...")
                    time.sleep(BATCH_DELAY)

            except GeminiAPIError as e:
                print(f"Failed to generate image for prompt '{prompt}': {e}")
                continue

        print(f"\nBatch complete: {len(all_results)}/{len(prompts)} images generated")
        return all_results

    def set_model(self, model: str):
        """
        Change the model being used.

        Args:
            model: 'flash' or 'pro'
        """
        self.client.set_model(model)
        self.model = model
