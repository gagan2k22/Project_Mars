@echo off
setlocal

echo [*] Starting OPEX Manager Fast Run...

:: 1. Validation: Ensure we are in the root directory
if not exist backend\app\main.py (
    echo [!] ERROR: Could not find backend/app/main.py. 
    echo [!] Please run this script from the project root.
    exit /b 1
)

:: 2. Root dependencies
if not exist node_modules (
    echo [!] Root dependencies missing. Installing...
    call npm install --prefer-offline --no-audit --silent
    if %errorLevel% neq 0 (
        echo [!] npm install failed. Aborting.
        exit /b 1
    )
)

:: 3. Frontend dependencies
if not exist frontend\node_modules (
    echo [!] Frontend dependencies missing. Installing...
    cd frontend && call npm install --legacy-peer-deps --prefer-offline --no-audit --silent
    if %errorLevel% neq 0 (
        echo [!] Frontend install failed. Aborting.
        cd ..
        exit /b 1
    )
    cd ..
)

:: 4. Backend requirements
:: Checking for virtual environment - recommended for python
if not exist backend\venv (
    echo [!] WARNING: backend/venv not found. Using system python.
    echo [*] Installing backend requirements...
    cd backend && pip install -r requirements.txt --quiet
    if %errorLevel% neq 0 (
        echo [!] Backend requirements install failed. Aborting.
        cd ..
        exit /b 1
    )
    cd ..
)

:: 5. Launch
echo [*] Launching Application (Concurrent Mode)...
call npm run dev

endlocal
