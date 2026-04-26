"""
Comprehensive Test Script for OPEX Manager
Tests all critical APIs and functions to ensure everything works correctly
"""
import requests
import json
import sys
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:3000/api"
TEST_EMAIL = "admin@example.com"
TEST_PASSWORD = "password123"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

class TestRunner:
    def __init__(self):
        self.token = None
        self.passed = 0
        self.failed = 0
        self.tests_run = 0
    
    def print_header(self, text):
        print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
        print(f"{Colors.BLUE}{text:^60}{Colors.END}")
        print(f"{Colors.BLUE}{'='*60}{Colors.END}\n")
    
    def print_test(self, name, passed, message=""):
        self.tests_run += 1
        if passed:
            self.passed += 1
            print(f"{Colors.GREEN}✓{Colors.END} {name}")
        else:
            self.failed += 1
            print(f"{Colors.RED}✗{Colors.END} {name}")
            if message:
                print(f"  {Colors.RED}Error: {message}{Colors.END}")
    
    def print_summary(self):
        print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
        print(f"{Colors.BLUE}Test Summary{Colors.END}")
        print(f"{Colors.BLUE}{'='*60}{Colors.END}")
        print(f"Total Tests: {self.tests_run}")
        print(f"{Colors.GREEN}Passed: {self.passed}{Colors.END}")
        print(f"{Colors.RED}Failed: {self.failed}{Colors.END}")
        
        if self.failed == 0:
            print(f"\n{Colors.GREEN}✓ All tests passed! Application is working correctly.{Colors.END}\n")
        else:
            print(f"\n{Colors.RED}✗ Some tests failed. Please review the errors above.{Colors.END}\n")
    
    def test_login(self):
        """Test user authentication"""
        self.print_header("Testing Authentication")
        
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.token = data.get('token')
                self.print_test("Login successful", True)
                self.print_test("Token received", self.token is not None)
                return True
            else:
                self.print_test("Login", False, f"Status code: {response.status_code}")
                return False
        except Exception as e:
            self.print_test("Login", False, str(e))
            return False
    
    def get_headers(self):
        """Get authorization headers"""
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_health(self):
        """Test health endpoint"""
        self.print_header("Testing Health Endpoint")
        
        try:
            response = requests.get(f"{BASE_URL}/health")
            self.print_test("Health check", response.status_code == 200)
            
            if response.status_code == 200:
                data = response.json()
                self.print_test("Health status OK", data.get('status') == 'ok')
        except Exception as e:
            self.print_test("Health check", False, str(e))
    
    def test_fiscal_years(self):
        """Test fiscal years endpoint"""
        self.print_header("Testing Fiscal Years")
        
        try:
            response = requests.get(
                f"{BASE_URL}/budgets/fys",
                headers=self.get_headers()
            )
            self.print_test("Get fiscal years", response.status_code == 200)
            
            if response.status_code == 200:
                fys = response.json()
                self.print_test("Fiscal years returned", isinstance(fys, list))
                if isinstance(fys, list) and len(fys) > 0:
                    print(f"  Available FYs: {', '.join(fys)}")
        except Exception as e:
            self.print_test("Get fiscal years", False, str(e))
    
    def test_budget_tracker(self):
        """Test budget tracker endpoint"""
        self.print_header("Testing Budget Tracker")
        
        try:
            response = requests.get(
                f"{BASE_URL}/budgets/tracker?page=0&pageSize=10&fy=FY2025",
                headers=self.get_headers()
            )
            self.print_test("Get budget tracker", response.status_code == 200)
            
            if response.status_code == 200:
                data = response.json()
                self.print_test("Response has rows", 'rows' in data)
                self.print_test("Response has totalCount", 'totalCount' in data)
                
                if 'rows' in data:
                    print(f"  Total records: {data.get('totalCount', 0)}")
                    print(f"  Records fetched: {len(data.get('rows', []))}")
        except Exception as e:
            self.print_test("Get budget tracker", False, str(e))
    
    def test_master_data(self):
        """Test master data endpoints"""
        self.print_header("Testing Master Data Endpoints")
        
        endpoints = [
            ("budget-heads", "Budget Heads"),
            ("towers", "Towers"),
            ("po-entities", "PO Entities"),
            ("allocation-types", "Allocation Types"),
            ("allocation-bases", "Allocation Bases"),
            ("currencies", "Currencies")
        ]
        
        for endpoint, name in endpoints:
            try:
                response = requests.get(
                    f"{BASE_URL}/master/{endpoint}",
                    headers=self.get_headers()
                )
                self.print_test(f"Get {name}", response.status_code == 200)
            except Exception as e:
                self.print_test(f"Get {name}", False, str(e))
    
    def test_import_history(self):
        """Test import history endpoint"""
        self.print_header("Testing Import History")
        
        try:
            response = requests.get(
                f"{BASE_URL}/import-history",
                headers=self.get_headers()
            )
            self.print_test("Get import history", response.status_code == 200)
            
            if response.status_code == 200:
                data = response.json()
                self.print_test("Import history is list", isinstance(data, list))
                print(f"  Total imports: {len(data)}")
        except Exception as e:
            self.print_test("Get import history", False, str(e))
    
    def test_comparison(self):
        """Test comparison endpoint"""
        self.print_header("Testing Comparison Analysis")
        
        try:
            response = requests.get(
                f"{BASE_URL}/budgets/compare-data?fy1=FY2024&fy2=FY2025",
                headers=self.get_headers()
            )
            self.print_test("Get comparison data", response.status_code == 200)
            
            if response.status_code == 200:
                data = response.json()
                self.print_test("Comparison data is list", isinstance(data, list))
                print(f"  Comparison records: {len(data)}")
        except Exception as e:
            self.print_test("Get comparison data", False, str(e))
    
    def test_boa_allocation(self):
        """Test BOA allocation endpoint"""
        self.print_header("Testing BOA Allocation")
        
        try:
            response = requests.get(
                f"{BASE_URL}/budgets/boa-allocation?fy=FY2025",
                headers=self.get_headers()
            )
            self.print_test("Get BOA allocation", response.status_code == 200)
            
            if response.status_code == 200:
                data = response.json()
                self.print_test("BOA data has rows", 'rows' in data)
                self.print_test("BOA data has entities", 'entities' in data)
        except Exception as e:
            self.print_test("Get BOA allocation", False, str(e))
    
    def run_all_tests(self):
        """Run all tests"""
        print(f"\n{Colors.YELLOW}Starting OPEX Manager Comprehensive Test Suite{Colors.END}")
        print(f"{Colors.YELLOW}Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}")
        
        # Test authentication first
        if not self.test_login():
            print(f"\n{Colors.RED}Authentication failed. Cannot proceed with other tests.{Colors.END}")
            print(f"{Colors.YELLOW}Please ensure the backend server is running on {BASE_URL}{Colors.END}")
            return False
        
        # Run all other tests
        self.test_health()
        self.test_fiscal_years()
        self.test_budget_tracker()
        self.test_master_data()
        self.test_import_history()
        self.test_comparison()
        self.test_boa_allocation()
        
        # Print summary
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    runner = TestRunner()
    success = runner.run_all_tests()
    sys.exit(0 if success else 1)
