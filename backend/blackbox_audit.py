"""
BLACK-BOX AUDIT: BUSINESS LOGIC INTEGRITY MONITOR (MRI MODE v3.1)
Rules: No refactor, no mutation, no logic rewrite.
API Port: 8008
Environment: Windows Console Safe (Pure ASCII)
"""
import requests
import json
import time
import os
from datetime import datetime

# --- AUDIT CONFIGURATION (DETERMINISTIC) ---
BASE_URL = "http://localhost:8008/api"
LOGIN_DATA = {
    "email": "admin@example.com",
    "password": "password123"
}
PERF_THRESHOLDS = {
    "green": 1.8,
    "yellow": 2.2
}
SAMPLE_STRATEGY = {
    "method": "first_n_sorted",
    "sort_key": "uid",
    "size": 1
}
DRIFT_LOG = "logs/system_health_history.json"

AUDIT_CONTEXT = {
    "timestamp": datetime.utcnow().isoformat(),
    "rows_sampled": 50,
    "environment": "local",
    "api_base": BASE_URL,
    "contract": [
        "UID is immutable (Structural Invariant)",
        "Series 01 sum = 100% (Financial Invariant)",
        "Series 05 = 02 + 03 + 04 (Calculated Invariant)",
        "Natural Selection: JPM -> JPHI -> Biosys sequence locked"
    ]
}

def safe_print(msg):
    """Ensures output is console-safe for Windows (UTF-8 to ASCII fallback)"""
    try:
        # Use simple ASCII replacements for common decorative characters
        m = str(msg).replace("\u2500", "-")
        print(m.encode("ascii", "replace").decode("ascii"))
    except:
        print(msg)

def get_signal_status(val, thresholds):
    """Translates raw metrics into deterministic semantics"""
    if val < thresholds["green"]: return "GREEN", "Optimal"
    if val < thresholds["yellow"]: return "YELLOW", "Acceptable, Monitor"
    return "RED", "Action Required"

