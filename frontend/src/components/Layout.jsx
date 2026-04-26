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

import React, { useState } from 'react';
import {
    Box,
    AppBar,
    Toolbar,
    Typography,
    Button,
    IconButton,
    Avatar,
    Menu,
    MenuItem,
    Divider,
    useTheme,
    useMediaQuery,
    TextField,
    InputAdornment,
    Chip,
    Tooltip
} from '@mui/material';
import {
    Logout,
    Person,
    NotificationsNone,
    Search,
    TravelExplore as GlobalIcon,
    FilterAlt as ScopedIcon
} from '@mui/icons-material';
import { useNavigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import Sidebar from './Sidebar';
import NenoHelper from './NenoHelper';
import NotificationBell from './NotificationBell';

const Layout = () => {
    const navigate = useNavigate();
    const location = useLocation();
    const theme = useTheme();
    const isMobile = useMediaQuery(theme.breakpoints.down('md'));
    const { logout, user } = useAuth();
    const [collapsed, setCollapsed] = useState(false);
    const [searchQuery, setSearchQuery] = useState('');
    const [triggerAddEntry, setTriggerAddEntry] = useState(false);

    const renderScope = () => {
        if (!user) return null;
        const entities = user.po_entities || [];
        const isAdmin = user.roles?.some(r => (typeof r === 'string' ? r : r.name).toUpperCase() === 'ADMIN');

        if (isAdmin || entities.includes('*') || entities.length === 0) {
            return (
                <Tooltip title="You have full administrative visibility across all PO entities.">
                    <Chip
                        icon={<GlobalIcon style={{ fontSize: 16 }} />}
                        label="Global Scope"
                        size="small"
                        color="primary"
                        variant="soft"
                        sx={{ ml: 2, height: 24, fontSize: '11px', fontWeight: 600, bgcolor: 'var(--color-blue-50)', color: 'var(--color-blue-700)', border: '1px solid var(--color-blue-200)' }}
                    />
                </Tooltip>
            );
        }

        return (
            <Tooltip title={`Restricted View: Can only see data for ${entities.join(', ')}`}>
                <Chip
                    icon={<ScopedIcon style={{ fontSize: 16 }} />}
                    label={`Scope: ${entities.length} Entit${entities.length > 1 ? 'ies' : 'y'}`}
                    size="small"
                    variant="outlined"
                    sx={{ ml: 2, height: 24, fontSize: '11px', fontWeight: 600, color: 'var(--color-slate-600)', border: '1px solid var(--color-slate-300)' }}
                />
            </Tooltip>
        );
    };

    const getPageTitle = () => {
        const path = location.pathname;
        if (path === '/') return 'Operational Overview';
        if (path === '/tracker') return 'Budget Tracker';
        if (path === '/net-budget') return 'Annual Summary';
        if (path === '/variance') return 'Purchase Order Tracker';
        if (path === '/actuals') return 'Actuals Management';
        if (path === '/allocation-base') return 'Allocation Base';
        if (path === '/imports') return 'Import History';
        if (path.startsWith('/reports')) return 'Financial Reports';
        if (path === '/users') return 'User Management';
        if (path === '/master-data') return 'Master Data';
        return 'OPEX Manager';
    };

    const handleNewEntry = () => {
        if (location.pathname === '/tracker') {
            setTriggerAddEntry(true);
        } else {
            navigate('/tracker');
        }
    };

    return (
        <Box sx={{ display: 'flex', height: '100vh', overflow: 'hidden', bgcolor: 'var(--color-slate-50)' }}>
            <Sidebar collapsed={collapsed} setCollapsed={setCollapsed} />

            <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                {/* Header */}
                <Box
                    component="header"
                    sx={{
                        height: '64px',
                        bgcolor: 'white',
                        borderBottom: '1px solid var(--color-slate-200)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        px: 4,
                        zIndex: 1100
                    }}
                >
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                        <Typography variant="h1" sx={{ fontSize: '20px', color: 'var(--color-slate-800)', fontWeight: 600 }}>
                            {getPageTitle()}
                        </Typography>
                        {renderScope()}
                    </Box>

                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        <TextField
                            size="small"
                            placeholder="Search current page..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            sx={{
                                width: '300px',
                                '& .MuiOutlinedInput-root': {
                                    height: '40px',
                                    bgcolor: 'var(--color-slate-50)',
                                    '& fieldset': { border: 'none' },
                                    '&:hover fieldset': { border: 'none' },
                                    '&.Mui-focused fieldset': { border: 'none' },
                                }
                            }}
                            InputProps={{
                                startAdornment: (
                                    <InputAdornment position="start">
                                        <Search sx={{ color: 'var(--color-slate-400)', fontSize: '20px' }} />
                                    </InputAdornment>
                                ),
                            }}
                        />
                        <NotificationBell />
                        {location.pathname !== '/po-details' && (
                            <Button
                                variant="contained"
                                size="small"
                                sx={{
                                    bgcolor: 'var(--color-blue-600)',
                                    color: 'white',
                                    textTransform: 'none',
                                    fontWeight: 500,
                                    px: 2,
                                    boxShadow: 'none',
                                    '&:hover': { bgcolor: 'var(--color-blue-700)', boxShadow: 'none' }
                                }}
                                onClick={handleNewEntry}
                            >
                                + New Entry
                            </Button>
                        )}
                    </Box>
                </Box>

                {/* Main Content Area */}
                <Box
                    component="main"
                    sx={{
                        flex: 1,
                        overflow: 'hidden', // Zero-scroll at layout level
                        p: 1, // Reduced padding for tighter fit
                        bgcolor: 'var(--color-slate-50)'
                    }}
                >
                    <Outlet context={{ searchQuery, triggerAddEntry, setTriggerAddEntry }} />
                </Box>
            </Box>
            <NenoHelper />
        </Box>
    );
};

export default Layout;

