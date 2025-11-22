"""
Bria API client for background removal and mask generation.
"""
import base64
import time
import requests
from typing import Optional
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))

from config.settings import (
    BRIA_API_KEY,
    BRIA_API_URL,
    BRIA_TIMEOUT,
    BRIA_POLL_INTERVAL,
    BRIA_MAX_POLLS
)


class BriaAPIError(Exception):
    """Custom exception for Bria API errors."""
    pass


class BriaClient:
    """
    Client for interacting with Bria's RMBG 2.0 API.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the Bria client.

        Args:
            api_key: Bria API key (defaults to environment variable)
        """
        self.api_key = api_key or BRIA_API_KEY
        if not self.api_key:
            raise ValueError(
                "Bria API key is required. Set BRIA_API_KEY in .env file or pass as argument."
            )

        self.session = requests.Session()
        self.session.headers.update({
            'api_token': self.api_key,
            'Content-Type': 'application/json'
        })

    def remove_background(self, image_data: bytes) -> bytes:
        """
        Remove background from image using Bria RMBG 2.0 API.
        Returns alpha matte PNG (with transparency levels).

        Args:
            image_data: Input image data as bytes

        Returns:
            Alpha matte image data as bytes (PNG with alpha channel)

        Raises:
            BriaAPIError: If the request fails
        """
        # Convert image to base64
        image_base64 = base64.b64encode(image_data).decode('utf-8')

        # Prepare request
        payload = {
            'image': image_base64
        }

        try:
            # Initial request
            print("Sending image to Bria API for background removal...")
            response = self.session.post(
                BRIA_API_URL,
                json=payload,
                timeout=BRIA_TIMEOUT
            )
            response.raise_for_status()

            result = response.json()

            # Check if it's an async response
            if 'request_id' in result and 'status_url' in result:
                # Async mode - poll for result
                return self._poll_for_result(result['status_url'])
            elif 'result_url' in result:
                # Sync mode - download result directly
                return self._download_result(result['result_url'])
            else:
                raise BriaAPIError(f"Unexpected API response format: {result}")

        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP error occurred: {e}"

            # Try to get detailed error from response
            try:
                error_details = response.json()
                if 'error' in error_details:
                    error_msg = f"Bria API Error: {error_details['error']}"
            except:
                pass

            if response.status_code == 401:
                error_msg = "Invalid Bria API key. Please check your BRIA_API_KEY in .env file."
            elif response.status_code == 429:
                error_msg = "Bria API rate limit exceeded. Please wait and try again."

            raise BriaAPIError(error_msg)

        except requests.exceptions.Timeout:
            raise BriaAPIError("Request to Bria API timed out")

        except requests.exceptions.RequestException as e:
            raise BriaAPIError(f"Request to Bria API failed: {e}")

    def _poll_for_result(self, status_url: str) -> bytes:
        """
        Poll the status URL until result is ready.

        Args:
            status_url: URL to poll for status

        Returns:
            Result image data as bytes

        Raises:
            BriaAPIError: If polling fails or times out
        """
        print(f"Polling for result...")

        for poll_count in range(BRIA_MAX_POLLS):
            try:
                response = self.session.get(status_url, timeout=30)
                response.raise_for_status()

                status = response.json()

                # Get status (case-insensitive)
                status_value = status.get('status', '').upper()

                # Check status
                if status_value == 'COMPLETED':
                    # Check for result in different possible fields
                    result_url = status.get('result_url') or status.get('result') or status.get('output_url')

                    # If still no URL, check if result is embedded in response
                    if not result_url and 'result' in status:
                        result = status['result']
                        if isinstance(result, dict):
                            result_url = result.get('url') or result.get('result_url')

                    if result_url:
                        print("Background removal completed!")
                        return self._download_result(result_url)
                    else:
                        raise BriaAPIError(f"Result completed but no result_url found. Response keys: {list(status.keys())}")

                elif status_value == 'FAILED':
                    error = status.get('error', 'Unknown error')
                    raise BriaAPIError(f"Background removal failed: {error}")

                elif status_value in ['PENDING', 'PROCESSING', 'IN_PROGRESS']:
                    # Still processing, wait and retry
                    if poll_count < BRIA_MAX_POLLS - 1:
                        time.sleep(BRIA_POLL_INTERVAL)
                        continue

                else:
                    # Unknown status
                    print(f"Unknown status: {status.get('status')}, waiting...")
                    time.sleep(BRIA_POLL_INTERVAL)

            except requests.exceptions.RequestException as e:
                raise BriaAPIError(f"Failed to poll status: {e}")

        raise BriaAPIError("Polling timed out after maximum attempts")

    def _download_result(self, result_url: str) -> bytes:
        """
        Download the result image from the given URL.

        Args:
            result_url: URL to download result from

        Returns:
            Image data as bytes

        Raises:
            BriaAPIError: If download fails
        """
        try:
            print(f"Downloading result...")
            response = self.session.get(result_url, timeout=60)
            response.raise_for_status()

            return response.content

        except requests.exceptions.RequestException as e:
            raise BriaAPIError(f"Failed to download result: {e}")
