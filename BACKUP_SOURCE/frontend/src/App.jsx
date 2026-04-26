/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                            OPEX MANAGER v3.0.0                                ║
 * ║                                                                                ║
 * ║  Project Architect & Lead Developer: Gagan Sharma                            ║
 * ║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
 * ║                                                                                ║
 * ║  This codebase was designed, architected, and implemented under the           ║
 * ║  direction and authorship of Gagan Sharma. The system architecture,          ║
 * ║  database design, API structure, and business logic are original works.      ║
 * ║                                                                                ║
 * ║  Unauthorized use, reproduction, modification, or redistribution of this      ║
 * ║  software or any portion thereof without explicit written permission from     ║
 * ║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
 * ║  infringement.                                                                ║
 * ║                                                                                ║
 * ║  For licensing inquiries: Contact Gagan Sharma                                ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 * 
 * SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
 */

import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider, CssBaseline } from '@mui/material';
import { AuthProvider, useAuth } from './context/AuthContext';
import AppErrorBoundary from './components/common/ErrorBoundary';
import Layout from './components/Layout';
import jubilantTheme from './theme/jubilantTheme';
import Loading from './components/common/Loading';

// Pages
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import OpexTracker from './pages/BudgetList'; // Re-using BudgetList as the main Tracker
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

const ProtectedRoute = ({ children }) => {
    const { token, isLoading } = useAuth();
    if (isLoading) return <Loading fullScreen />;
    return token ? children : <Navigate to="/login" />;
};

const AdminRoute = ({ children }) => {
    const { token, user, isLoading } = useAuth();
    if (isLoading) return <Loading fullScreen />;

    const isAdmin = user?.roles?.some(role => {
        const roleName = typeof role === 'string' ? role : role.name;
        return roleName.toUpperCase() === 'ADMIN';
    });

    if (!token) return <Navigate to="/login" />;
    if (!isAdmin) return <Navigate to="/" />; // Redirect non-admins to dashboard

    return children;
};

import { ThemeProvider as AppThemeProvider } from './context/ThemeContext';

function App() {
    return (
        <AppErrorBoundary>
            <AuthProvider>
                <AppThemeProvider>
                    <ThemeProvider theme={jubilantTheme}>
                        <CssBaseline />
                        <Router>
                            <Routes>
                                <Route path="/login" element={<Login />} />
                                <Route path="/" element={
                                    <ProtectedRoute>
                                        <Layout />
                                    </ProtectedRoute>
                                }>
                                    <Route index element={<Dashboard />} />
                                    <Route path="tracker" element={<OpexTracker />} />
                                    <Route path="actual-approvals" element={
                                        <AdminRoute>
                                            <ActualApprovals />
                                        </AdminRoute>
                                    } />
                                    <Route path="master-data" element={
                                        <AdminRoute>
                                            <MasterData />
                                        </AdminRoute>
                                    } />
                                    <Route path="users" element={
                                        <AdminRoute>
                                            <UserManagement />
                                        </AdminRoute>
                                    } />
                                    <Route path="fy-archives" element={
                                        <AdminRoute>
                                            <FYArchiveManagement />
                                        </AdminRoute>
                                    } />
                                    <Route path="imports" element={<ImportHistory />} />
                                    <Route path="logs" element={<Logs />} />
                                    <Route path="net-budget" element={<NetBudget />} />
                                    <Route path="allocation-base" element={<AllocationBase />} />
                                    <Route path="actuals" element={<ActualsList />} />
                                    <Route path="net-actual" element={<NetActual />} />
                                    <Route path="variance" element={<Variance />} />
                                    <Route path="pos" element={<POList />} />
                                    <Route path="po-details" element={<PODetails />} />
                                    <Route path="import-history" element={<Navigate to="/imports" replace />} />
                                    {/* Redirect legacy paths to new unified tracker / tracker components */}
                                    <Route path="budgets" element={<Navigate to="/tracker" replace />} />
                                </Route>
                            </Routes>
                        </Router>
                    </ThemeProvider>
                </AppThemeProvider>
            </AuthProvider>
        </AppErrorBoundary>
    );
}

export default App;
