"""
Configuration settings for the Text2Image application.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
DEFAULT_MODEL = os.getenv('DEFAULT_MODEL', 'gemini-2.5-flash-image')

# Available models
MODELS = {
    'flash': 'gemini-2.5-flash-image',  # Fast, 1024px resolution
    'pro': 'gemini-3-pro-image-preview'  # Advanced, up to 4K resolution
}

# API Endpoint
API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

# Bria API Configuration (for mask generation)
BRIA_API_KEY = os.getenv('BRIA_API_KEY', '')
GENERATE_MASKS = os.getenv('GENERATE_MASKS', 'false').lower() == 'true'
BRIA_API_URL = "https://engine.prod.bria-api.com/v2/image/edit/remove_background"
BRIA_TIMEOUT = 120  # seconds
BRIA_POLL_INTERVAL = 2  # seconds between status polls
BRIA_MAX_POLLS = 60  # max polls (2 minutes total)

# Output Configuration
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUT_DIR = PROJECT_ROOT / os.getenv('OUTPUT_DIR', 'output')
OUTPUT_DIR.mkdir(exist_ok=True)

# Image Configuration
ASPECT_RATIOS = [
    "1:1", "2:3", "3:2", "3:4", "4:3",
    "4:5", "5:4", "9:16", "16:9", "21:9"
]

IMAGE_SIZES = ["1K", "2K", "4K"]  # 4K only for Pro model

# Rate Limiting
DEFAULT_TIMEOUT = 120  # seconds (increased for image generation)
MAX_RETRIES = 5  # More retries for rate limits
RETRY_DELAY = 5  # seconds (increased initial delay)
BATCH_DELAY = 3  # seconds between batch requests
RATE_LIMIT_BACKOFF = 60  # seconds to wait after hitting rate limit

# Validate API key
if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found in environment variables. "
        "Please set it in your .env file."
    )
