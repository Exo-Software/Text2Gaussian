"""
Utility functions for image generation and file handling.
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image
import io


def sanitize_filename(text: str, max_length: int = 50) -> str:
    """
    Create a safe filename from text.

    Args:
        text: Input text
        max_length: Maximum length of filename

    Returns:
        Sanitized filename string
    """
    # Remove invalid characters
    safe_chars = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in text)
    # Replace spaces with underscores
    safe_chars = safe_chars.replace(' ', '_')
    # Truncate to max length
    return safe_chars[:max_length].strip('_')


def generate_filename(prompt: str, index: int = 0, extension: str = 'png') -> str:
    """
    Generate a unique filename for an image.

    Args:
        prompt: The prompt used to generate the image
        index: Index for multiple images
        extension: File extension

    Returns:
        Filename string
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_prompt = sanitize_filename(prompt, max_length=30)

    if index > 0:
        return f"{timestamp}_{safe_prompt}_{index}.{extension}"
    return f"{timestamp}_{safe_prompt}.{extension}"


def save_image(
    image_data: bytes,
    output_path: Path,
    metadata: Dict[str, Any] = None
) -> Path:
    """
    Save image data to a file.

    Args:
        image_data: Image bytes
        output_path: Path to save the image
        metadata: Optional metadata to save alongside

    Returns:
        Path to saved image
    """
    # Save image
    output_path.write_bytes(image_data)

    # Save metadata if provided
    if metadata:
        meta_path = output_path.with_suffix('.json')
        with open(meta_path, 'w') as f:
            json.dump(metadata, f, indent=2)

    return output_path


def create_metadata(
    prompt: str,
    model: str,
    aspect_ratio: str,
    image_size: str = None,
    generation_time: float = None
) -> Dict[str, Any]:
    """
    Create metadata dictionary for an image.

    Args:
        prompt: Generation prompt
        model: Model used
        aspect_ratio: Aspect ratio
        image_size: Image size
        generation_time: Time taken to generate

    Returns:
        Metadata dictionary
    """
    metadata = {
        'prompt': prompt,
        'model': model,
        'aspect_ratio': aspect_ratio,
        'timestamp': datetime.now().isoformat(),
    }

    if image_size:
        metadata['image_size'] = image_size

    if generation_time:
        metadata['generation_time_seconds'] = round(generation_time, 2)

    return metadata


def ensure_white_background(prompt: str) -> str:
    """
    Ensure the prompt specifies a white background and full framing.

    Args:
        prompt: Original prompt

    Returns:
        Modified prompt with white background and framing instructions
    """
    # Professional product photography instructions
    framing_instructions = (
        "product photography, pure white background, "
        "entire object fully visible with space around edges, "
        "centered composition, professional lighting, "
        "not cropped, complete view"
    )

    # Check if prompt already mentions background
    lower_prompt = prompt.lower()
    if 'background' not in lower_prompt:
        return f"{prompt}, {framing_instructions}"
    elif 'white background' not in lower_prompt:
        # Replace existing background mention
        return f"{prompt}, {framing_instructions}"

    # Already has white background, just add other instructions
    return f"{prompt}, {framing_instructions}"


def add_aspect_ratio_to_prompt(prompt: str, aspect_ratio: str) -> str:
    """
    Add aspect ratio hint to the prompt.

    Args:
        prompt: Original prompt
        aspect_ratio: Aspect ratio like "16:9", "1:1", etc.

    Returns:
        Modified prompt with aspect ratio hint
    """
    # Map aspect ratios to descriptive terms
    aspect_descriptions = {
        "1:1": "square format",
        "16:9": "widescreen landscape format",
        "9:16": "vertical portrait format",
        "4:3": "landscape format",
        "3:4": "portrait format",
        "21:9": "ultra-wide format",
        "2:3": "portrait format",
        "3:2": "landscape format"
    }

    description = aspect_descriptions.get(aspect_ratio, f"{aspect_ratio} aspect ratio")
    return f"{prompt}, {description}"


def make_background_transparent(image_data: bytes, threshold: int = 240) -> bytes:
    """
    Convert white background to transparent.

    Args:
        image_data: Original image data as bytes
        threshold: RGB threshold for considering a pixel "white" (default 240)

    Returns:
        Image data with transparent background as bytes (PNG format)
    """
    # Open image from bytes
    img = Image.open(io.BytesIO(image_data))

    # Convert to RGBA if not already
    if img.mode != 'RGBA':
        img = img.convert('RGBA')

    # Get image data
    data = img.getdata()

    # Create new image data with transparency
    new_data = []
    for item in data:
        # Check if pixel is close to white
        # item is (R, G, B, A)
        if item[0] >= threshold and item[1] >= threshold and item[2] >= threshold:
            # Make it transparent
            new_data.append((255, 255, 255, 0))
        else:
            # Keep original pixel
            new_data.append(item)

    # Update image data
    img.putdata(new_data)

    # Convert back to bytes
    output = io.BytesIO()
    img.save(output, format='PNG')
    output.seek(0)

    return output.read()


