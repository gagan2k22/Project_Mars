"""
SYSTEM QUALITIES AUDIT (v3.3)
Objective: Evaluate Optimality, Completeness (Total Universe), Performance, and Edge Cases.
Rules: No mutation, no logic touch, read-only observation.
Port: 8008
"""
import requests
import time
import json
import os
import threading
from datetime import datetime

BASE_URL = "http://localhost:8008/api"
LOGIN_DATA = {"email": "admin@example.com", "password": "password123"}

def safe_print(msg):
    try:
        m = str(msg).replace("\u2500", "-")
        print(m.encode("ascii", "replace").decode("ascii"))
    except:
        print(msg)

class SystemQualityAudit:
    def __init__(self):
        self.headers = {}
        self.net_data = {}

    def auth(self):
        r = requests.post(f"{BASE_URL}/auth/login", json=LOGIN_DATA)
        self.headers = {"Authorization": f"Bearer {r.json().get('token')}"}

    def test_o1_redundancy(self):
        safe_print("\n[O-1] Redundant Computation Detection")
        t1 = time.time()
        requests.get(f"{BASE_URL}/budgets/tracker/net?fy=FY2026&pageSize=50", headers=self.headers)
        d1 = time.time() - t1
        time.sleep(1)
        t2 = time.time()
        requests.get(f"{BASE_URL}/budgets/tracker/net?fy=FY2026&pageSize=50", headers=self.headers)
        d2 = time.time() - t2
        safe_print(f" -> Result: {'PASS' if d2 <= d1*1.1 else 'YELLOW'} (C1: {d1:.3f}s / C2: {d2:.3f}s)")

    def test_c1_completeness(self):
        safe_print("\n[C-1] UID Universe Completeness Check")
        # Refined Invariant: Verify the total count of the universe matches across views
        # tracker.totalCount == tracker_net.totalRows
        r_tr = requests.get(f"{BASE_URL}/budgets/tracker?fy=FY2026&pageSize=10", headers=self.headers)
        r_net = requests.get(f"{BASE_URL}/budgets/tracker/net?fy=FY2026&pageSize=10", headers=self.headers)
        
        tracker_total = r_tr.json().get('totalCount', 0)
        net_total = r_net.json().get('totalRows', 0)
        
        self.net_data = r_net.json()
        
        if tracker_total == net_total and tracker_total > 0:
            safe_print(f" -> Result: PASS (Total Universe Parity: {tracker_total} == {net_total})")
        else:
            safe_print(f" -> Result: FAIL (Universe Mismatch: Budget Tracker {tracker_total} vs Net Budget {net_total})")

    def test_c2_series_completeness(self):
        safe_print("\n[C-2] Series Column Completeness (01-05)")
        rows = self.net_data.get('rows', [])
        expected = ["01_TOTAL", "02_TOTAL", "03_TOTAL", "04_TOTAL", "05_TOTAL"]
        if rows:
            missing = [s for s in expected if s not in rows[0]]
            safe_print(f" -> Result: {'PASS' if not missing else 'FAIL'} (UID: {rows[0].get('uid')})")

    def test_p1_scaling(self):
        safe_print("\n[P-1] Load Sensitivity Gradient")
        for s in [10, 50, 100]:
            t = time.time()
            requests.get(f"{BASE_URL}/budgets/tracker/net?fy=FY2026&pageSize={s}", headers=self.headers)
            safe_print(f" -> PageSize {s:3}: {time.time()-t:.3f}s")

    def test_e_edge_cases(self):
        safe_print("\n[E] Edge-Case Detection")
        rows = self.net_data.get('rows', [])
        found_dedicated = False
        found_zero = False
        
        for r in rows:
            # Check basis or reason as markers
            basis = str(r.get('allocation_basis', '')).lower()
            if 'dedicated' in basis:
                safe_print(f" -> Found Dedicated: {r.get('uid')} (01={r.get('01_TOTAL')})")
                found_dedicated = True
                break
        
        for r in rows:
            if r.get('budget') == 0:
                safe_print(f" -> Found Zero Budget: {r.get('uid')} (02={r.get('02_TOTAL')})")
                found_zero = True
                break
        
        if not found_dedicated: safe_print(" -> [SKIP] No Dedicated services in sample.")
        if not found_zero: safe_print(" -> [SKIP] No Zero Budget rows in sample.")

    def run(self):
        self.auth()
        self.test_o1_redundancy()
        self.test_c1_completeness()
        self.test_c2_series_completeness()
        self.test_p1_scaling()
        self.test_e_edge_cases()
        safe_print("\nSYSTEM QUALITY AUDIT COMPLETE")

if __name__ == "__main__":
    SystemQualityAudit().run()
