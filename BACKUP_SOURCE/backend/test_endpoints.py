import requests

# Test if endpoint exists
print("Testing endpoint availability...")

# Test health endpoint first
health_url = "http://localhost:8000/api/health"
print(f"\n1. Testing health endpoint: {health_url}")
health_response = requests.get(health_url)
print(f"Status: {health_response.status_code}")
if health_response.status_code == 200:
    print(f"Response: {health_response.json()}")

# Test login
login_url = "http://localhost:8000/api/auth/login"
print(f"\n2. Testing login: {login_url}")
login_response = requests.post(login_url, json={
    "email": "admin@example.com",
    "password": "password123"
})
print(f"Status: {login_response.status_code}")

if login_response.status_code == 200:
    token = login_response.json().get("token")
    print(f"✅ Got token")
    
    # Test budget tracker endpoint (known working)
    print(f"\n3. Testing budget tracker endpoint...")
    tracker_url = "http://localhost:8000/api/budgets/tracker?page=0&pageSize=10&search=&fy=FY2024"
    tracker_response = requests.get(tracker_url, headers={"Authorization": f"Bearer {token}"})
    print(f"Status: {tracker_response.status_code}")
    if tracker_response.status_code == 200:
        data = tracker_response.json()
        print(f"✅ Tracker works! Rows: {len(data.get('rows', []))}")
    
    # Test net-budget endpoint
    print(f"\n4. Testing net-budget endpoint...")
    net_budget_url = "http://localhost:8000/api/budgets/net-budget?fy=FY2024"
    net_budget_response = requests.get(net_budget_url, headers={"Authorization": f"Bearer {token}"})
    print(f"Status: {net_budget_response.status_code}")
    print(f"Response: {net_budget_response.text[:500]}")
    
    if net_budget_response.status_code == 200:
        data = net_budget_response.json()
        print(f"✅ Net Budget works! Rows: {len(data.get('rows', []))}")
    else:
        print(f"❌ Net Budget failed")
