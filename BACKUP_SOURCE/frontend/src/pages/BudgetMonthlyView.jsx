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

import React, { useState, useEffect } from 'react';
import {
    Box,
    Typography,
    Button,
    Alert,
    CircularProgress,
    FormControl,
    InputLabel,
    Select,
    MenuItem,
    Chip
} from '@mui/material';
import {
    Refresh as RefreshIcon,
    Download as DownloadIcon
} from '@mui/icons-material';
import api from '../utils/api';
import EditableGrid from '../components/EditableGrid';
import {
    pageContainerStyles,
    pageHeaderStyles,
    pageTitleStyles,
    pageTransitionStyles
} from '../styles/commonStyles';



const BudgetMonthlyView = () => {
    const [lineItems, setLineItems] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [filters, setFilters] = useState({
        tower: '',
        budgetHead: '',
        fiscalYear: ''
    });
    const [towers, setTowers] = useState([]);
    const [budgetHeads, setBudgetHeads] = useState([]);

    useEffect(() => {
        fetchMasterData();
        fetchLineItems();
    }, []);

    const fetchMasterData = async () => {
        try {
            const [towers, budgetHeads] = await Promise.all([
                api.get('/master/towers'),
                api.get('/master/budget-heads')
            ]);
            setTowers(towers);
            setBudgetHeads(budgetHeads);
        } catch (err) {
            console.error('Error fetching master data:', err);
        }
    };

    const fetchLineItems = async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await api.get('/budgets/line-items', {
                params: {
                    include_months: true,
                    ...filters
                }
            });
            setLineItems(data);
        } catch (err) {
            console.error('Error fetching line items:', err);
            setError('Failed to load budget data');
        } finally {
            setLoading(false);
        }
    };

    const handleExport = async () => {
        try {
            const response = await api.get('/budgets/export?template=upload', {
                responseType: 'blob'
            });

            const url = window.URL.createObjectURL(new Blob([response]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `budget_monthly_${new Date().toISOString().split('T')[0]}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (err) {
            console.error('Error exporting:', err);
            alert('Failed to export data');
        }
    };

    if (loading) {
        return (
            <Box sx={{ ...pageContainerStyles, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
                <CircularProgress />
            </Box>
        );
    }

    return (
        <Box sx={{ ...pageContainerStyles, ...pageTransitionStyles }}>
            <Box sx={pageHeaderStyles}>
                <Box>
                    <Typography sx={pageTitleStyles}>
                        Monthly Budget Editor
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                        Edit monthly budget allocations with Excel-like interface
                    </Typography>
                </Box>
                <Box sx={{ display: 'flex', gap: 1 }}>
                    <Button
                        variant="outlined"
                        startIcon={<RefreshIcon />}
                        onClick={fetchLineItems}
                    >
                        Refresh
                    </Button>
                    <Button
                        variant="outlined"
                        startIcon={<DownloadIcon />}
                        onClick={handleExport}
                        color="success"
                    >
                        Export
                    </Button>
                </Box>
            </Box>

            {/* Filters */}
            <Box sx={{ mb: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
                <FormControl size="small" sx={{ minWidth: 200 }}>
                    <InputLabel>Tower</InputLabel>
                    <Select
                        value={filters.tower}
                        onChange={(e) => setFilters({ ...filters, tower: e.target.value })}
                        label="Tower"
                    >
                        <MenuItem value="">All</MenuItem>
                        {towers.map(t => (
                            <MenuItem key={t.id} value={t.id}>{t.name}</MenuItem>
                        ))}
                    </Select>
                </FormControl>

                <FormControl size="small" sx={{ minWidth: 200 }}>
                    <InputLabel>Budget Head</InputLabel>
                    <Select
                        value={filters.budgetHead}
                        onChange={(e) => setFilters({ ...filters, budgetHead: e.target.value })}
                        label="Budget Head"
                    >
                        <MenuItem value="">All</MenuItem>
                        {budgetHeads.map(bh => (
                            <MenuItem key={bh.id} value={bh.id}>{bh.name}</MenuItem>
                        ))}
                    </Select>
                </FormControl>

                <Button
                    variant="contained"
                    onClick={fetchLineItems}
                    size="small"
                >
                    Apply Filters
                </Button>
            </Box>

            {error && (
                <Alert severity="error" sx={{ mb: 2 }}>
                    {error}
                </Alert>
            )}

            {/* Summary */}
            <Box sx={{ mb: 2, display: 'flex', gap: 2 }}>
                <Chip
                    label={`Total Line Items: ${lineItems.length}`}
                    color="primary"
                    variant="outlined"
                />
                <Chip
                    label={`Total Budget: ₹${lineItems.reduce((sum, item) => sum + parseFloat(item.totalBudget || 0), 0).toLocaleString('en-IN')}`}
                    color="success"
                    variant="outlined"
                />
            </Box>

            {/* Editable Grid */}
            {lineItems.length > 0 ? (
                <EditableGrid
                    lineItems={lineItems}
                    onUpdate={fetchLineItems}
                />
            ) : (
                <Alert severity="info">
                    No line items found. Try adjusting your filters or import budget data.
                </Alert>
            )}
        </Box>
    );
};

export default BudgetMonthlyView;
