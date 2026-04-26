# OPEX Manager - Complete System Startup Script
# Starts both backend and frontend servers automatically

Write-Host "`n" -NoNewline
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║         OPEX MANAGER - COMPLETE SYSTEM STARTUP                   ║" -ForegroundColor Cyan
Write-Host "║              Super Computer Mode 🚀                              ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host "`n"

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendPath = Join-Path $scriptDir "backend"
$frontendPath = Join-Path $scriptDir "frontend"

Write-Host "📁 Project Root: $scriptDir" -ForegroundColor Blue
Write-Host "`n"

# Check if backend directory exists
if (-not (Test-Path $backendPath)) {
    Write-Host "❌ Backend directory not found: $backendPath" -ForegroundColor Red
    Write-Host "   Please run this script from the project root directory" -ForegroundColor Yellow
    pause
    exit 1
}

# Check if frontend directory exists
if (-not (Test-Path $frontendPath)) {
    Write-Host "❌ Frontend directory not found: $frontendPath" -ForegroundColor Red
    Write-Host "   Please run this script from the project root directory" -ForegroundColor Yellow
    pause
    exit 1
}

# Step 1: Check for running processes
Write-Host "🔍 Step 1: Checking for running processes..." -ForegroundColor Yellow

$port8000 = netstat -ano | findstr ":8000.*LISTENING"
$port5173 = netstat -ano | findstr ":5173.*LISTENING"

if ($port8000) {
    Write-Host "   ⚠️  Port 8000 already in use (Backend may be running)" -ForegroundColor Yellow
    $stopBackend = Read-Host "   Stop existing backend? (Y/N)"
    if ($stopBackend -eq 'Y' -or $stopBackend -eq 'y') {
        Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force
        Write-Host "   ✅ Stopped existing backend processes" -ForegroundColor Green
        Start-Sleep -Seconds 2
    }
}

if ($port5173) {
    Write-Host "   ⚠️  Port 5173 already in use (Frontend may be running)" -ForegroundColor Yellow
    $stopFrontend = Read-Host "   Stop existing frontend? (Y/N)"
    if ($stopFrontend -eq 'Y' -or $stopFrontend -eq 'y') {
        Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force
        Write-Host "   ✅ Stopped existing frontend processes" -ForegroundColor Green
        Start-Sleep -Seconds 2
    }
}

# Step 2: Start Backend
Write-Host "`n🚀 Step 2: Starting Backend Server..." -ForegroundColor Yellow
Write-Host "   Location: $backendPath" -ForegroundColor Gray
Write-Host "   Port: 8000" -ForegroundColor Gray
Write-Host "   Command: python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor Gray

# Start backend in new window
$backendTitle = "OPEX Manager - Backend Server (Port 8000)"
$backendCommand = "set PYTHONPATH=.; `$env:PYTHONPATH; cd /d `"$backendPath`"; python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$host.ui.RawUI.WindowTitle = '$backendTitle'; `$env:PYTHONPATH = '$backendPath'; Set-Location '$backendPath'; python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

Write-Host "   ✅ Backend server starting (with PYTHONPATH fix)..." -ForegroundColor Green
Write-Host "   ⏳ Waiting 5 seconds for backend to initialize..." -ForegroundColor Gray
Start-Sleep -Seconds 5

# Verify backend started
$backendRunning = netstat -ano | findstr ":8000.*LISTENING"
if ($backendRunning) {
    Write-Host "   ✅ Backend is now listening on port 8000" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  Backend may still be starting... check the backend window" -ForegroundColor Yellow
}

# Step 3: Start Frontend
Write-Host "`n🚀 Step 3: Starting Frontend Server..." -ForegroundColor Yellow
Write-Host "   Location: $frontendPath" -ForegroundColor Gray
Write-Host "   Port: 5173" -ForegroundColor Gray
Write-Host "   Command: npm run dev" -ForegroundColor Gray

# Start frontend in new window
$frontendTitle = "OPEX Manager - Frontend Server (Port 5173)"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$frontendPath'; `$host.ui.RawUI.WindowTitle = '$frontendTitle'; npm run dev"

