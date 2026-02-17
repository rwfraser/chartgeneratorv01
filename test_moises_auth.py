"""Test Moises API authentication formats."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("MOISES_API_KEY")
base_url = "https://developer-api.moises.ai/api"

if not api_key:
    print("MOISES_API_KEY not found in environment")
    exit(1)

print(f"Testing with API key: {api_key[:12]}...")
print(f"Key length: {len(api_key)}")
print()

# Try different header formats
auth_formats = [
    ("Direct", {"Authorization": api_key}),
    ("Bearer", {"Authorization": f"Bearer {api_key}"}),
    ("API-Key header", {"API-Key": api_key}),
    ("X-API-Key header", {"X-API-Key": api_key}),
]

for name, headers in auth_formats:
    print(f"Trying {name}:")
    print(f"  Headers: {headers}")
    
    try:
        response = requests.get(f"{base_url}/upload", headers=headers, timeout=10)
        print(f"  Status: {response.status_code}")
        if response.status_code != 200:
            print(f"  Error: {response.text[:200]}")
        else:
            print(f"  SUCCESS! This format works.")
            print(f"  Response: {response.json()}")
            break
    except Exception as e:
        print(f"  Exception: {e}")
    
    print()
