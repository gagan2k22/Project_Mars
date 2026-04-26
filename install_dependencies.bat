@echo off
setlocal enabledelayedexpansion

:: OPEX Manager - Windows Dependency Installation Script
:: Architect: Gagan Sharma
:: Copyright © 2026 Gagan Sharma. All Rights Reserved.

title OPEX Manager Installer

echo ==========================================
echo    OPEX Manager - Windows Setup Script   
echo ==========================================

:: 1. Check Prerequisites
echo.
echo [1/5] Checking Prerequisites...

:: Check Node.js
node -v >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not installed. Please install it from https://nodejs.org/
    pause
    exit /b 1
) else (
    for /f "tokens=*" %%v in ('node -v') do set node_version=%%v
    echo ^[OK^] Node.js found (!node_version!)
)

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed. Please install Python 3.10+ from https://python.org/
    pause
    exit /b 1
) else (
    for /f "tokens=*" %%v in ('python --version') do set python_version=%%v
    echo ^[OK^] Python found (!python_version!)
)

:: 2. Backend Setup
echo.
echo [2/5] Setting up Backend...
if not exist "backend" (
    echo [ERROR] Backend directory not found!
    pause
    exit /b 1
)

cd backend

:: Create Virtual Environment
if not exist ".venv" (
    echo Creating Virtual Environment...
    python -m venv .venv
)

:: Install Dependencies
echo Installing Backend Dependencies...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

:: Initial Seed
echo Initializing Database...
python seed.py
call deactivate
cd ..

:: 3. Frontend Setup
echo.
echo [3/5] Setting up Frontend...
if not exist "frontend" (
    echo [ERROR] Frontend directory not found!
    pause
    exit /b 1
)

cd frontend
echo Installing Frontend Dependencies (this may take a few minutes)...
call npm install --legacy-peer-deps
cd ..

:: 4. Environment Configuration
echo.
echo [4/5] Configuring Environment...
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env
        echo ^[OK^] Created .env from .env.example
    ) else (
        echo [WARN] .env.example not found. Manual configuration required.
    )
) else (
    echo ^[OK^] .env already exists
)

:: 5. Final Steps
echo.
echo [5/5] Installation Complete!
echo.
echo To start the application:
echo 1. Open a terminal and run: npm run dev
echo.
echo The application will be available at:
echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000
echo.
echo ==========================================
pause
