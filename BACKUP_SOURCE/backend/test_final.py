import requests

print("1. Logging in...")
login = requests.post("http://localhost:8000/api/auth/login", json={
    "email": "admin@example.com",
    "password": "password123"
})

if login.status_code != 200:
    print(f"Failed to login: {login.text}")
    exit(1)

token = login.json()['token']
headers = {"Authorization": f"Bearer {token}"}

print("\n2. Testing /api/budgets/real-time-budget...")
resp = requests.get("http://localhost:8000/api/budgets/real-time-budget?fy=FY2025", headers=headers)
print(f"Status: {resp.status_code}")
print(f"Response: {resp.text[:200]}")

print("\n3. Testing /api/budgets/tracker (to compare)...")
resp2 = requests.get("http://localhost:8000/api/budgets/tracker?fy=FY2025", headers=headers)
print(f"Status: {resp2.status_code}")