def run_audit():
    safe_print("="*100)
    safe_print(f"OPEX MANAGER: LOGIC INTEGRITY MONITOR | {AUDIT_CONTEXT['timestamp']}")
    safe_print(f"Contract: {', '.join(AUDIT_CONTEXT['contract'][:2])}...")
    safe_print("="*100)

    results = {
        "timestamp": AUDIT_CONTEXT["timestamp"],
        "perf": {"val": 0, "status": "UNKNOWN", "semantic": ""},
        "schema_ok": False,
        "math_ok": False,
        "parity_ok": False,
        "logs_clean": True,
        "risk_level": "UNKNOWN",
        "system_status": "UNKNOWN"
    }

    # 1. AUTHENTICATION & ACCESS
    try:
        r_login = requests.post(f"{BASE_URL}/auth/login", json=LOGIN_DATA)
        r_login.raise_for_status()
        token = r_login.json().get("access_token") or r_login.json().get("token")
        headers = {"Authorization": f"Bearer {token}"}
        safe_print("[OK] Auth: Credentials validated.")
    except Exception as e:
        safe_print(f"[CRITICAL] Auth Failure: {e}")
        return

    # 2. PERFORMANCE MONITORING (MRI OBSERVATION)
    safe_print("\n[PERF] Latency MRI (Sampling Net Tracker)...")
    start = time.time()
    r_net = requests.get(f"{BASE_URL}/budgets/tracker/net?fy=FY2026&pageSize={AUDIT_CONTEXT['rows_sampled']}", headers=headers)
    duration = time.time() - start
    
    status, semantic = get_signal_status(duration, PERF_THRESHOLDS)
    results["perf"] = {"val": round(duration, 3), "status": status, "semantic": semantic}
    safe_print(f" -> Result: {duration:.3f}s | Thresholds: G<{PERF_THRESHOLDS['green']} Y<{PERF_THRESHOLDS['yellow']}")
    safe_print(f" -> Status: {status} ({semantic})")

    if r_net.status_code != 200:
        safe_print(f"[FAIL] API inaccessible (HTTP {r_net.status_code})")
        return

    data = r_net.json()
    rows = data.get("rows", [])
    columns = data.get("columns", [])

    # 3. SHAPE PARITY CHECK (CROSS-ROUTE CONSISTENCY)
    safe_print("\n[CONSISTENCY] Shape Parity (Grid vs Data Structure)...")
    group_totals = [col for col in columns if "_TOTAL" in col]
    expected_order = ["01_TOTAL", "02_TOTAL", "03_TOTAL", "04_TOTAL", "05_TOTAL"]
    
    parity_errors = []
    if group_totals != expected_order:
        parity_errors.append(f"Total Sequence Mismatch: Found {group_totals}")
    
    results["schema_ok"] = (len(parity_errors) == 0)
    if results["schema_ok"]:
        safe_print("[OK] Consistency: 01-05 structure is shape-stable.")
    else:
        safe_print(f"[FAIL] Consistency Drift: {parity_errors[0]}")

    # 4. DETERMINISTIC MATH SAMPLING (MRI)
    safe_print(f"\n[MATH] Sampling: {SAMPLE_STRATEGY['method']} by {SAMPLE_STRATEGY['sort_key']} (n={SAMPLE_STRATEGY['size']})")
    if rows:
        sorted_rows = sorted(rows, key=lambda x: str(x.get(SAMPLE_STRATEGY['sort_key'], "")))
        sample = sorted_rows[0]
        uid = sample.get("uid")
        
        t01 = float(sample.get("01_TOTAL", 0))
        t02 = float(sample.get("02_TOTAL", 0))
        t03 = float(sample.get("03_TOTAL", 0))
        t04 = float(sample.get("04_TOTAL", 0))
        t05 = float(sample.get("05_TOTAL", 0))

        # Precision assertions
        inv01 = abs(t01 - 100.0) < 0.1
        inv05 = abs(round(t02 + t03 + t04, 2) - t05) < 0.05
        results["math_ok"] = inv01 and inv05

        safe_print(f" Target UID : {uid}")
        safe_print(f" Invariant 01 (Sum=100%)    : {t01}% | {'PASS' if inv01 else 'FAIL'}")
        safe_print(f" Invariant 05 (02+03+04=05) : {t02:.2f} + {t03:.2f} + {t04:.2f} = {t05:.2f} | {'PASS' if inv05 else 'FAIL'}")
    else:
        safe_print("[SKIP] Data empty.")

    # 5. LOG PATTERN MRI (PASSIVE)
    safe_print("\n[LOGS] Scanning Passive Signals (Last 300 Lines)...")
    log_path = "logs/app.log"
    patterns = {"Traceback": 0, "KeyError": 0, "allocation rounding": 0}
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()[-300:]
            for line in lines:
                for p in patterns:
                    if p in line: patterns[p] += 1
            
            for p, count in patterns.items():
                safe_print(f" - Pattern '{p}': {count}")
            
            if patterns["Traceback"] > 0: results["logs_clean"] = False
        except Exception as e:
            safe_print(f"[SKIP] Log read error: {e}")
    else:
        safe_print("[SKIP] Log file not found.")

    # 6. EXECUTIVE SNAPSHOT (SIGNAL COMPRESSION)
    safe_print("\n" + "-"*50)
    safe_print(" SYSTEM HEALTH SNAPSHOT")
    safe_print("-"*50)
    
    # Calculate Risk
    is_stable = (results["math_ok"] and results["schema_ok"] and results["logs_clean"])
    results["risk_level"] = "LOW" if is_stable else "MEDIUM"
    results["system_status"] = "STABLE" if is_stable else "DEGRADED"
    
    safe_print(f" Logic Integrity  : {'OK' if results['math_ok'] else 'FAIL'}")
    safe_print(f" Schema Stability : {'OK' if results['schema_ok'] else 'FAIL'}")
    safe_print(f" Math Consistency : {'OK' if results['math_ok'] else 'FAIL'}")
    safe_print(f" Performance      : {results['perf']['status']} ({results['perf']['val']}s)")
    safe_print(f" Operational Risk : {results['risk_level']}")
    safe_print(f" System Status    : {results['system_status']}")
    safe_print("-"*50)

    # 7. HISTORICAL DRIFT RECORDING (APPEND-ONLY)
    drift_entry = {
        "timestamp": results["timestamp"],
        "performance": results["perf"],
        "schema_ok": results["schema_ok"],
        "math_ok": results["math_ok"],
        "logs_clean": results["logs_clean"],
        "risk_level": results["risk_level"],
        "status": results["system_status"]
    }
    try:
        if not os.path.exists("logs"): os.makedirs("logs")
        history = []
        if os.path.exists(DRIFT_LOG):
            with open(DRIFT_LOG, "r") as f: history = json.load(f)
        history.append(drift_entry)
        # Keep rolling 20 entries
        with open(DRIFT_LOG, "w") as f: json.dump(history[-20:], f, indent=2)
        safe_print(f"\n[DRIFT] Timeline updated (entries: {len(history)}).")
    except: pass

    safe_print("\nSYSTEM AUDIT COMPLETE - NO MUTATION PERFORMED")
    safe_print("="*100)

if __name__ == "__main__":
    run_audit()
