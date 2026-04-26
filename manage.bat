@echo off
setlocal enabledelayedexpansion

:MENU
cls
echo ============================================================
echo           OPEX Manager - Command Center (Python/React)
echo ============================================================
echo.
echo  1.  Setup Application (Backend + Frontend)
echo  2.  Run Development Mode (Concurrent)
echo  3.  Run Backend Only
echo  4.  Run Frontend Only
echo  5.  Database: Run Migrations
echo  6.  Database: Seed Initial Data
echo  7.  Cleanup: Remove Cache & Logs
echo  8.  Testing: Run All Tests
echo  9.  Exit
echo.
echo ============================================================
set /p choice="Enter your choice (1-9): "

if "%choice%"=="1" goto SETUP
if "%choice%"=="2" goto DEV
if "%choice%"=="3" goto RUN_BACKEND
if "%choice%"=="4" goto RUN_FRONTEND
if "%choice%"=="5" goto MIGRATE
if "%choice%"=="6" goto SEED
if "%choice%"=="7" goto CLEAN
if "%choice%"=="8" goto TEST
if "%choice%"=="9" goto EXIT
goto MENU

:SETUP
echo.
echo [Setup] Installing root dependencies...
call npm install
echo [Setup] Installing backend dependencies...
cd backend && pip install -r requirements.txt && cd ..
echo [Setup] Installing frontend dependencies...
cd frontend && call npm install --legacy-peer-deps && cd ..
echo.
echo Setup Complete!
pause
goto MENU

:DEV
echo.
echo [Dev] Starting Application (Backend + Frontend)...
call npm run dev
pause
goto MENU

:RUN_BACKEND
echo.
echo [Run] Starting Backend on port 3000...
cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 3000 --reload && cd ..
pause
goto MENU

:RUN_FRONTEND
echo.
echo [Run] Starting Frontend dev server...
cd frontend && npm run dev && cd ..
pause
goto MENU

:MIGRATE
echo.
echo [DB] Running migrations...
cd backend && python migrate.py && cd ..
pause
goto MENU

:SEED
echo.
echo [DB] Seeding initial data...
cd backend && python seed.py && cd ..
pause
goto MENU

:CLEAN
echo.
echo [Clean] Removing temporary files...
call npm run clean
echo Done.
pause
goto MENU

:TEST
echo.
echo [Test] Running tests...
cd backend && python -m pytest && cd ..
pause
goto MENU

:EXIT
echo Goodbye!
exit /b
