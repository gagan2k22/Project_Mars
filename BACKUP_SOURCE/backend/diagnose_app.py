import sys
import os

# Set search path to backend
sys.path.insert(0, os.path.abspath('c:/jpm/opex-manager-backup-20260104_124856/backend'))

print("--- DIAGNOSTIC START ---")
try:
    print("1. Importing app.main...")
    from app.main import app
    print("✅ App loaded successfully")
    
    print("\n2. Checking registered routes for /net-budget...")
    found = False
    for route in app.routes:
        if hasattr(route, 'path'):
            if '/net-budget' in route.path:
                print(f"✅ Found route: {route.path} [{route.methods}]")
                found = True
    
    if not found:
        print("❌ CRITICAL: /net-budget route NOT found in app.routes")
        
    print("\n3. Checking budgets.router specifically...")
    from app.routers.budgets import router as budgets_router
    found_in_router = False
    for route in budgets_router.routes:
        if '/net-budget' in route.path:
            print(f"✅ Found route in budgets_router: {route.path}")
            found_in_router = True
            
    if not found_in_router:
        print("❌ CRITICAL: /net-budget route NOT found in budgets_router object")

except Exception as e:
    print(f"💥 ERROR DURING LOADING: {str(e)}")
    import traceback
    traceback.print_exc()

print("--- DIAGNOSTIC END ---")
