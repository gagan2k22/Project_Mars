import requests

# First login to get token
login_url = "http://localhost:8000/api/auth/login"
login_data = {
    "email": "admin@example.com",
    "password": "password123"
}

print("1. Logging in...")
login_response = requests.post(login_url, json=login_data)
print(f"Login Status: {login_response.status_code}")

if login_response.status_code == 200:
    response_data = login_response.json()
    token = response_data.get("access_token") or response_data.get("token")
    if not token:
        print(f"Response: {response_data}")
        print("❌ No token in response")
        exit(1)
    print(f"✅ Got token: {token[:20]}...")
    
    # Now test net-budget endpoint
    print("\n2. Testing Net Budget endpoint...")
    headers = {"Authorization": f"Bearer {token}"}
    
    net_budget_url = "http://localhost:8000/api/budgets/net-budget?fy=FY2024"
    response = requests.get(net_budget_url, headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ SUCCESS!")
        print(f"Rows: {len(data.get('rows', []))}")
        print(f"Columns: {len(data.get('columns', []))}")
        
        if data.get('rows'):
            first_row = data['rows'][0]
            print(f"\nFirst row sample:")
            print(f"  UID: {first_row.get('uid')}")
            print(f"  Vendor: {first_row.get('vendor')}")
            print(f"  Budget: {first_row.get('budget')}")
    else:
        print(f"❌ ERROR: {response.status_code}")
        print(response.text)
else:
    print(f"❌ Login failed: {login_response.text}")
