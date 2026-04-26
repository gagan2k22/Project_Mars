import requests

# Get a token first (admin)
login_url = "http://localhost:3000/api/auth/login"
login_data = {"email": "admin@example.com", "password": "password123"}
r = requests.post(login_url, json=login_data)
token = r.json().get('token')
headers = {'Authorization': f'Bearer {token}'}

url = "http://localhost:3000/api/budgets/tracker?page=0&pageSize=10&search=&fy=FY2025"
r = requests.get(url, headers=headers)
print(f"Status Code: {r.status_code}")
print(f"Total Count: {r.json().get('totalCount')}")
print(f"Rows count: {len(r.json().get('rows', []))}")
if len(r.json().get('rows', [])) > 0:
    print(f"First row: {r.json().get('rows')[0]}")
