/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                            OPEX MANAGER v3.0.0                                ║
 * ║                                                                                ║
 * ║  Project Architect & Lead Developer: Gagan Sharma                            ║
 * ║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider, CssBaseline, Snackbar, Alert } from '@mui/material';

import { AuthProvider, useAuth } from './context/AuthContext';
import AppErrorBoundary from './components/common/ErrorBoundary';
import Layout from './components/Layout';
import jubilantTheme from './theme/jubilantTheme';
import Loading from './components/common/Loading';

// Pages
import Login from './pages/Login';
import ResetPassword from './pages/ResetPassword';
import Dashboard from './pages/Dashboard';
import OpexTracker from './pages/BudgetList';
import MasterData from './pages/MasterData';
import UserManagement from './pages/UserManagement';
import ImportHistory from './pages/ImportHistory';
import Logs from './pages/Logs';
import NetBudget from './pages/NetBudget';
import AllocationBase from './pages/AllocationBase';
import NetActual from './pages/NetActual';
import ActualsList from './pages/ActualsList';
import POList from './pages/POList';
import PODetails from './pages/PODetails';
import Variance from './pages/Variance';
import ActualApprovals from './pages/ActualApprovals';
import FYArchiveManagement from './pages/FYArchiveManagement';
import HRPayroll from './pages/erp/HRPayroll';
import Inventory from './pages/erp/Inventory';
import Sales from './pages/erp/Sales';

import { ThemeProvider as AppThemeProvider } from './context/ThemeContext';

// ── Route guards ──────────────────────────────────────────────────────────────

const ProtectedRoute = ({ children }) => {
    const { isAuthenticated, isLoading } = useAuth();
    if (isLoading) return <Loading fullScreen />;
    return isAuthenticated ? children : <Navigate to="/login" replace />;
};

const AdminRoute = ({ children }) => {
    const { token, user, isLoading, isAuthenticated } = useAuth();
    if (isLoading) return <Loading fullScreen />;
    if (!isAuthenticated) return <Navigate to="/login" replace />;

    const isAdmin = user?.roles?.some((role) => {
        const name = typeof role === 'string' ? role : role.name;
        return name.toUpperCase() === 'ADMIN';
    });

    return isAdmin ? children : <Navigate to="/" replace />;
};

// ── Session-expiry banner ─────────────────────────────────────────────────────

function SessionExpiryBanner() {
    const [open, setOpen] = useState(false);
    const { logout } = useAuth();

    useEffect(() => {
        const handler = () => {
            setOpen(true);
            logout();
        };
        window.addEventListener('auth:session_expired', handler);
        return () => window.removeEventListener('auth:session_expired', handler);
    }, [logout]);

    return (
        <Snackbar
            open={open}
            anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
            onClose={() => setOpen(false)}
        >
            <Alert severity="warning" onClose={() => setOpen(false)} sx={{ width: '100%' }}>
                Your session has expired. Please log in again.
            </Alert>
        </Snackbar>
    );
}

// ── App ───────────────────────────────────────────────────────────────────────

function App() {
    return (
        <AppErrorBoundary>
            <AuthProvider>
                <AppThemeProvider>
                    <ThemeProvider theme={jubilantTheme}>
                        <CssBaseline />
                        <SessionExpiryBanner />
                        <Router>
                            <Routes>
                                {/* Public routes */}
                                <Route path="/login" element={<Login />} />
                                <Route path="/reset-password" element={<ResetPassword />} />

                                {/* Protected layout */}
                                <Route
                                    path="/"
                                    element={
                                        <ProtectedRoute>
                                            {/* ErrorBoundary wraps the Layout+Outlet so a page
                                                crash doesn't take down the whole app */}
                                            <AppErrorBoundary>
                                                <Layout />
                                            </AppErrorBoundary>
                                        </ProtectedRoute>
                                    }
                                >
                                    <Route index element={<Dashboard />} />
                                    <Route path="tracker" element={<OpexTracker />} />
                                    <Route
                                        path="actual-approvals"
                                        element={<AdminRoute><ActualApprovals /></AdminRoute>}
                                    />
                                    <Route
                                        path="master-data"
                                        element={<AdminRoute><MasterData /></AdminRoute>}
                                    />
                                    <Route
                                        path="users"
                                        element={<AdminRoute><UserManagement /></AdminRoute>}
                                    />
                                    <Route
                                        path="fy-archives"
                                        element={<AdminRoute><FYArchiveManagement /></AdminRoute>}
                                    />
                                    <Route path="imports"         element={<ImportHistory />} />
                                    <Route path="logs"            element={<Logs />} />
                                    <Route path="net-budget"      element={<NetBudget />} />
                                    <Route path="allocation-base" element={<AllocationBase />} />
                                    <Route path="actuals"         element={<ActualsList />} />
                                    <Route path="net-actual"      element={<NetActual />} />
                                    <Route path="variance"        element={<Variance />} />
                                    <Route path="pos"             element={<POList />} />
                                    <Route path="po-details"      element={<PODetails />} />
                                    <Route path="erp/hr"          element={<HRPayroll />} />
                                    <Route path="erp/inventory"   element={<Inventory />} />
                                    <Route path="erp/sales"       element={<Sales />} />

                                    {/* Redirects for renamed / legacy paths */}
                                    <Route path="import-history"  element={<Navigate to="/imports" replace />} />
                                    <Route path="budgets"         element={<Navigate to="/tracker" replace />} />
                                </Route>

                                {/* Catch-all */}
                                <Route path="*" element={<Navigate to="/" replace />} />
                            </Routes>
                        </Router>
                    </ThemeProvider>
                </AppThemeProvider>
            </AuthProvider>
        </AppErrorBoundary>
    );
}

export default App;
