import requests
import sys

def test_api_health():
    """
    Check if the API and Dashboard are accessible.
    """
    print("=" * 60)
    print("🏥 API HEALTH CHECK")
    print("=" * 60)
    
    base_url = "http://localhost:8000"
    
    # 1. Check Root Endpoint
    try:
        resp = requests.get(f"{base_url}/")
        if resp.status_code == 200:
            print("✅ API Root (/): OK")
            print(f"   Response: {resp.json()}")
        else:
            print(f"❌ API Root Failed: {resp.status_code}")
    except Exception as e:
        print(f"❌ API Connection Failed: {e}")
        return

    # 2. Check Dashboard
    try:
        resp = requests.get(f"{base_url}/dashboard/")
        if resp.status_code == 200:
            print("✅ Dashboard (/dashboard/): OK")
        else:
            print(f"❌ Dashboard Failed: {resp.status_code}")
    except Exception as e:
        print(f"❌ Dashboard Connection Failed: {e}")

    print("\n" + "=" * 60)

if __name__ == "__main__":
    test_api_health()
