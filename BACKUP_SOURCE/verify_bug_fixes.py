"""
Quick verification script to test bug fixes
Run this after the application is running to verify fixes
"""

import requests
import json

BASE_URL = "http://localhost:8000/api"

def test_cancel_nonexistent_batch():
    """Test improved error handling for non-existent batch"""
    print("\n=== Test 1: Cancel Non-Existent Batch ===")
    
    # This should return 404 with clear message
    response = requests.post(
        f"{BASE_URL}/budgets/upload/cancel/99999",
        headers={"Authorization": "Bearer YOUR_TOKEN_HERE"}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print("Expected: 404 with message 'Batch 99999 not found'")
    

def test_cancel_processed_batch():
    """Test improved error handling for already processed batch"""
    print("\n=== Test 2: Cancel Already Processed Batch ===")
    
    # This should return 400 with clear message about status
    response = requests.post(
        f"{BASE_URL}/budgets/upload/cancel/6",  # Batch 6 was confirmed
        headers={"Authorization": "Bearer YOUR_TOKEN_HERE"}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print("Expected: 400 with message about batch status")


def test_frontend_connectivity():
    """Test frontend can reach backend"""
    print("\n=== Test 3: Frontend Connectivity ===")
    
    # Test health endpoint
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"Backend reachable: {response.status_code == 200}")
    except requests.exceptions.ConnectionError:
        print("❌ Backend not reachable - check if server is running")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("BUG FIX VERIFICATION TESTS")
    print("=" * 60)
    print("\nNote: You need to replace 'YOUR_TOKEN_HERE' with actual admin token")
    print("To get token: Login to app, open browser console, run: localStorage.getItem('token')")
    print("\n" + "=" * 60)
    
    # Uncomment to run tests (need valid token)
    # test_cancel_nonexistent_batch()
    # test_cancel_processed_batch()
    test_frontend_connectivity()
    
    print("\n" + "=" * 60)
    print("MANUAL TESTING CHECKLIST:")
    print("=" * 60)
    print("✓ 1. Login to application (should work now with correct .env)")
    print("✓ 2. Navigate to PO Details page")
    print("✓ 3. Try updating an actual value (should not get NameError)")
    print("✓ 4. Check browser console for network errors (should be none)")
    print("=" * 60)
