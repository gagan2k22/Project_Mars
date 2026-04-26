what # 🚀 Getting Started with OPEX Manager

**Version**: 3.0.0  
**Author**: Gagan Sharma  
**Last Updated**: 2026-01-03

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [First-Time Setup](#first-time-setup)
4. [Running the Application](#running-the-application)
5. [Default Credentials](#default-credentials)
6. [Basic Usage](#basic-usage)
7. [Troubleshooting](#troubleshooting)

---

## 🔧 Prerequisites

### Required Software
- **Python 3.9+** - Backend runtime
- **Node.js 16+** - Frontend runtime
- **npm or yarn** - Package manager
- **Git** (optional) - Version control

### System Requirements
- **OS**: Windows 10/11, Linux, macOS
- **RAM**: 4GB minimum, 8GB recommended
- **Disk Space**: 500MB minimum
- **Browser**: Chrome, Firefox, Edge (latest versions)

---

## 📦 Installation

### Step 1: Backend Setup

```powershell
# Navigate to project root
cd "e:\Gagan Sharma\opex-2\OPEX-Manager\gpt-main\gpt-main"

# Install Python dependencies
cd backend
pip install -r requirements.txt

# Verify installation
python --version
pip list
```

### Step 2: Frontend Setup

```powershell
# Navigate to frontend directory
cd ../frontend

# Install Node dependencies
npm install

# Verify installation
node --version
npm --version
```

---

## 🎯 First-Time Setup

### 1. Database Initialization

```powershell
cd backend

# Create database tables
python create_tables.py

# Run migrations
python migrate.py

# Seed initial data (master data + default users)
python seed.py
```

**Expected Output**:
```
✓ Tables created successfully
✓ Migrations applied
✓ Default users created
✓ Master data seeded
```

### 2. Environment Configuration

**Backend** (`backend/.env`):
```env
DATABASE_URL=sqlite:///./opex.db
JWT_SECRET=your-secret-key-change-in-production
DEFAULT_FY=FY2025
LOG_LEVEL=INFO
```

**Frontend** (`frontend/.env`):
```env
VITE_API_URL=http://localhost:8000
```

---

## 🚀 Running the Application

### Quick Start (Recommended)

```powershell
# From project root
start.bat
```

This will:
1. Run migrations automatically
2. Start backend on `http://localhost:8000`
3. Start frontend on `http://localhost:5173`

### Manual Start

**Backend** (Terminal 1):
```powershell
cd backend
uvicorn app.main:app --reload --port 8000
```

**Frontend** (Terminal 2):
```powershell
cd frontend
npm run dev
```

---

## 🔐 Default Credentials

### Super Admin
```
Email: admin@example.com
Password: admin123
Role: SUPER_ADMIN
```

### Admin User
```
Email: manager@example.com
Password: manager123
Role: ADMIN
```

### Regular User
```
Email: user@example.com
Password: user123
Role: USER
```

**⚠️ IMPORTANT**: Change these passwords immediately in production!

---

## 📖 Basic Usage

### 1. Login

1. Navigate to `http://localhost:5173`
2. Enter credentials
3. Click "Login"
4. You'll be redirected to the Dashboard

### 2. Import Budget Data

1. Go to **Budget Tracker** page
2. Click **Import** button
3. Select Excel file (`.xlsx` format)
4. Choose Fiscal Year (e.g., FY2025)
5. Click **Upload**
6. Review preview
7. Click **Commit** to save

**Excel Format**:
- Required columns: UID, Vendor, Description, Budget, etc.
- See `docs/EXCEL_TEMPLATES.md` for detailed format

### 3. View Dashboard

1. Go to **Dashboard** page
2. View key metrics:
   - Total Budget
   - Total Actuals
   - Variance
   - Utilization %
3. Explore charts and graphs

### 4. Manage Purchase Orders

1. Go to **PO Details** page
2. Click **Add New PO**
3. Fill in details:
   - UID
   - PO Number
   - PR Number
   - Amount
   - Dates
4. Click **Save**

---

## 🔍 Troubleshooting

### Issue: Backend won't start

**Error**: `Port 8000 already in use`

**Solution**:
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F

# Or change port in start.bat
```

### Issue: Frontend won't start

**Error**: `EADDRINUSE: address already in use :::5173`

**Solution**:
```powershell
# Kill process on port 5173
netstat -ano | findstr :5173
taskkill /PID <PID> /F
```

### Issue: Database errors

**Error**: `Table already exists`

**Solution**:
```powershell
cd backend

# Reset database (⚠️ WARNING: Deletes all data!)
del opex.db
python create_tables.py
python migrate.py
python seed.py
```

### Issue: Import fails

**Error**: `Invalid file format`

**Solution**:
- Ensure file is `.xlsx` format
- Check column headers match template
- Verify no empty required fields
- Check file size < 10MB

### Issue: Login fails

**Error**: `Invalid credentials`

**Solution**:
- Verify credentials are correct
- Check if user exists in database
- Try resetting password
- Check backend logs for errors

---

## 📊 Verification Checklist

After setup, verify everything works:

- [ ] Backend starts without errors
- [ ] Frontend starts without errors
- [ ] Can login with default credentials
- [ ] Dashboard loads and shows data
- [ ] Can navigate to all pages
- [ ] Can import Excel file
- [ ] Can view Budget Tracker
- [ ] Can create/edit PO
- [ ] Can export data

---

## 🎓 Next Steps

Once you're up and running:

1. **Read Documentation**:
   - `docs/ARCHITECTURE.md` - System architecture
   - `docs/API_REFERENCE.md` - API documentation
   - `docs/SECURITY.md` - Security best practices

2. **Customize**:
   - Change default passwords
   - Configure fiscal year
   - Set up master data
   - Import your budget data

3. **Deploy**:
   - See `docs/PRODUCTION_GUIDE.md` for deployment instructions

---

## 📞 Support

For help:
1. Check `docs/TROUBLESHOOTING.md`
2. Review backend logs: `backend/logs/app.log`
3. Check browser console for frontend errors
4. Contact: Gagan Sharma

---

## 🔗 Quick Links

- [Architecture Documentation](./ARCHITECTURE.md)
- [Security Guide](./SECURITY.md)
- [Production Deployment](./PRODUCTION_GUIDE.md)
- [API Reference](./API_REFERENCE.md)
- [Troubleshooting](./TROUBLESHOOTING.md)

---

**System Signature**: `OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026`