Write-Host "   ✅ Frontend server starting..." -ForegroundColor Green
Write-Host "   ⏳ Waiting 5 seconds for frontend to initialize..." -ForegroundColor Gray
Start-Sleep -Seconds 5

# Verify frontend started
$frontendRunning = netstat -ano | findstr ":5173.*LISTENING"
if ($frontendRunning) {
    Write-Host "   ✅ Frontend is now listening on port 5173" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  Frontend may still be starting... check the frontend window" -ForegroundColor Yellow
}

# Step 4: Summary
Write-Host "`n" -NoNewline
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║                    ✅ SERVERS STARTED                             ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host "`n"

Write-Host "📊 Server Status:" -ForegroundColor Cyan
Write-Host "   Backend:  http://localhost:8000 $(if ($backendRunning) { '✅' } else { '⏳' })" -ForegroundColor White
Write-Host "   Frontend: http://localhost:5173 $(if ($frontendRunning) { '✅' } else { '⏳' })" -ForegroundColor White
Write-Host "   API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "`n"

Write-Host "🔍 Health Check:" -ForegroundColor Cyan
Write-Host "   Testing backend health endpoint..." -ForegroundColor Gray

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
    if ($response.StatusCode -eq 200) {
        Write-Host "   ✅ Backend health check passed!" -ForegroundColor Green
        $healthData = $response.Content | ConvertFrom-Json
        Write-Host "      Status: $($healthData.status)" -ForegroundColor Gray
        Write-Host "      Version: $($healthData.version)" -ForegroundColor Gray
        Write-Host "      Database: $($healthData.db)" -ForegroundColor Gray
    }
} catch {
    Write-Host "   ⚠️  Backend health check failed (may still be starting)" -ForegroundColor Yellow
    Write-Host "      Wait 10-15 seconds and try: http://localhost:8000/api/health" -ForegroundColor Gray
}

Write-Host "`n📝 Next Steps:" -ForegroundColor Cyan
Write-Host "   1. Wait 10-15 seconds for servers to fully start" -ForegroundColor White
Write-Host "   2. Open browser: http://localhost:5173" -ForegroundColor White
Write-Host "   3. Login with admin credentials" -ForegroundColor White
Write-Host "   4. Verify dashboard shows real data" -ForegroundColor White
Write-Host "   5. Check Network tab (F12) shows 200 OK responses" -ForegroundColor White
Write-Host "`n"

Write-Host "🔍 Verification Checklist:" -ForegroundColor Cyan
Write-Host "   [ ] Backend window shows 'Application startup complete'" -ForegroundColor White
Write-Host "   [ ] Frontend window shows 'ready in xxx ms'" -ForegroundColor White
Write-Host "   [ ] Login successful" -ForegroundColor White
Write-Host "   [ ] Dashboard shows real numbers (not ₹0)" -ForegroundColor White
Write-Host "   [ ] Network tab shows 200 OK (not failed)" -ForegroundColor White
Write-Host "`n"

Write-Host "📖 Documentation:" -ForegroundColor Cyan
Write-Host "   Full guide: .gemini\ALL_REMAINING_ISSUES_FIX.md" -ForegroundColor White
Write-Host "   Quick fix: .gemini\QUICK_FIX_CONNECTIVITY.md" -ForegroundColor White
Write-Host "`n"

Write-Host "🛑 To Stop Servers:" -ForegroundColor Cyan
Write-Host "   Close the backend and frontend PowerShell windows" -ForegroundColor White
Write-Host "   Or press Ctrl+C in each window" -ForegroundColor White
Write-Host "`n"

# Ask if user wants to open browser
$openBrowser = Read-Host "Open browser to http://localhost:5173? (Y/N)"
if ($openBrowser -eq 'Y' -or $openBrowser -eq 'y') {
    Start-Sleep -Seconds 3  # Give frontend a bit more time
    Start-Process "http://localhost:5173"
    Write-Host "   ✅ Browser opened" -ForegroundColor Green
}

Write-Host "`n✨ System startup complete!" -ForegroundColor Green
Write-Host "`nPress any key to exit this window (servers will keep running)..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
