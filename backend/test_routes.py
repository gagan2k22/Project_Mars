import requests

# Login first
login_response = requests.post("http://localhost:8000/api/auth/login", json={
    "email": "admin@example.com",
    "password": "password123"
})

token = login_response.json().get("token")
headers = {"Authorization": f"Bearer {token}"}

# Test the test route
print("Testing test-net-budget route...")
test_response = requests.get("http://localhost:8000/api/budgets/test-net-budget", headers=headers)
print(f"Status: {test_response.status_code}")
print(f"Response: {test_response.json()}")

# Test the actual net-budget route
print("\nTesting net-budget route...")
net_response = requests.get("http://localhost:8000/api/budgets/net-budget?fy=FY2024", headers=headers)
print(f"Status: {net_response.status_code}")
print(f"Response: {net_response.text[:500]}")
