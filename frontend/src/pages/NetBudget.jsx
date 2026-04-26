import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Button, CircularProgress,
    FormControl, InputLabel, Select, MenuItem, Tooltip, Snackbar, Alert, Stack
} from '@mui/material';
import { DataGrid, GridToolbar } from '@mui/x-data-grid';
import { Download, AccountBalance, InfoOutlined, Refresh, RocketLaunch, FactCheck } from '@mui/icons-material';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';
import ReconciliationDialog from '../components/ReconciliationDialog';
import { CustomNoRowsOverlay, CustomLoadingOverlay } from '../components/CustomDataGridOverlays';
import { GridToolbarContainer, GridToolbarQuickFilter, GridToolbarColumnsButton, GridToolbarFilterButton, GridToolbarDensitySelector } from '@mui/x-data-grid';
import { getCurrentFiscalYear, getAvailableFiscalYears } from '../utils/fiscalYearUtils';

/**
 * 🚀 NET BUDGET - REAL-TIME DERIVED VIEW
 * 
 * ✅ CRITICAL REQUIREMENTS:
 * 1. Data Source: BUDGET_TRACKER table (ServiceMaster + FYFinancials)
 * 2. Real-Time Sync: Any change in BUDGET_TRACKER reflects immediately
 * 3. UI/UX Standardization: Matches BudgetList.jsx exactly
 * 4. Performance: Super-fast live calculations
 * 5. Formatting: All financial figures are in Lacs (Bug 17)
 */

const formatLacs = (amount) => {
    if (amount === undefined || amount === null) return '-';
    return Number(amount).toLocaleString('en-IN', {
        maximumFractionDigits: 2,
        minimumFractionDigits: 2
    });
};

