@echo off
echo ========================================
echo  Starting OPEX Manager Backend Server
echo ========================================
echo.

if not exist backend\app\main.py (
    echo [!] ERROR: Could not find backend/app/main.py.
    exit /b 1
)

cd backend

echo [*] Starting FastAPI with Uvicorn...
echo.
python -m uvicorn app.main:app --host 0.0.0.0 --port 3000 --reload

pause
