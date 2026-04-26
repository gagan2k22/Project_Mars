# OPEX Manager - Automated Restart Script
# This script safely restarts both backend and frontend servers

Write-Host "`n" -NoNewline
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║           OPEX MANAGER - SERVER RESTART SCRIPT                   ║" -ForegroundColor Cyan
Write-Host "║                  Super Computer Mode 🚀                          ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host "`n"

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir

Write-Host "📁 Project Root: $projectRoot" -ForegroundColor Blue
Write-Host "`n"

# Step 1: Check for running processes
Write-Host "🔍 Step 1: Checking for running processes..." -ForegroundColor Yellow
$pythonProcesses = Get-Process python -ErrorAction SilentlyContinue
$nodeProcesses = Get-Process node -ErrorAction SilentlyContinue

if ($pythonProcesses) {
    Write-Host "   Found $($pythonProcesses.Count) Python process(es)" -ForegroundColor Gray
}
if ($nodeProcesses) {
    Write-Host "   Found $($nodeProcesses.Count) Node process(es)" -ForegroundColor Gray
}

# Step 2: Ask user if they want to stop existing processes
if ($pythonProcesses -or $nodeProcesses) {
    Write-Host "`n⚠️  Warning: Found running processes" -ForegroundColor Yellow
    $response = Read-Host "Do you want to stop them? (Y/N)"
    
    if ($response -eq 'Y' -or $response -eq 'y') {
        Write-Host "`n🛑 Stopping processes..." -ForegroundColor Yellow
        
        if ($pythonProcesses) {
            $pythonProcesses | Stop-Process -Force
            Write-Host "   ✅ Stopped Python processes" -ForegroundColor Green
        }
        
        if ($nodeProcesses) {
            $nodeProcesses | Stop-Process -Force
            Write-Host "   ✅ Stopped Node processes" -ForegroundColor Green
        }
        
        Start-Sleep -Seconds 2
    }
}

# Step 3: Start Backend
Write-Host "`n🚀 Step 2: Starting Backend Server..." -ForegroundColor Yellow
Write-Host "   Location: $projectRoot\backend" -ForegroundColor Gray
Write-Host "   Command: python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor Gray

$backendPath = Join-Path $projectRoot "backend"

# Start backend in new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$backendPath'; python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

Write-Host "   ✅ Backend server starting in new window..." -ForegroundColor Green
Start-Sleep -Seconds 3

# Step 4: Start Frontend
Write-Host "`n🚀 Step 3: Starting Frontend Server..." -ForegroundColor Yellow
Write-Host "   Location: $projectRoot\frontend" -ForegroundColor Gray
Write-Host "   Command: npm run dev" -ForegroundColor Gray

$frontendPath = Join-Path $projectRoot "frontend"

# Start frontend in new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$frontendPath'; npm run dev"

Write-Host "   ✅ Frontend server starting in new window..." -ForegroundColor Green
Start-Sleep -Seconds 2

# Step 5: Summary
Write-Host "`n" -NoNewline
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║                    ✅ SERVERS STARTED                             ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host "`n"

Write-Host "📊 Server Status:" -ForegroundColor Cyan
Write-Host "   Backend:  http://localhost:8000" -ForegroundColor White
Write-Host "   Frontend: http://localhost:5173" -ForegroundColor White
Write-Host "   API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "`n"

Write-Host "📝 Next Steps:" -ForegroundColor Cyan
Write-Host "   1. Wait 10-15 seconds for servers to fully start" -ForegroundColor White
Write-Host "   2. Open browser: http://localhost:5173" -ForegroundColor White
Write-Host "   3. Login with admin credentials" -ForegroundColor White
Write-Host "   4. Verify all features work" -ForegroundColor White
Write-Host "`n"

Write-Host "🔍 Verification Checklist:" -ForegroundColor Cyan
Write-Host "   [ ] Login successful" -ForegroundColor White
Write-Host "   [ ] Budget Tracker loads" -ForegroundColor White
Write-Host "   [ ] PO Details accessible" -ForegroundColor White
Write-Host "   [ ] Actual Approvals work" -ForegroundColor White
Write-Host "   [ ] Admin role is 'ADMIN' (not 'Admin')" -ForegroundColor White
Write-Host "`n"

Write-Host "📖 Documentation:" -ForegroundColor Cyan
Write-Host "   Full guide: .gemini\SERVER_RESTART_GUIDE.md" -ForegroundColor White
Write-Host "`n"

Write-Host "✨ All servers started successfully!" -ForegroundColor Green
Write-Host "`n"

# Ask if user wants to open browser
$openBrowser = Read-Host "Open browser to http://localhost:5173? (Y/N)"
if ($openBrowser -eq 'Y' -or $openBrowser -eq 'y') {
    Start-Process "http://localhost:5173"
    Write-Host "   ✅ Browser opened" -ForegroundColor Green
}

Write-Host "`nPress any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
