#!/usr/bin/env python3
"""
Simple API test to verify server is responding
"""
import requests
import sys
import time

def test_connection():
    """Test basic connectivity to the API server."""
    print("🔧 Testing connection to Resume Matcher API...")

    # Try different combinations
    urls = [
        "http://localhost:8000/api/v1/health",
        "http://127.0.0.1:8000/api/v1/health",
        "http://0.0.0.0:8000/api/v1/health"
    ]

    for url in urls:
        try:
            print(f"Trying: {url}")
            response = requests.get(
                url,
                timeout=5,
                proxies={'http': None, 'https': None}  # Bypass proxy
            )

            if response.status_code == 200:
                print(f"✅ SUCCESS! Server responding at {url}")
                print(f"Response: {response.text}")
                return True
            else:
                print(f"❌ Got status {response.status_code}: {response.text}")

        except requests.exceptions.ConnectTimeout:
            print(f"❌ Connection timeout for {url}")
        except requests.exceptions.ConnectionError as e:
            print(f"❌ Connection error for {url}: {e}")
        except Exception as e:
            print(f"❌ Error for {url}: {e}")

        print()

    return False

if __name__ == "__main__":
    print("🚀 Simple Resume Matcher API Test")
    print("=" * 50)

    success = test_connection()

    if success:
        print("✅ API is accessible!")
        sys.exit(0)
    else:
        print("❌ Could not reach API")
        sys.exit(1)