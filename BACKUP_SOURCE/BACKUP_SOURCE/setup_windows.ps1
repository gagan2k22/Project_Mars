# setup_windows.ps1
# OPEX Manager - Windows Installation Script
# Architect: Gagan Sharma

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   OPEX Manager - Windows Setup Script   " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Check Prerequisites
Write-Host "`n[1/5] Checking Prerequisites..." -ForegroundColor Yellow

# Check Node.js
try {
    $nodeVersion = node -v
    Write-Host "✓ Node.js found ($nodeVersion)" -ForegroundColor Green
}
catch {
    Write-Error "Node.js not found. Please install Node.js from https://nodejs.org/"
    exit 1
}

# Check Python
try {
    $pythonVersion = python --version
    Write-Host "✓ Python found ($pythonVersion)" -ForegroundColor Green
}
catch {
    Write-Error "Python not found. Please install Python 3.10+ from https://python.org/"
    exit 1
}

# 2. Backend Setup
Write-Host "`n[2/5] Setting up Backend..." -ForegroundColor Yellow
if (!(Test-Path "backend")) {
    Write-Error "Backend directory not found!"
    exit 1
}

cd backend
# Create Virtual Environment
if (!(Test-Path ".venv")) {
    Write-Host "Creating Virtual Environment..."
    python -m venv .venv
}

# Install Dependencies
Write-Host "Installing Backend Dependencies..."
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt

# Initial Seed
Write-Host "Initializing Database..."
& ".\.venv\Scripts\python.exe" seed.py
cd ..

# 3. Frontend Setup
Write-Host "`n[3/5] Setting up Frontend..." -ForegroundColor Yellow
if (!(Test-Path "frontend")) {
    Write-Error "Frontend directory not found!"
    exit 1
}

cd frontend
Write-Host "Installing Frontend Dependencies..."
npm install --legacy-peer-deps
cd ..

# 4. Environment Configuration
Write-Host "`n[4/5] Configuring Environment..." -ForegroundColor Yellow
if (!(Test-Path ".env")) {
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "✓ Created .env from .env.example" -ForegroundColor Green
    }
    else {
        Write-Host "! .env.example not found. Manual configuration required." -ForegroundColor Red
    }
}
else {
    Write-Host "✓ .env already exists" -ForegroundColor Green
}

# 5. Final Steps
Write-Host "`n[5/5] Installation Complete!" -ForegroundColor Cyan
Write-Host "`nTo start the application:" -ForegroundColor White
Write-Host "1. Open a terminal and run: npm run dev" -ForegroundColor White
Write-Host "`nThe application will be available at:" -ForegroundColor White
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Green
Write-Host "Backend:  http://localhost:8000" -ForegroundColor Green
Write-Host "`n==========================================" -ForegroundColor Cyan
