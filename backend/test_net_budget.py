import requests
import json

# Test Net Budget endpoint
url = "http://localhost:8000/api/budgets/net-budget?fy=FY2024"

try:
    print("Testing Net Budget endpoint...")
    print(f"URL: {url}")
    
    response = requests.get(url)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 401:
        print("ERROR: Authentication required")
        print("Response:", response.text)
    elif response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"Rows returned: {len(data.get('rows', []))}")
        print(f"Columns: {len(data.get('columns', []))}")
        
        if data.get('rows'):
            first_row = data['rows'][0]
            print(f"\nFirst row keys: {list(first_row.keys())}")
            print(f"\nFirst row sample:")
            print(f"  UID: {first_row.get('uid')}")
            print(f"  Vendor: {first_row.get('vendor')}")
            print(f"  Service Description: {first_row.get('service_description')}")
            print(f"  Budget: {first_row.get('budget')}")
        else:
            print("⚠️ No rows returned")
    else:
        print(f"ERROR: {response.status_code}")
        print("Response:", response.text)
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
