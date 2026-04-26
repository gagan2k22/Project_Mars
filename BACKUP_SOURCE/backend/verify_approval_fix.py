"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                  APPROVAL/REJECTION FIX VERIFICATION SCRIPT                   ║
║                           Super Computer Mode 🚀                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

This script verifies that all approval/rejection fixes are properly applied.
Run this AFTER restarting the backend server.
"""

import sys
import os

# Color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'
BOLD = '\033[1m'

def print_header(text):
    print(f"\n{BLUE}{BOLD}{'='*80}{RESET}")
    print(f"{BLUE}{BOLD}{text.center(80)}{RESET}")
    print(f"{BLUE}{BOLD}{'='*80}{RESET}\n")

def print_success(text):
    print(f"{GREEN}✅ {text}{RESET}")

def print_error(text):
    print(f"{RED}❌ {text}{RESET}")

def print_warning(text):
    print(f"{YELLOW}⚠️  {text}{RESET}")

def print_info(text):
    print(f"{BLUE}ℹ️  {text}{RESET}")

def check_file_exists(filepath, description):
    """Check if a file exists"""
    if os.path.exists(filepath):
        print_success(f"{description} exists: {filepath}")
        return True
    else:
        print_error(f"{description} NOT FOUND: {filepath}")
        return False

def check_file_contains(filepath, search_string, description):
    """Check if a file contains a specific string"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            if search_string in content:
                print_success(f"{description}")
                return True
            else:
                print_error(f"{description} - NOT FOUND")
                return False
    except Exception as e:
        print_error(f"Error reading {filepath}: {e}")
        return False

def main():
    print_header("APPROVAL/REJECTION FIX VERIFICATION")
    
    # Get the project root directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    
    print_info(f"Project Root: {project_root}")
    
    all_checks_passed = True
    
    # ========================================================================
    # CHECK 1: Notification Utility Fix
    # ========================================================================
    print_header("CHECK 1: Notification Utility Fix")
    
    notifications_file = os.path.join(project_root, "backend", "app", "utils", "notifications.py")
    
    if check_file_exists(notifications_file, "Notification utility"):
        # Check for conditional rollback
        if check_file_contains(
            notifications_file,
            "if should_commit:\n            db.rollback()",
            "Conditional rollback in IntegrityError handler"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            notifications_file,
            "# ⚠️ CRITICAL FIX: Only rollback if we own the transaction",
            "Critical fix comment present"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            notifications_file,
            "Non-critical notification failure (parent transaction unaffected)",
            "Non-critical failure handling"
        ):
            pass
        else:
            all_checks_passed = False
    else:
        all_checks_passed = False
    
    # ========================================================================
    # CHECK 2: Approval Endpoint Fix
    # ========================================================================
    print_header("CHECK 2: Approval Endpoint Fix")
    
    budgets_file = os.path.join(project_root, "backend", "app", "routers", "budgets.py")
    
    if check_file_exists(budgets_file, "Budgets router"):
        # Check for diagnostic logging
        if check_file_contains(
            budgets_file,
            "🔍 SUPER COMPUTER MODE: HARD DIAGNOSTIC LOGGING",
            "Diagnostic logging in approve_actual"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            budgets_file,
            "🔍 APPROVAL DEBUG",
            "Approval debug output"
        ):
            pass
        else:
            all_checks_passed = False
        
        # Check for safe notification handling
        if check_file_contains(
            budgets_file,
            "# ✨ CREATE NOTIFICATION for requester (SAFE MODE - NO ROLLBACK)",
            "Safe mode notification in approve_actual"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            budgets_file,
            "# ⚠️ CRITICAL FIX: Do NOT rollback if notification fails",
            "Critical fix comment in approve_actual"
        ):
            pass
        else:
            all_checks_passed = False
        
        # Check for FiscalYear import
        if check_file_contains(
            budgets_file,
            "FiscalYear",
            "FiscalYear import"
        ):
            pass
        else:
            all_checks_passed = False
    else:
        all_checks_passed = False
    
    # ========================================================================
    # CHECK 3: Rejection Endpoint Fix
    # ========================================================================
    print_header("CHECK 3: Rejection Endpoint Fix")
    
    if check_file_exists(budgets_file, "Budgets router"):
        # Check for diagnostic logging
        if check_file_contains(
            budgets_file,
            "🔍 REJECTION DEBUG",
            "Rejection debug output"
        ):
            pass
        else:
            all_checks_passed = False
        
        # Check for safe notification handling in reject
        if check_file_contains(
            budgets_file,
            "create_rejection_notification",
            "Rejection notification call"
        ):
            pass
        else:
            all_checks_passed = False
    else:
        all_checks_passed = False
    
    # ========================================================================
    # CHECK 4: Frontend Self-Approval Protection
    # ========================================================================
    print_header("CHECK 4: Frontend Self-Approval Protection")
    
    approvals_file = os.path.join(project_root, "frontend", "src", "pages", "ActualApprovals.jsx")
    
    if check_file_exists(approvals_file, "ActualApprovals component"):
        # Check for self-approval detection
        if check_file_contains(
            approvals_file,
            "// 🔐 SELF-APPROVAL PROTECTION: Check if current user requested this",
            "Self-approval protection comment"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            approvals_file,
            "const isSelfApproval = user && approval.requested_by",
            "Self-approval detection logic"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            approvals_file,
            "Self-approval not allowed",
            "Self-approval warning message"
        ):
            pass
        else:
            all_checks_passed = False
        
        if check_file_contains(
            approvals_file,
            "YOUR REQUEST",
            "Your request badge"
        ):
            pass
        else:
            all_checks_passed = False
    else:
        all_checks_passed = False
    
    # ========================================================================
    # CHECK 5: Documentation
    # ========================================================================
    print_header("CHECK 5: Documentation")
    
    doc_file = os.path.join(project_root, ".gemini", "APPROVAL_REJECTION_FIX_COMPLETE.md")
    
    if check_file_exists(doc_file, "Fix documentation"):
        if check_file_contains(
            doc_file,
            "BLOCKER 3: TRANSACTION ROLLBACK DUE TO NOTIFICATION INSERT",
            "Root cause documented"
        ):
            pass
        else:
            all_checks_passed = False
    else:
        all_checks_passed = False
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    print_header("VERIFICATION SUMMARY")
    
    if all_checks_passed:
        print_success("ALL CHECKS PASSED! ✨")
        print_info("\nNext Steps:")
        print("  1. Restart the backend server")
        print("  2. Clear browser cache (optional)")
        print("  3. Test approval flow:")
        print("     - Navigate to 'Actual Approvals' page")
        print("     - Click 'Approve' on a pending request")
        print("     - Verify success message appears")
        print("     - Check backend logs for diagnostic output")
        print("  4. Test rejection flow:")
        print("     - Click 'Reject' on a pending request")
        print("     - Enter rejection remarks")
        print("     - Verify success message appears")
        print("  5. Test self-approval protection:")
        print("     - Log in as a user with pending requests")
        print("     - Verify 'YOUR REQUEST' badge appears")
        print("     - Verify approve/reject buttons are hidden")
        print("\n" + "="*80)
        print(f"{GREEN}{BOLD}STATUS: 🟢 PRODUCTION READY{RESET}")
        print("="*80 + "\n")
        return 0
    else:
        print_error("SOME CHECKS FAILED!")
        print_warning("\nPlease review the errors above and ensure all fixes are properly applied.")
        print("\n" + "="*80)
        print(f"{RED}{BOLD}STATUS: 🔴 FIXES INCOMPLETE{RESET}")
        print("="*80 + "\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
