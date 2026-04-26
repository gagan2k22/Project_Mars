@echo off
title OPEX Manager - Web Application Launcher
setlocal ENABLEDELAYEDEXPANSION

echo ========================================================
echo   OPEX MANAGER - AUTO INSTALLER ^& WEB LAUNCHER (VERSION 1)
echo ========================================================
echo.

cd /d "%~dp0"

echo [1/6] Checking required environments...
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [!] Python is not installed or not in PATH. Please install Python.
    if exist "python-3.11.9-amd64.exe" (
        echo Attempting to install Python...
        start /wait python-3.11.9-amd64.exe /quiet InstallAllUsers=1 PrependPath=1
    ) else (
        pause
        exit /b 1
    )
)

where npm >nul 2>nul
if %errorlevel% neq 0 (
    echo [!] Node.js ^(npm^) is not installed. Please install Node.js.
    pause
    exit /b 1
)

echo [2/6] Setting up Docker ^& Redis (if configured)...
if exist "docker-start.bat" (
    call docker-start.bat
)
if exist "setup-redis.bat" (
    call setup-redis.bat
)

echo [3/6] Installing root dependencies...
call npm install --silent

echo [4/6] Installing backend dependencies...
cd backend
python -m pip install -r requirements.txt --quiet
cd ..

echo [5/6] Installing frontend dependencies...
cd frontend
call npm install --legacy-peer-deps --silent
cd ..

echo [6/6] Starting application and opening browser...
start "" "http://localhost:5173"
call npm run dev

pause
