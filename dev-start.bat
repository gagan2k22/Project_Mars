@echo off
setlocal

REM dev-start.bat - Launch backend and frontend dev servers in separate windows

REM Start backend (use virtualenv if present)
if exist "%~dp0backend\.venv\Scripts\activate.bat" (
    start "OPEX Backend" cmd /k "cd /d "%~dp0backend%" && call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
) else (
    start "OPEX Backend" cmd /k "cd /d "%~dp0backend%" && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
)

REM Start frontend
if exist "%~dp0frontend\package.json" (
    start "OPEX Frontend" cmd /k "cd /d "%~dp0frontend%" && npm.cmd run dev"
) else (
    echo Frontend package.json not found in %~dp0frontend%
)

echo Launched dev servers.
endlocal
