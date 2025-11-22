"""
Core Gemini API client for image generation.
"""
import base64
import json
import time
import requests
from typing import List, Optional, Dict, Any
from pathlib import Path

import sys
sys.path.append(str(Path(__file__).parent.parent))

from config.settings import (
    GEMINI_API_KEY,
    API_BASE_URL,
    MODELS,
    DEFAULT_TIMEOUT,
    MAX_RETRIES,
    RETRY_DELAY,
    RATE_LIMIT_BACKOFF
)


class GeminiAPIError(Exception):
    """Custom exception for Gemini API errors."""
    pass


class GeminiImageClient:
    """
    Client for interacting with the Gemini Image Generation API.
    """

    def __init__(self, api_key: Optional[str] = None, model: str = 'flash'):
        """
        Initialize the Gemini client.

        Args:
            api_key: Gemini API key (defaults to environment variable)
            model: Model to use ('flash' or 'pro')
        """
        self.api_key = api_key or GEMINI_API_KEY
        if not self.api_key:
            raise ValueError("API key is required")

        self.model = MODELS.get(model, MODELS['flash'])
        self.session = requests.Session()
        self.session.headers.update({
            'x-goog-api-key': self.api_key,
            'Content-Type': 'application/json'
        })

    def _build_request_body(
        self,
        prompt: str,
        aspect_ratio: str = "1:1",
        image_size: Optional[str] = None,
        num_images: int = 1,
        input_image: Optional[bytes] = None
    ) -> Dict[str, Any]:
        """
        Build the request body for image generation.

        Args:
            prompt: Text description of the image to generate
            aspect_ratio: Aspect ratio (e.g., "16:9", "1:1")
            image_size: Image size ("1K", "2K", "4K")
            num_images: Number of images to generate
            input_image: Optional input image for image-to-image generation

        Returns:
            Request body dictionary
        """
        parts = [{"text": prompt}]

        # Add input image if provided (for image-to-image)
        if input_image:
            image_base64 = base64.b64encode(input_image).decode('utf-8')
            parts.append({
                "inlineData": {
                    "mimeType": "image/png",
                    "data": image_base64
                }
            })

        body = {
            "contents": [{
                "parts": parts
            }]
        }

        return body

    def _make_request(
        self,
        prompt: str,
        aspect_ratio: str = "1:1",
        image_size: Optional[str] = None,
        num_images: int = 1,
        input_image: Optional[bytes] = None
    ) -> Dict[str, Any]:
        """
        Make a request to the Gemini API with retry logic.

        Args:
            prompt: Text description
            aspect_ratio: Aspect ratio
            image_size: Image size
            num_images: Number of images

        Returns:
            API response dictionary

        Raises:
            GeminiAPIError: If the request fails after retries
        """
        url = f"{API_BASE_URL}/models/{self.model}:generateContent"
        body = self._build_request_body(prompt, aspect_ratio, image_size, num_images, input_image)

        for attempt in range(MAX_RETRIES):
            try:
                response = self.session.post(
                    url,
                    json=body,
                    timeout=DEFAULT_TIMEOUT
                )
                response.raise_for_status()
                return response.json()

            except requests.exceptions.HTTPError as e:
                error_msg = f"HTTP error occurred: {e}"

                # Try to get detailed error from response
                try:
                    error_details = response.json()
                    if 'error' in error_details:
                        error_msg = f"API Error: {error_details['error'].get('message', error_msg)}"
                except:
                    pass

                if response.status_code == 429:  # Rate limit
                    if attempt < MAX_RETRIES - 1:
                        # Use longer backoff for rate limits
                        wait_time = max(RETRY_DELAY * (2 ** attempt), RATE_LIMIT_BACKOFF)
                        print(f"⚠️  Rate limited. Waiting {wait_time}s before retry {attempt + 2}/{MAX_RETRIES}...")
                        print("   Tip: Rate limits reset after a few minutes. Consider waiting 5-10 minutes.")
                        time.sleep(wait_time)
                        continue
                    error_msg = (
                        "Rate limit exceeded after multiple retries. "
                        "Please wait 5-10 minutes before trying again. "
                        "Check https://ai.google.dev/gemini-api/docs/rate-limits for details."
                    )

                elif response.status_code == 401:
                    error_msg = "Invalid API key. Please check your credentials."

                elif response.status_code == 400:
                    # Bad request - likely configuration issue
                    print(f"Request body sent: {json.dumps(body, indent=2)}")

                elif response.status_code >= 500:
                    if attempt < MAX_RETRIES - 1:
                        wait_time = RETRY_DELAY * (2 ** attempt)
                        print(f"Server error. Retrying in {wait_time}s...")
                        time.sleep(wait_time)
                        continue

                raise GeminiAPIError(error_msg)

            except requests.exceptions.Timeout:
                if attempt < MAX_RETRIES - 1:
                    print(f"Request timed out. Retrying...")
                    time.sleep(RETRY_DELAY)
                    continue
                raise GeminiAPIError("Request timed out after multiple attempts")

            except requests.exceptions.RequestException as e:
                raise GeminiAPIError(f"Request failed: {e}")

        raise GeminiAPIError("Max retries exceeded")

    def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "1:1",
        image_size: Optional[str] = None,
        num_images: int = 1,
        input_image: Optional[bytes] = None
    ) -> List[bytes]:
        """
        Generate image(s) from a text prompt.

        Args:
            prompt: Text description of the image
            aspect_ratio: Aspect ratio (default "1:1")
            image_size: Image size - "1K", "2K", or "4K" (Pro only)
            num_images: Number of images to generate (default 1)
            input_image: Optional input image for image-to-image generation

        Returns:
            List of image data as bytes

        Raises:
            GeminiAPIError: If generation fails
        """
        response = self._make_request(prompt, aspect_ratio, image_size, num_images, input_image)

        # Extract images from response
        images = []
        try:
            candidates = response.get('candidates', [])
            if not candidates:
                raise GeminiAPIError("No images generated in response")

            for candidate in candidates:
                content = candidate.get('content', {})
                parts = content.get('parts', [])

                for part in parts:
                    if 'inlineData' in part:
                        inline_data = part['inlineData']
                        if inline_data.get('mimeType', '').startswith('image/'):
                            # Decode base64 image
                            image_data = base64.b64decode(inline_data['data'])
                            images.append(image_data)

            if not images:
                raise GeminiAPIError("No image data found in response")

            return images

        except (KeyError, ValueError) as e:
            raise GeminiAPIError(f"Failed to parse response: {e}")

    def set_model(self, model: str):
        """
        Change the model being used.

        Args:
            model: 'flash' or 'pro'
        """
        if model not in MODELS:
            raise ValueError(f"Invalid model. Choose from: {list(MODELS.keys())}")
        self.model = MODELS[model]
