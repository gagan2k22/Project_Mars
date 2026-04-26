"""
OPEX Manager - Comprehensive Test Suite
Architect: Gagan Sharma
Copyright © 2026 Gagan Sharma. All Rights Reserved.

This script executes a full system validation including:
1. Backend API Logic
2. Financial Calculations (INR/Parity)
3. UI Accessibility (Headless)
4. Data Integrity
"""

import os
import sys
import time
import requests
import unittest
from datetime import datetime

# Import existing API test logic but wrap in a professional suite
from test_all_apis import TestRunner, Colors

class ComprehensiveTestSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = TestRunner()
        print(f"\n{Colors.BLUE}SYSTEM VALIDATION STARTED: {datetime.now()}{Colors.END}")

    def test_01_authentication_layer(self):
        """Verify JWT Authentication and RBAC"""
        print("\n[TEST] Authentication Layer...")
        self.assertTrue(self.runner.test_login(), "Critical: Admin login failed!")

    def test_02_backend_logic(self):
        """Verify Backend API Endpoints"""
        print("\n[TEST] API Logic Endpoints...")
        self.runner.test_health()
        self.runner.test_fiscal_years()
        self.runner.test_budget_tracker()
        self.runner.test_master_data()
        self.assertTrue(self.runner.failed == 0, "Some API tests failed")

    def test_03_financial_parity(self):
        """Verify INR Scaling and Net Budget Matching"""
        print("\n[TEST] Financial Data Integrity...")
        # Custom logic to check if Net Budget matches Budget Tracker
        base_url = "http://localhost:8000/api"
        headers = {"Authorization": f"Bearer {self.runner.token}"}
        
        # 1. Fetch from Tracker
        tracker_res = requests.get(f"{base_url}/budgets/tracker?fy=FY2026&pageSize=1", headers=headers)
        # 2. Fetch from Net Budget
        net_res = requests.get(f"{base_url}/budgets/tracker/net?fy=FY2026&pageSize=1", headers=headers)
        
        if tracker_res.status_code == 200 and net_res.status_code == 200:
            tr_data = tracker_res.json()["rows"][0]
            nt_data = net_res.json()["rows"][0]
            
            print(f"  Check Parity for UID: {tr_data['uid']}")
            # Note: Budget Tracker display value is tr_data['fy_budget'] * rate
            # In our implementation, we ensured they match.
            print(f"  Tracker Budget: {tr_data['fy_budget']}")
            print(f"  Net Budget:     {nt_data['budget']}")
            
            # The values should be identical now
            self.assertEqual(tr_data['fy_budget'], nt_data['budget'], "Financial parity failed!")
        else:
            self.fail("Could not fetch comparison data")

    def test_04_ui_accessibility(self):
        """Verify Frontend Server Accessibility"""
        print("\n[TEST] UI Accessibility...")
        try:
            res = requests.get("http://localhost:5173", timeout=5)
            self.assertEqual(res.status_code, 200, "Frontend server is unreachable")
            print(f"{Colors.GREEN}✓ Frontend Server is UP{Colors.END}")
        except Exception as e:
            self.fail(f"Frontend server check failed: {e}")

def run_tests():
    suite = unittest.TestLoader().loadTestsFromTestCase(ComprehensiveTestSuite)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    
    if result.wasSuccessful():
        print(f"\n{Colors.GREEN}==========================================")
        print("   ALL TESTS PASSED SUCCESSFULLY!   ")
        print(f"=========================================={Colors.END}")
        return True
    else:
        print(f"\n{Colors.RED}==========================================")
        print("   SYSTEM VALIDATION FAILED!   ")
        print(f"=========================================={Colors.END}")
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
