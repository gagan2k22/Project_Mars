@echo off
title OPEX Manager - Application Launcher
setlocal ENABLEDELAYEDEXPANSION

echo =========================================
echo   OPEX MANAGER - FULL APPLICATION START
echo =========================================

REM Change to script directory
cd /d "%~dp0"

REM 1. Start Docker
echo [1/7] Starting Docker...
call docker-start.bat
if errorlevel 1 goto :error

REM 2. Setup Redis
echo [2/7] Setting up Redis...
call setup-redis.bat
if errorlevel 1 goto :error

REM 3. Restore Dependencies
echo [3/7] Restoring dependencies...
call restore-dependencies.bat
if errorlevel 1 goto :error

REM 4. Update Dependencies (optional)
echo [4/7] Updating dependencies...
if exist "update-dependencies.bat" (
    call update-dependencies.bat
)

REM 5. Start Backend
echo [5/7] Starting Backend Server...
start cmd /k "cd /d %~dp0 && start-server.bat"

REM 6. Fast Run (Frontend)
echo [6/7] Starting Frontend...
start cmd /k "cd /d %~dp0 && fast-run.bat"

REM 7. Show Logs
echo [7/7] Attaching Logs...
start cmd /k "cd /d %~dp0 && docker-logs.bat"

echo =========================================
echo   OPEX MANAGER STARTED SUCCESSFULLY
echo =========================================
pause
exit /b 0

:error
echo ❌ ERROR: Application startup failed
pause
exit /b 1
