import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Button, CircularProgress,
    FormControl, InputLabel, Select, MenuItem, Tooltip, Snackbar, Alert
} from '@mui/material';
import { DataGrid, GridToolbar } from '@mui/x-data-grid';
import { Download, AccountBalance, InfoOutlined, Refresh } from '@mui/icons-material';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';

/**
 * 🚀 NET BUDGET - REAL-TIME DERIVED VIEW
 * 
 * ✅ CRITICAL REQUIREMENTS:
 * 1. Data Source: BUDGET_TRACKER table (ServiceMaster + FYFinancials)
 * 2. Real-Time Sync: Any change in BUDGET_TRACKER reflects immediately
 * 3. UI/UX Standardization: Matches BudgetList.jsx exactly
 * 4. Performance: Super-fast live calculations
 */

const NetBudget = () => {
    // Get global search from Layout via Outlet context
    const { searchQuery } = useOutletContext();
    const { user } = useAuth();

    const [rows, setRows] = useState([]);
    const [totalRows, setTotalRows] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });

    // FY Management
    const [selectedFY, setSelectedFY] = useState('FY2025');
    const [fiscalYears, setFiscalYears] = useState(['FY2024', 'FY2025']);

    // Grid Filtering and Pagination - Server-side for performance
    const [filterModel, setFilterModel] = useState({ items: [] });
    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 25 });

    // Fetch available FYs on mount
    useEffect(() => {
        const fetchFYs = async () => {
            try {
                const res = await api.get('/budgets/fys');
                const fys = res.data || res;
                if (Array.isArray(fys) && fys.length > 0) {
                    setFiscalYears(fys);
                    // Use FY2025 as default if available, else latest
                    if (fys.includes('FY2025')) setSelectedFY('FY2025');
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
    const fetchNetBudget = async (params = {}) => {
        setLoading(true);
        setError(null);
        try {
            const { page, pageSize } = paginationModel;
            let url = `/budgets/tracker/net?fy=${selectedFY}&search=${searchQuery || ''}&page=${page}&pageSize=${pageSize}`;

            // Force recalculation if requested
            if (params.refresh) {
                url += `&refresh=true`;
            }

            // Apply server-side filters
            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                url += `&filters=${encodeURIComponent(JSON.stringify(filterModel))}`;
            }

            console.log('🔄 Fetching Net Budget from BUDGET_TRACKER:', url);
            const response = await api.get(url);

            // Flatten the distributions into columns for DataGrid
            const flattenedRows = (response.rows || []).map(row => {
                const flatRow = { ...row };
                // Merge distribution columns into row
                if (row.distributions) {
                    Object.keys(row.distributions).forEach(col => {
                        flatRow[col] = row.distributions[col];
                    });
                }
                return flatRow;
            });

            setRows(flattenedRows);
            console.log(`✅ Loaded ${flattenedRows.length} rows from BUDGET_TRACKER`);
        } catch (err) {
            console.error('❌ Error fetching net budget:', err);
            setError('Failed to calculate net budget for ' + selectedFY + '. ' + (err.response?.data?.detail || err.message || ''));
            setRows([]);
        } finally {
            setLoading(false);
        }
    };

    // Auto-refresh on FY, search, or filter change
    useEffect(() => {
        fetchNetBudget();
    }, [selectedFY, searchQuery, paginationModel, filterModel]);

    const showSnackbar = (message, severity = 'success') => {
        setSnackbar({ open: true, message, severity });
    };

    const handleExport = async () => {
        try {
            showSnackbar('Export functionality coming soon', 'info');
            // TODO: Implement Excel export via backend
        } catch (error) {
            console.error('Export failed:', error);
            showSnackbar('Export failed: ' + error.message, 'error');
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
                width: 120,
                pinned: 'left',
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'vendor',
                headerName: 'Vendor',
                width: 140,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'service_description',
                headerName: 'Service Description',
                width: 220,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'renewal_date', // Backend sends this
                headerName: 'Renewal Date',
                width: 110,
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
                width: 140,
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
                width: 140,
                align: 'center',
                headerAlign: 'center'
            },
            {
                field: 'allocation_basis',
                headerName: 'Allocation Basis',
                width: 150,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'initiative_type',
                headerName: 'Initiative Type',
                width: 120,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'service_type',
                headerName: 'Service Type',
                width: 120,
                align: 'left',
                headerAlign: 'left'
            },
            {
                field: 'budget',
                headerName: 'Budget',
                width: 130,
                type: 'number',
                align: 'right',
                headerAlign: 'right',
                valueGetter: (value, row) => row?.budget || 0,
                valueFormatter: (value) => value != null ? new Intl.NumberFormat('en-IN', {
                    style: 'currency',
                    currency: 'INR',
                    maximumFractionDigits: 0
                }).format(value) : '-',
                cellClassName: 'gross-budget-cell'
            },
        ];

        // 2. Dynamic Entity Columns (02, 03, 04 Series)
        const entityNames = [
            "JPM Corporate", "JPHI Corporate", "Biosys - Bengaluru", "Biosys - Noida",
            "Biosys - Greater Noida", "Pharmova - API", "JGL - Dosage", "JGL - IBP",
            "Cadista - Dosage", "JDI – Radio Pharmaceuticals", "JDI - Radiopharmacies",
            "JHS GP CMO", "JHS LLC - CMO", "JHS LLC - Allergy", "Ingrevia",
            "JIL - JACPL", "JFL", "Consumer", "JTI", "JOGPL", "Enpro", "Total"
        ];

        const seriesPrefixes = ["02", "03", "04"];
        const dynamicCols = [];

        seriesPrefixes.forEach(prefix => {
            entityNames.forEach(entity => {
                const colHeader = `${prefix} - ${entity}`;
                // Sanitize entity name to match backend 02_ENTITY format
                const sanitized = entity.toUpperCase().replace(/[^A-Z0-9]/g, '_').replace(/_+/g, '_').replace(/_$/, '');
                const colField = `${prefix}_${sanitized}`;

                dynamicCols.push({
                    field: colField,
                    headerName: colHeader,
                    width: 140,
                    type: 'number',
                    align: 'right',
                    headerAlign: 'center',
                    valueGetter: (value, row) => row ? row[colField] : 0,
                    valueFormatter: (value) => value != null ? new Intl.NumberFormat('en-IN', {
                        style: 'currency',
                        currency: 'INR',
                        maximumFractionDigits: 0
                    }).format(value) : '-',
                    cellClassName: 'allocation-cell'
                });
            });
        });

        return [...baseCols, ...dynamicCols];
    }, []);

    return (
        <Box sx={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', backgroundColor: '#fff', overflow: 'hidden' }}>
            {/* Header - Matches BudgetList.jsx */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5, px: 2, pt: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <AccountBalance sx={{ fontSize: 28, color: '#1a237e' }} />
                    <Box>
                        <Typography sx={{ fontWeight: 800, color: '#1a237e', fontSize: '1rem' }}>
                            NET BUDGET
                        </Typography>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                            <Typography variant="caption" sx={{ fontSize: '0.7rem', color: 'text.secondary' }}>
                                Real-time view from Budget Tracker
                            </Typography>
                            <Tooltip title="Data sourced directly from BUDGET_TRACKER. Any changes reflect immediately.">
                                <InfoOutlined sx={{ fontSize: 12, color: 'text.secondary', cursor: 'pointer' }} />
                            </Tooltip>
                        </Box>
                    </Box>
                </Box>

                <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
                    <FormControl size="small" sx={{ minWidth: 110 }}>
                        <InputLabel>View FY</InputLabel>
                        <Select
                            value={selectedFY}
                            label="View FY"
                            onChange={(e) => setSelectedFY(e.target.value)}
                        >
                            {fiscalYears.map(fy => (
                                <MenuItem key={fy} value={fy}>{fy}</MenuItem>
                            ))}
                        </Select>
                    </FormControl>

                    <Button
                        variant="outlined"
                        size="small"
                        startIcon={loading ? <CircularProgress size={16} /> : <Refresh />}
                        onClick={() => fetchNetBudget({ refresh: true })}
                        disabled={loading}
                        sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5 }}
                    >
                        Recalculate
                    </Button>

                    <Button
                        variant="contained"
                        size="small"
                        startIcon={<Download />}
                        onClick={handleExport}
                        disabled={loading || rows.length === 0}
                        sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, backgroundColor: '#2e7d32' }}
                    >
                        Export
                    </Button>
                </Box>
            </Box>

            {/* Error Alert */}
            {error && (
                <Alert severity="warning" variant="outlined" sx={{ mx: 2, mb: 1, borderRadius: 1, fontSize: '0.75rem' }}>
                    {error}
                </Alert>
            )}

            {/* DataGrid - EXACT styling from BudgetList.jsx */}
            <Box sx={{ flexGrow: 1, width: '100%', overflow: 'hidden' }}>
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
                    slots={{ toolbar: GridToolbar }}
                    slotProps={{
                        toolbar: {
                            showQuickFilter: true,
                            quickFilterProps: { debounceMs: 500 },
                        },
                    }}
                    density="compact"
                    disableRowSelectionOnClick
                    sx={{
                        border: 'none',
                        '& .MuiDataGrid-columnHeaders': {
                            backgroundColor: '#f1f3f4',
                            minHeight: '28px !important',
                            maxHeight: '28px !important',
                            lineHeight: '1 !important'
                        },
                        '& .MuiDataGrid-columnHeaderTitle': {
                            fontSize: '8.5px',
                            fontWeight: 900,
                            whiteSpace: 'normal',
                            lineHeight: '1.1',
                            textAlign: 'center'
                        },
                        '& .MuiDataGrid-cell': {
                            fontSize: '8.5px',
                            padding: '0 2px !important',
                            borderBottom: '1px solid #f5f5f5',
                        },
                        '& .MuiDataGrid-footerContainer': {
                            minHeight: '30px !important',
                            maxHeight: '30px !important'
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
                        '& .entity-cell': {
                            color: '#4F46E5',
                        },
                        '& .MuiDataGrid-cell:focus': {
                            outline: 'none'
                        }
                    }}
                />
            </Box>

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
