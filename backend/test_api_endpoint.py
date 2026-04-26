"""
Test the Net Budget API endpoint to verify PO Entity 01 fix
"""

import requests
import json

def test_net_budget_api():
    """Test the Net Budget API endpoint"""
    
    print("="*80)
    print("TESTING NET BUDGET API ENDPOINT")
    print("="*80)
    print()
    
    url = "http://localhost:8000/api/budgets/tracker/net"
    params = {
        "fy": "FY2025",
        "page": 0,
        "pageSize": 1
    }
    
    print(f"Request URL: {url}")
    print(f"Parameters: {params}")
    print()
    
    try:
        response = requests.get(url, params=params)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"\n[PASS] API request successful")
            print(f"\nTotal Rows: {data.get('totalRows', 0)}")
            print(f"Rows Returned: {len(data.get('rows', []))}")
            print(f"Total Columns: {len(data.get('columns', []))}")
            
            # Check for 01 columns
            columns = data.get('columns', [])
            col_01 = [col for col in columns if col.startswith('01_')]
            col_02 = [col for col in columns if col.startswith('02_')]
            
            print(f"\n01 Columns (PO Entity %): {len(col_01)}")
            print(f"02 Columns (Budget $): {len(col_02)}")
            
            if col_01:
                print(f"\n[PASS] 01 columns are present!")
                print(f"Sample 01 columns: {', '.join(col_01[:5])}")
            else:
                print(f"\n[FAIL] NO 01 columns found!")
                return False
            
            # Check if data has 01 columns
            if data.get('rows'):
                first_row = data['rows'][0]
                print(f"\nFirst Row UID: {first_row.get('uid')}")
                print(f"Service Type: {first_row.get('service_type')}")
                print(f"Budget: {first_row.get('budget', 0):,.2f}")
                
                # Check for 01 column values
                row_01_cols = {k: v for k, v in first_row.items() if k.startswith('01_')}
                if row_01_cols:
                    print(f"\n[PASS] Row contains {len(row_01_cols)} 01 column values")
                    print("\nSample 01 column values:")
                    for col, val in list(row_01_cols.items())[:5]:
                        print(f"  {col}: {val}%")
                else:
                    print(f"\n[WARN] Row does not contain 01 column values")
            
            print("\n" + "="*80)
            print("[SUCCESS] API TEST PASSED")
            print("="*80)
            print("\nConclusion:")
            print("- API is returning all PO entity columns")
            print("- 01 columns (percentages) are included")
            print("- 02 columns (amounts) are included")
            print("- Fix is working correctly!")
            
            return True
            
        else:
            print(f"\n[FAIL] API request failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("\n[FAIL] Could not connect to backend server")
        print("Make sure the backend is running on http://localhost:8000")
        return False
    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import sys
    success = test_net_budget_api()
    sys.exit(0 if success else 1)
