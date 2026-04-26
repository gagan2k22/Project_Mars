#!/bin/bash
# setup_linux.sh
# OPEX Manager - Linux Installation Script
# Architect: Gagan Sharma

set -e

echo "=========================================="
echo "    OPEX Manager - Linux Setup Script    "
echo "=========================================="

# 1. Check Prerequisites
echo -e "\n[1/5] Checking Prerequisites..."

# Check Node.js
if command -v node >/dev/null 2>&1; then
    echo "✓ Node.js found ($(node -v))"
else
    echo "✗ Node.js not found. Installing..."
    curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
    sudo apt-get install -y nodejs
fi

# Check Python
if command -v python3 >/dev/null 2>&1; then
    echo "✓ Python found ($(python3 --version))"
else
    echo "✗ Python3 not found. Installing..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-pip python3-venv
fi

# 2. Backend Setup
echo -e "\n[2/5] Setting up Backend..."
if [ ! -d "backend" ]; then
    echo "Error: Backend directory not found!"
    exit 1
fi

cd backend
# Create Virtual Environment
if [ ! -d ".venv" ]; then
    echo "Creating Virtual Environment..."
    python3 -m venv .venv
fi

# Install Dependencies
echo "Installing Backend Dependencies..."
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Initial Seed
echo "Initializing Database..."
python seed.py
cd ..

# 3. Frontend Setup
echo -e "\n[3/5] Setting up Frontend..."
if [ ! -d "frontend" ]; then
    echo "Error: Frontend directory not found!"
    exit 1
fi

cd frontend
echo "Installing Frontend Dependencies..."
npm install --legacy-peer-deps
cd ..

# 4. Environment Configuration
echo -e "\n[4/5] Configuring Environment..."
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✓ Created .env from .env.example"
    else
        echo "! .env.example not found. Manual configuration required."
    fi
else
    echo "✓ .env already exists"
fi

# 5. Final Steps
echo -e "\n[5/5] Installation Complete!"
echo -e "\nTo start the application:"
echo "1. Run: npm run dev"
echo -e "\nThe application will be available at:"
echo "Frontend: http://localhost:5173"
echo "Backend:  http://localhost:8000"
echo "=========================================="