def make_background_transparent_smart(image_data: bytes, tolerance: int = 30) -> bytes:
    """
    Convert white/light background to transparent with edge smoothing.
    More sophisticated than simple threshold.

    Args:
        image_data: Original image data as bytes
        tolerance: How close to white to consider background (0-255)

    Returns:
        Image data with transparent background as bytes (PNG format)
    """
    from PIL import ImageChops, ImageFilter

    # Open image
    img = Image.open(io.BytesIO(image_data))

    # Convert to RGBA
    if img.mode != 'RGBA':
        img = img.convert('RGBA')

    # Get the image data
    pixels = img.load()
    width, height = img.size

    # Process each pixel
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]

            # Calculate how "white" this pixel is
            # If all RGB values are high (close to 255), it's white-ish
            whiteness = min(r, g, b)

            if whiteness > (255 - tolerance):
                # Make it transparent, with alpha based on how white it is
                alpha = int(255 - ((whiteness - (255 - tolerance)) * (255 / tolerance)))
                pixels[x, y] = (r, g, b, max(0, 255 - alpha))

    # Optional: slight blur on alpha channel for smoother edges
    # Split channels
    r, g, b, a = img.split()

    # Blur alpha slightly for antialiasing
    a = a.filter(ImageFilter.GaussianBlur(radius=0.5))

    # Merge back
    img = Image.merge('RGBA', (r, g, b, a))

    # Convert to bytes
    output = io.BytesIO()
    img.save(output, format='PNG')
    output.seek(0)

    return output.read()


def convert_alpha_to_binary_mask(alpha_image_data: bytes, threshold: int = 128) -> bytes:
    """
    Convert an alpha matte image to a binary mask.
    Object pixels (non-transparent) become WHITE (255).
    Background pixels (transparent) become BLACK (0).

    Args:
        alpha_image_data: Image with alpha channel as bytes
        threshold: Alpha threshold (0-255). Above threshold = object (white)

    Returns:
        Binary mask image as bytes (grayscale PNG)
    """
    # Open image
    img = Image.open(io.BytesIO(alpha_image_data))

    # Convert to RGBA if needed
    if img.mode != 'RGBA':
        img = img.convert('RGBA')

    # Extract alpha channel
    alpha = img.split()[-1]  # Get alpha channel

    # Create binary mask
    # Alpha > threshold = WHITE (object)
    # Alpha <= threshold = BLACK (background)
    mask = Image.new('L', img.size)  # 'L' = grayscale
    pixels = mask.load()
    alpha_pixels = alpha.load()

    width, height = img.size
    for y in range(height):
        for x in range(width):
            alpha_value = alpha_pixels[x, y]
            if alpha_value > threshold:
                pixels[x, y] = 255  # White = object
            else:
                pixels[x, y] = 0    # Black = background

    # Convert to bytes
    output = io.BytesIO()
    mask.save(output, format='PNG')
    output.seek(0)

    return output.read()


def force_pure_white_background(image_data: bytes, threshold: int = 200) -> bytes:
    """
    Convert near-white backgrounds to pure white (255, 255, 255).

    Args:
        image_data: Original image data as bytes
        threshold: RGB threshold for considering a pixel "near-white" (default 200)

    Returns:
        Image data with pure white background as bytes
    """
    img = Image.open(io.BytesIO(image_data))

    # Convert to RGB if needed
    if img.mode == 'RGBA':
        # Create white background
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])  # Use alpha as mask
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    # Get pixels
    pixels = img.load()
    width, height = img.size

    # Replace near-white pixels with pure white
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]

            # If all channels are above threshold, make it pure white
            if r >= threshold and g >= threshold and b >= threshold:
                pixels[x, y] = (255, 255, 255)

    # Convert back to bytes
    output = io.BytesIO()
    img.save(output, format='PNG')
    output.seek(0)

    return output.read()


def force_binary_mask(mask_data: bytes, threshold: int = 128) -> bytes:
    """
    Convert any mask to pure binary: BLACK background (0) and WHITE object (255).

    Args:
        mask_data: Mask image data as bytes
        threshold: Grayscale threshold (pixels above = white object, below = black bg)

    Returns:
        Pure binary mask as bytes
    """
    img = Image.open(io.BytesIO(mask_data))

    # Convert to grayscale
    if img.mode != 'L':
        img = img.convert('L')

    # Get pixels
    pixels = img.load()
    width, height = img.size

    # Force binary: above threshold = 255 (white object), below = 0 (black background)
    for y in range(height):
        for x in range(width):
            value = pixels[x, y]
            pixels[x, y] = 255 if value >= threshold else 0

    # Convert back to bytes
    output = io.BytesIO()
    img.save(output, format='PNG')
    output.seek(0)

    return output.read()


def save_mask(
    mask_data: bytes,
    output_path: Path,
    metadata: Optional[Dict[str, Any]] = None
) -> Path:
    """
    Save mask data to a file.

    Args:
        mask_data: Mask image bytes
        output_path: Path to save the mask
        metadata: Optional metadata (not saved separately for masks)

    Returns:
        Path to saved mask
    """
    # Save mask
    output_path.write_bytes(mask_data)
    return output_path
