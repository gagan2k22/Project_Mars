import requests
import time

# Get a token
login_url = "http://localhost:3000/api/auth/login"
login_data = {"email": "admin@example.com", "password": "password123"}
r = requests.post(login_url, json=login_data)
token = r.json().get('token')
headers = {'Authorization': f'Bearer {token}'}

start = time.time()
url = "http://localhost:3000/api/budgets/tracker?page=0&pageSize=10000&search=&fy=FY2025"
r = requests.get(url, headers=headers)
end = time.time()

print(f"Status Code: {r.status_code}")
print(f"Time taken: {end - start:.2f}s")
if r.status_code == 200:
    data = r.json()
    print(f"Total Count: {data.get('totalCount')}")
    print(f"Rows count: {len(data.get('rows', []))}")
else:
    print(f"Error: {r.text}")
