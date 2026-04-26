"""
Test the Net Budget API endpoint to verify frontend data
"""
import requests
import json

# Login first
login_url = "http://localhost:8000/api/auth/login"
login_data = {
    "email": "admin@example.com",
    "password": "password123"
}

print("=" * 100)
print("NET BUDGET API ENDPOINT TEST")
print("=" * 100)

try:
    # Login
    print("\n1. Logging in...")
    login_response = requests.post(login_url, json=login_data)
    if login_response.status_code == 200:
        token = login_response.json().get("access_token")
        print(f"   ✅ Login successful, token obtained")
    else:
        print(f"   ❌ Login failed: {login_response.status_code}")
        print(f"   Response: {login_response.text}")
        exit(1)
    
    # Test Net Budget endpoint
    print("\n2. Fetching Net Budget data...")
    headers = {"Authorization": f"Bearer {token}"}
    net_budget_url = "http://localhost:8000/api/budgets/tracker/net?fy=FY2024&page=0&pageSize=10"
    
    response = requests.get(net_budget_url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ API call successful")
        print(f"   Total Rows: {data.get('totalRows', 0)}")
        print(f"   Columns: {len(data.get('columns', []))}")
        print(f"   Sample Columns: {data.get('columns', [])[:5]}")
        
        # Show sample rows
        rows = data.get('rows', [])
        print(f"\n3. Sample Data (first 3 rows):")
        print("-" * 100)
        
        for i, row in enumerate(rows[:3], 1):
            print(f"\nRow {i}:")
            print(f"   UID: {row.get('uid')}")
            print(f"   Vendor: {row.get('vendor')}")
            print(f"   Service Type: {row.get('service_type')}")
            print(f"   PO Entity: {row.get('po_entity')}")
            print(f"   Allocation Basis: {row.get('allocation_basis')}")
            print(f"   Budget: ₹{row.get('budget', 0):,.0f}")
            print(f"   Allocation Reason: {row.get('allocation_reason', 'N/A')}")
            
            # Show entity allocations
            print(f"   Entity Allocations:")
            for key, value in row.items():
                if key.startswith('02_') and value:
                    print(f"      {key}: ₹{value:,.0f}")
        
        # Verify data integrity
        print(f"\n4. Data Integrity Check:")
        print("-" * 100)
        
        for i, row in enumerate(rows[:5], 1):
            budget = row.get('budget', 0)
            allocated_sum = sum(v for k, v in row.items() if k.startswith('02_') and isinstance(v, (int, float)))
            
            if abs(allocated_sum - budget) < 0.01:
                print(f"   Row {i} ({row.get('uid')}): ✅ PASS - Budget: ₹{budget:,.0f}, Allocated: ₹{allocated_sum:,.0f}")
            else:
                print(f"   Row {i} ({row.get('uid')}): ❌ FAIL - Budget: ₹{budget:,.0f}, Allocated: ₹{allocated_sum:,.0f}")
        
        # Check column structure
        print(f"\n5. Column Structure Verification:")
        print("-" * 100)
        columns = data.get('columns', [])
        col_02_count = sum(1 for col in columns if col.startswith('02_'))
        print(f"   Total columns: {len(columns)}")
        print(f"   02_* columns: {col_02_count}")
        print(f"   ✅ All entity columns follow 02_* naming: {col_02_count == len(columns)}")
        
    else:
        print(f"   ❌ API call failed: {response.status_code}")
        print(f"   Response: {response.text}")
    
    print("\n" + "=" * 100)
    print("✅ API TEST COMPLETE")
    print("=" * 100)
    
except Exception as e:
    print(f"\n❌ Error: {str(e)}")
    import traceback
    traceback.print_exc()