const NetBudget = () => {
    // Get global search from Layout via Outlet context
    const { searchQuery } = useOutletContext();
    const { user } = useAuth();

    const [rows, setRows] = useState([]);
    const [totalRows, setTotalRows] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });
    const [dynamicColumns, setDynamicColumns] = useState([]); // Store columns from API
    const [lastUpdated, setLastUpdated] = useState(null); // Bug 11
    const [reconDialogOpen, setReconDialogOpen] = useState(false);
    const [reconResult, setReconResult] = useState(null);

    // FY Management - Persist in localStorage for better UX (Bug 15)
    const [selectedFY, setSelectedFY] = useState(() => localStorage.getItem('netBudget_selectedFY') || getCurrentFiscalYear());
    const [fiscalYears, setFiscalYears] = useState(getAvailableFiscalYears().map(y => y.label));

    // Grid Filtering and Pagination - Server-side for performance
    const [filterModel, setFilterModel] = useState({ items: [] });
    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 25 });

    // Custom Toolbar to handle disabling search (Bug 8)
    const CustomToolbar = () => (
        <GridToolbarContainer sx={{ p: 1, display: 'flex', justifyContent: 'space-between' }}>
            <Box>
                <GridToolbarColumnsButton />
                <GridToolbarFilterButton />
                <GridToolbarDensitySelector />
            </Box>
            <GridToolbarQuickFilter
                placeholder="Search Net Budget..."
                variant="outlined"
                size="small"
                disabled={loading || (rows.length === 0 && !searchQuery)}
                sx={{
                    width: 300,
                    '& .MuiInputBase-root': {
                        fontSize: '0.75rem',
                        height: 32
                    }
                }}
            />
        </GridToolbarContainer>
    );

    // Fetch available FYs on mount
    useEffect(() => {
        const fetchFYs = async () => {
            try {
                const res = await api.get('/budgets/fys');
                const fys = res.data || res;
                if (Array.isArray(fys) && fys.length > 0) {
                    setFiscalYears(fys);
                    // Use dynamic current FY as default if available, else latest
                    const current = getCurrentFiscalYear();
                    if (fys.includes(current)) setSelectedFY(current);
                    else setSelectedFY(fys[fys.length - 1]);
                }
            } catch (err) {
                console.error('Failed to fetch FYs', err);
            }
        };
        fetchFYs();
    }, []);

    /**
     * 🔄 REAL-TIME DATA FETCH
     * Sources data directly from BUDGET_TRACKER via backend
     * No caching, no manual refresh needed
     */
    const fetchNetBudget = async () => {
        if (!selectedFY) return;

        setLoading(true);
        setError(null);
        try {
            const response = await api.get('/budgets/tracker/net', {
                params: {
                    fy: selectedFY,
                    search: searchQuery || '',
                    page: paginationModel.page,
                    pageSize: paginationModel.pageSize,
                    filters: JSON.stringify(filterModel)
                }
            });

            const data = response.data || response;

            // Bug 11: Dynamic Columns from API
            if (data.columns) {
                setDynamicColumns(data.columns);
            }

            // The backend now provides fully flattened rows (01-05 prefixes at root)
            // No manual distribution flattening required (Bug 13 Optimization)
            const mainRows = data.rows || [];

            // 🎯 Add Global Total Row (Phase 2 Verification Requirement)
            if (mainRows.length > 0 && data.columns) {
                const totalRow = {
                    id: 'GLOBAL_TOTAL_ROW_BUCKET',
                    uid: 'TOTALS',
                    vendor: '★ GRAND TOTAL (Current Page) ★',
                    service_description: 'Summary of all visible rows on this page',
                    budget_head: 'TOTAL',
                    tower: 'TOTAL',
                    allocation_basis: 'N/A',
                    isTotalRow: true,
                    budget: mainRows.reduce((sum, r) => sum + (r.budget || 0), 0)
                };

                // Sum all dynamic columns (except 01 series which are percentages)
                data.columns.forEach(col => {
                    if (col.startsWith('01_')) {
                        totalRow[col] = null; // Percentages don't sum across rows
                    } else if (col.endsWith('_TOTAL') || col.match(/^(02|03|04|05)_/)) {
                        totalRow[col] = mainRows.reduce((sum, r) => sum + (r[col] || 0), 0);
                    }
                });

                setRows([totalRow, ...mainRows]);
            } else {
                setRows(mainRows);
            }

            setTotalRows(data.totalRows || 0);
            setLastUpdated(new Date().toLocaleTimeString());
        } catch (err) {
            console.error('❌ Error fetching net budget:', err);
            // Bug 6 Fix: Better Error Messages
            const detail = err.response?.data?.detail || err.message || 'Unknown network error';
            setError(`Failed to load data: ${detail}`);
            setRows([]);
            setTotalRows(0);
        } finally {
            setLoading(false);
        }
    };

    /**
     * 🚀 RECALCULATE TRIGGER
     * Separate from fetch (Bug 9)
     */
    const handleRecalculate = async () => {
        if (!selectedFY) return;

        setLoading(true);
        setSnackbar({ open: true, message: `Starting recalculation for ${selectedFY}...`, severity: 'info' });

        try {
            await api.post(`/budgets/tracker/net/recalculate?fy=${selectedFY}`);
            setSnackbar({ open: true, message: `✅ Recalculation complete for ${selectedFY}`, severity: 'success' });
            // After successful recalculation, fetch the new data
            fetchNetBudget();
        } catch (err) {
            console.error('❌ Recalculation failed:', err);
            const detail = err.response?.data?.detail || err.message || 'Unknown error';
            setError(`Recalculation failed: ${detail}`);
            setSnackbar({ open: true, message: `❌ Recalculation failed: ${detail}`, severity: 'error' });
            setLoading(false);
        }
    };

    /**
     * 🚀 MARS: FAST RECALCULATE
     * Ported from Project Mars: Vectorized calculation
     */
    const handleFastRecalculate = async () => {
        if (!selectedFY) return;
        setLoading(true);
        setSnackbar({ open: true, message: `🚀 Mars: Running high-speed calculation for ${selectedFY}...`, severity: 'info' });
        try {
            const res = await api.post(`/mars/run-allocation?fy=${selectedFY}`);
            setSnackbar({ open: true, message: `✅ Mars: Fast Calculation Complete (${res.records_created || res.data?.records_created} records)`, severity: 'success' });
            fetchNetBudget();
        } catch (err) {
            console.error('❌ Mars Recalculation failed:', err);
            const detail = err.response?.data?.detail || err.message || 'Unknown error';
            setSnackbar({ open: true, message: `❌ Mars Error: ${detail}`, severity: 'error' });
            setLoading(false);
        }
    };

    /**
     * 📋 MARS: RECONCILIATION
     */
    const handleReconcile = async (file) => {
        if (!file || !selectedFY) return;
        
        setLoading(true);
        setSnackbar({ open: true, message: `📋 Mars: Comparing Excel with System data...`, severity: 'info' });
        
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const res = await api.post(`/mars/reconcile?fy=${selectedFY}`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            setReconResult(res.data || res);
            setReconDialogOpen(true);
            setSnackbar({ open: true, message: `📋 Reconciliation assessment complete`, severity: 'success' });
        } catch (err) {
            console.error('❌ Mars Reconciliation failed:', err);
            const detail = err.response?.data?.detail || err.message || 'Unknown error';
            setSnackbar({ open: true, message: `❌ Reconciliation Error: ${detail}`, severity: 'error' });
        } finally {
            setLoading(false);
        }
    };

    // Auto-refresh on FY, search, or filter change
    useEffect(() => {
        if (selectedFY) {
            // Bug 10/12: Clear state on FY change to avoid stale data
            setRows([]);
            setTotalRows(0);
            setError(null);
            localStorage.setItem('netBudget_selectedFY', selectedFY);
            fetchNetBudget();
        }
    }, [selectedFY, searchQuery, paginationModel.page, paginationModel.pageSize, filterModel]);

    const showSnackbar = (message, severity = 'success') => {
        setSnackbar({ open: true, message, severity });
    };

    const handleExport = async () => {
        try {
            showSnackbar('Preparing export...', 'info');

            const params = new URLSearchParams({
                fy: selectedFY,
                search: searchQuery || ''
            });

            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                params.append('filters', JSON.stringify(filterModel));
            }

            const response = await api.get(`/budgets/tracker/net/export?${params.toString()}`, {
                responseType: 'blob'
            });

            // Create download link
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `net_budget_${selectedFY}_${new Date().toISOString().slice(0, 10)}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);

            showSnackbar('Export completed successfully', 'success');
        } catch (error) {
            console.error('Export failed:', error);
            showSnackbar('Export failed: ' + (error.response?.data?.detail || error.message), 'error');
        }
    };

    /**
     * 📊 COLUMN DEFINITIONS
     * Matches BudgetList.jsx styling exactly
     */
    const columns = useMemo(() => {
        // 1. Fixed Base Columns (sourced from BUDGET_TRACKER)
        const baseCols = [
            {
                field: 'uid',
                headerName: 'UID',
                width: 100,
                pinned: 'left',
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'vendor',
                headerName: 'Vendor',
                width: 130,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'service_description',
                headerName: 'Service Description',
                flex: 1,
                minWidth: 180,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'renewal_date', // Backend sends this
                headerName: 'Renewal Date',
                width: 90,
                align: 'center',
                headerAlign: 'center',
                valueFormatter: (value) => {
                    if (!value) return '-';
                    try {
                        return new Date(value).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' });
                    } catch (e) { return value; }
                }
            },
            {
                field: 'budget_head',
                headerName: 'Budget Head',
                width: 120,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'tower',
                headerName: 'Tower',
                width: 90,
                align: 'center',
                headerAlign: 'center'
            },
            {
                field: 'po_entity',
                headerName: 'PO Entity',
                width: 120,
                align: 'center',
                headerAlign: 'center',
                // Bug 3: Explicitly handle zero or blank PO entity
                valueFormatter: (value) => {
                    if (value === 0 || value === '0') return '0';
                    return value || '-';
                }
            },
            {
                field: 'allocation_basis',
                headerName: 'Allocation Basis',
                width: 130,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'initiative_type',
                headerName: 'Initiative Type',
                width: 100,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'service_type',
                headerName: 'Service Type',
                width: 110,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'budget',
                headerName: 'Budget (Lacs)',
                width: 110,
                type: 'number',
                align: 'right',
                headerAlign: 'right',
                valueGetter: (value, row) => (row?.budget || 0) / 100000,
                valueFormatter: (value) => formatLacs(value),
                cellClassName: 'gross-budget-cell'
            },
        ];

        // 2. Dynamic Entity Columns from API (01, 02, 03, 04, 05)
        const seriesPrefixes = ["01", "02", "03", "04", "05"];
        const dynamicCols = [];

        seriesPrefixes.forEach(prefix => {
            // Get columns for this prefix from API (preserves backend order: entities then TOTAL)
            const colsForPrefix = dynamicColumns.filter(col => col.startsWith(`${prefix}_`));

            colsForPrefix.forEach(colField => {
                const isTotal = colField.endsWith('_TOTAL');
                const isPercentage = prefix === "01";

                // Human friendly header: "02 - Biosys Noida" or "02 - Total"
                const entityName = colField.replace(`${prefix}_`, '').replace(/_/g, ' ').toLowerCase()
                    .split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');

                const colHeader = `${prefix} - ${entityName}`;

                dynamicCols.push({
                    field: colField,
                    headerName: colHeader,
                    width: isTotal ? 110 : 100,
                    type: 'number',
                    align: 'right',
                    headerAlign: 'center',
                    pinned: isTotal && (prefix === "01" || prefix === "02") ? 'left' : undefined,
                    valueGetter: (value, row) => {
                        if (!row) return 0;
                        const val = row[colField];
                        if (val === null || val === undefined) return 0;
                        return isPercentage ? val : val / 100000;
                    },
                    valueFormatter: (params) => {
                        const value = params.value;
                        if (value === null || value === undefined) return isPercentage ? '0.00%' : '0.00';
                        if (isPercentage) {
                            return `${Number(value).toFixed(2)}%`;
                        }
                        return formatLacs(value);
                    },
                    // 🎯 Highlight Logic: apply 'total-cell' if it's a series total
                    cellClassName: isTotal ? 'total-cell' : 'allocation-cell',
                    // 💡 Contextual Tooltip: show row details on hover (Bug 16)
                    renderCell: (params) => (
                        <Tooltip
                            title={
                                <Box sx={{ p: 0.5 }}>
                                    <Typography variant="caption" display="block" sx={{ fontWeight: 700, mb: 0.5, borderBottom: '1px solid rgba(255,255,255,0.2)', pb: 0.5 }}>
                                        {params.row.uid}
                                    </Typography>
                                    <Typography variant="caption" display="block"><b>Service:</b> {params.row.service_description || '-'}</Typography>
                                    <Typography variant="caption" display="block"><b>Vendor:</b> {params.row.vendor || '-'}</Typography>
                                    <Typography variant="caption" display="block"><b>PO Entity:</b> {params.row.po_entity || '-'}</Typography>
                                    <Typography variant="caption" display="block"><b>Type:</b> {params.row.service_type || '-'}</Typography>
                                </Box>
                            }
                            arrow
                            placement="top"
                            enterDelay={400}
                        >
                            <Box sx={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', cursor: 'help' }}>
                                {params.formattedValue}
                            </Box>
                        </Tooltip>
                    )
                });
            });
        });

        return [...baseCols, ...dynamicCols];
    }, [dynamicColumns]); // Add dynamicColumns as dependency

    return (
        <Box sx={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', backgroundColor: '#fff', overflow: 'hidden' }}>
            {/* Header - Matches BudgetList.jsx */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5, px: 2, pt: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <AccountBalance sx={{ fontSize: 28, color: '#1a237e' }} />
                    <Box>
                        <Stack direction="row" spacing={1} alignItems="center">
                            <Typography sx={{ fontWeight: 800, color: '#1a237e', fontSize: '1rem' }}>
                                NET BUDGET - {selectedFY} (PROVISIONAL)
                            </Typography>
                            {lastUpdated && (
                                <Typography variant="caption" sx={{ color: '#2e7d32', fontStyle: 'italic', fontWeight: 600 }}>
                                    • Updated {lastUpdated}
                                </Typography>
                            )}
                        </Stack>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                            <Typography variant="caption" sx={{ fontSize: '0.7rem', color: 'text.secondary', fontWeight: 600 }}>
                                Active Context: {selectedFY} | Live Calculations
                            </Typography>
                            <Tooltip title="Data sourced directly from BUDGET_TRACKER. Any changes reflect immediately. Calculations are performed in real-time.">
                                <InfoOutlined sx={{ fontSize: 12, color: 'text.secondary', cursor: 'pointer' }} />
                            </Tooltip>
                        </Box>
                    </Box>
                </Box>

                <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
                    <FormControl size="small" sx={{ minWidth: 120 }}>
                        <InputLabel>View FY</InputLabel>
                        <Select
                            value={selectedFY}
                            label="View FY"
                            onChange={(e) => setSelectedFY(e.target.value)}
                            disabled={loading}
                            sx={{ borderRadius: 1.5, fontSize: '0.75rem' }}
                        >
                            {fiscalYears.map(fy => (
                                <MenuItem key={fy} value={fy} sx={{ fontSize: '0.75rem' }}>
                                    {fy}
                                </MenuItem>
                            ))}
                        </Select>
                    </FormControl>

                    <Tooltip title="Trigger a full recalculation of net budget data for the selected FY. This may take a moment.">
                        <span>
                            <Button
                                variant="outlined"
                                size="small"
                                startIcon={loading ? <CircularProgress size={16} /> : <Refresh />}
                                onClick={handleRecalculate}
                                disabled={loading}
                                sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5 }}
                            >
                                Recalculate
                            </Button>
                        </span>
                    </Tooltip>

                    <Tooltip title="🚀 Use Mars Logic: Vectorized high-speed calculation. Best for large data sets.">
                        <span>
                            <Button
                                variant="contained"
                                size="small"
                                color="secondary"
                                startIcon={loading ? <CircularProgress size={16} color="inherit" /> : <RocketLaunch />}
                                onClick={handleFastRecalculate}
                                disabled={loading}
                                sx={{ 
                                    textTransform: 'none', 
                                    borderRadius: 1.5, 
                                    fontSize: '0.75rem', 
                                    py: 0.5,
                                    background: 'linear-gradient(45deg, #7b1fa2 30%, #9c27b0 90%)',
                                    fontWeight: 700
                                }}
                            >
                                Fast Recalc
                            </Button>
                        </span>
                    </Tooltip>

                    <Tooltip title="📋 Financial Audit: Compare internal system allocations against an external source Excel file.">
                        <span>
                            <Button
                                variant="outlined"
                                size="small"
                                color="warning"
                                component="label"
                                startIcon={loading ? <CircularProgress size={16} color="inherit" /> : <FactCheck />}
                                disabled={loading}
                                sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5 }}
                            >
                                Reconcile
                                <input
                                    type="file"
                                    hidden
                                    accept=".xlsx, .xls"
                                    onChange={(e) => {
                                        if (e.target.files?.[0]) handleReconcile(e.target.files[0]);
                                        e.target.value = null;
                                    }}
                                />
                            </Button>
                        </span>
                    </Tooltip>

                    <Tooltip title={rows.length === 0 ? "No data to export" : "Download as Excel"}>
                        <span>
                            <Button
                                variant="contained"
                                size="small"
                                startIcon={<Download />}
                                onClick={handleExport}
                                disabled={loading || rows.length === 0 || error}
                                sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, backgroundColor: '#2e7d32' }}
                            >
                                Export
                            </Button>
                        </span>
                    </Tooltip>
                </Box>
            </Box>

            {/* Error Alert (Bug 13: Reserved space to prevent jitter) */}
            <Box sx={{ minHeight: error ? 'auto' : 0, mb: error ? 1 : 0, transition: 'all 0.3s ease' }}>
                {error && (
                    <Alert
                        severity="error"
                        variant="filled"
                        onClose={() => setError(null)}
                        sx={{ mx: 2, borderRadius: 1, fontSize: '0.75rem', '& .MuiAlert-icon': { fontSize: 18 } }}
                    >
                        {error}
                    </Alert>
                )}
            </Box>

            {/* DataGrid - EXACT styling from BudgetList.jsx */}
            <Box sx={{ flexGrow: 1, width: '100%', overflowY: 'auto' }}>
                <DataGrid
                    rows={rows}
                    columns={columns}
                    rowCount={totalRows}
                    loading={loading}
                    paginationMode="server"
                    paginationModel={paginationModel}
                    onPaginationModelChange={setPaginationModel}
                    pageSizeOptions={[25, 50, 100]}
                    filterMode="server"
                    filterModel={filterModel}
                    onFilterModelChange={(newFilterModel) => setFilterModel(newFilterModel)}
                    slots={{
                        toolbar: CustomToolbar,
                        loadingOverlay: CustomLoadingOverlay,
                        noRowsOverlay: () => error ? (
                            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', p: 3 }}>
                                <Typography variant="h6" color="error" gutterBottom>❌ Data Loading Failed</Typography>
                                <Typography variant="body2" color="text.secondary">{error}</Typography>
                            </Box>
                        ) : <CustomNoRowsOverlay />
                    }}
                    slotProps={{
                        loadingOverlay: {
                            variant: 'skeleton',
                            noRowsVariant: 'skeleton',
                        },
                    }}
                    density="compact"
                    disableRowSelectionOnClick
                    getRowClassName={(params) => params.row.isTotalRow ? 'total-row' : ''}
                    sx={{
                        border: 'none',
                        '& .MuiDataGrid-columnHeaders': {
                            backgroundColor: '#f1f3f4',
                            minHeight: '28px !important',
                            maxHeight: '28px !important',
                            lineHeight: '1 !important'
                        },
                        '& .MuiDataGrid-columnHeaderTitle': {
                            fontSize: '11px',
                            fontWeight: 900,
                            whiteSpace: 'normal',
                            lineHeight: '1.2',
                            textAlign: 'center',
                            color: '#1e293b'
                        },
                        '& .MuiDataGrid-cell': {
                            fontSize: '11px',
                            padding: '4px 8px !important',
                            borderBottom: '1px solid #f1f5f9',
                        },
                        '& .total-row': {
                            backgroundColor: 'rgba(22, 163, 74, 0.05) !important',
                            fontWeight: 900,
                            borderBottom: '2px solid rgba(22, 163, 74, 0.2) !important',
                            '& .MuiDataGrid-cell': {
                                color: '#16a34a !important',
                                fontSize: '11px !important',
                                fontWeight: '900 !important'
                            }
                        },
                        '& .MuiDataGrid-footerContainer': {
                            minHeight: '40px !important',
                            maxHeight: '40px !important'
                        },
                        '& .entity-header': {
                            backgroundColor: '#e3f2fd !important',
                            color: '#0d47a1',
                        },
                        '& .gross-budget-cell': {
                            fontWeight: 700,
                            color: '#1a237e',
                            backgroundColor: 'rgba(26, 35, 126, 0.04)'
                        },
                        '& .total-cell': {
                            fontWeight: 700,
                            color: '#0d47a1',
                            backgroundColor: 'rgba(13, 71, 161, 0.08)',
                            borderLeft: '2px solid #0d47a1'
                        },
                        '& .entity-cell': {
                            color: '#4F46E5',
                        },
                        '& .MuiDataGrid-cell:focus': {
                            outline: 'none'
                        }
                    }}
                />
            </Box>

            {/* Reconciliation Results Dialog (Mars Powered) */}
            <ReconciliationDialog
                open={reconDialogOpen}
                onClose={() => setReconDialogOpen(false)}
                result={reconResult}
            />

            {/* Snackbar for notifications */}
            <Snackbar
                open={snackbar.open}
                autoHideDuration={3000}
                onClose={() => setSnackbar({ ...snackbar, open: false })}
            >
                <Alert severity={snackbar.severity} sx={{ width: '100%' }}>
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
};

export default NetBudget;
