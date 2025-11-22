#!/usr/bin/env python3
"""
Check API key status and rate limits.
"""
import requests
import json
from config.settings import GEMINI_API_KEY, API_BASE_URL

def check_api_key():
    """Check if the API key is valid and working."""
    print("Checking Gemini API key status...\n")

    # Try a simple request
    url = f"{API_BASE_URL}/models/gemini-2.5-flash-image:generateContent"

    headers = {
        'x-goog-api-key': GEMINI_API_KEY,
        'Content-Type': 'application/json'
    }

    # Minimal test payload
    body = {
        "contents": [{
            "parts": [{"text": "test"}]
        }]
    }

    print(f"API Key: {GEMINI_API_KEY[:20]}...{GEMINI_API_KEY[-10:]}")
    print(f"Endpoint: {url}\n")

    try:
        response = requests.post(url, headers=headers, json=body, timeout=30)

        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            print("✅ API key is valid and working!")
            print("   You can generate images.")
            return True

        elif response.status_code == 401:
            print("❌ Invalid API key!")
            print("   Please check your .env file and ensure GEMINI_API_KEY is correct.")
            return False

        elif response.status_code == 429:
            print("⚠️  API key is valid but you've hit the rate limit!")
            print("   Please wait 5-10 minutes before trying again.")
            print("\nRate Limit Information:")
            print("- Free tier: Limited requests per minute/day")
            print("- Try waiting 5-10 minutes")
            print("- Check quota at: https://aistudio.google.com/app/apikey")

            # Try to get retry-after header
            retry_after = response.headers.get('Retry-After')
            if retry_after:
                print(f"\nRetry after: {retry_after} seconds")
            return False

        elif response.status_code == 400:
            # Bad request but API key might be valid
            try:
                error_data = response.json()
                print("⚠️  Bad request (but API key might be valid)")
                print(f"   Error: {json.dumps(error_data, indent=2)}")
            except:
                print("⚠️  Bad request")
                print(f"   Response: {response.text}")
            return False

        else:
            print(f"❓ Unexpected response: {response.status_code}")
            try:
                print(f"   {response.json()}")
            except:
                print(f"   {response.text}")
            return False

    except requests.exceptions.Timeout:
        print("⚠️  Request timed out")
        print("   This might be a network issue")
        return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

def main():
    print("=" * 60)
    print("Gemini API Status Checker")
    print("=" * 60)
    print()

    is_valid = check_api_key()

    print("\n" + "=" * 60)

    if is_valid:
        print("Ready to generate images!")
        print("\nTry: python generate.py \"Red apple\"")
    else:
        print("Please resolve the issues above before generating images.")

    print("=" * 60)

if __name__ == '__main__':
    main()
