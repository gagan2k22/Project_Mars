import requests

url = "http://localhost:3000/api/budgets/xls"
files = {'file': open('backend/test_budget.xlsx', 'rb')}
data = {'fy': 'FY2025'}

# Get a token first (admin)
login_url = "http://localhost:3000/api/auth/login"
login_data = {"email": "admin@example.com", "password": "password123"}
r = requests.post(login_url, json=login_data)
token = r.json().get('token')

headers = {'Authorization': f'Bearer {token}'}

r = requests.post(url, files=files, data=data, headers=headers)
print(f"Status Code: {r.status_code}")
print(f"Response: {r.text}")
