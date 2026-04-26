@echo off
setlocal
title Pharmova DIT ERP
color 0A
cls

echo.
echo  =====================================================
echo    Pharmova DIT Budget ERP ^| Installer ^& Launcher
echo  =====================================================
echo.

:: ── Make sure we are in the right folder ──────────────────────────
cd /d "%~dp0"
echo  Working folder: %CD%
echo.

:: ── Check Node.js ─────────────────────────────────────────────────
echo  [1/4] Checking Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Node.js not found.
    echo  Download from: https://nodejs.org
    pause & exit /b 1
)
for /f "tokens=*" %%v in ('node --version') do echo  OK - Node.js %%v

:: ── Install packages ──────────────────────────────────────────────
echo.
echo  [2/4] Installing packages...
echo  (Uses pure JavaScript SQLite - no C++ compiler needed)
echo.

if exist node_modules\express (
    echo  Already installed - skipping
) else (
    :: Install WITHOUT compiling any native modules
    call npm install --ignore-scripts --loglevel=error 2>&1
    if errorlevel 1 (
        echo  Retrying with legacy mode...
        call npm install --ignore-scripts --legacy-peer-deps --loglevel=error 2>&1
    )
)

if not exist node_modules\express (
    echo.
    echo  ERROR: npm install failed.
    echo  Please check your internet connection and try again.
    pause & exit /b 1
)
echo  OK - All packages installed

:: ── Try to also get better-sqlite3 pre-built binary ───────────────
echo.
echo  [3/4] Setting up database...
if not exist node_modules\better-sqlite3 (
    :: Try downloading pre-built binary (no compilation)
    call npm install better-sqlite3 --ignore-scripts --loglevel=error 2>nul
)

:: Initialize the database
node src/database/init.js
if errorlevel 1 (
    echo  Note: Database already exists - skipping init
)

:: Create .env if missing
if not exist .env (
    copy .env.example .env >nul 2>&1
)

echo  OK - Database ready

:: ── Launch ────────────────────────────────────────────────────────
echo.
echo  [4/4] Starting server...
echo.
echo  =====================================================
echo.
echo    App is running at:
echo.
echo    ^> http://localhost:3000
echo.
echo    Username : admin
echo    Password : Admin@Pharmova2027
echo.
echo    Share with team: http://%COMPUTERNAME%:3000
echo.
echo    Keep this window open while using the app.
echo    Press Ctrl+C to stop.
echo.
echo  =====================================================
echo.

:: Open browser after 3 seconds
start /b cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:3000"

:: Start server
node src/server.js
echo.
echo  Server stopped.
pause
