import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Button, CircularProgress,
    FormControl, InputLabel, Select, MenuItem, Tooltip, Snackbar, Alert, Stack
} from '@mui/material';
import { DataGrid, GridToolbarContainer, GridToolbarQuickFilter, GridToolbarColumnsButton, GridToolbarFilterButton, GridToolbarDensitySelector } from '@mui/x-data-grid';
import { Download, InfoOutlined, Refresh, OpenInNew, Receipt } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';
import { getCurrentFiscalYear, getAvailableFiscalYears } from '../utils/fiscalYearUtils';
import { CustomNoRowsOverlay, CustomLoadingOverlay } from '../components/CustomDataGridOverlays';

// Expects value already in Lacs (division by 100000 done in column valueGetter)
const formatLacs = (amount) => {
    if (amount === undefined || amount === null) return '-';
    return Number(amount).toLocaleString('en-IN', {
        maximumFractionDigits: 2,
        minimumFractionDigits: 2
    });
};

const ActualsList = () => {
    // Get global search from Layout via Outlet context
    const { searchQuery } = useOutletContext();
    const { user } = useAuth();

    const [rows, setRows] = useState([]);
    const [totalRows, setTotalRows] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });
    const [dynamicColumns, setDynamicColumns] = useState([]); // Store columns from API
    const [lastUpdated, setLastUpdated] = useState(null);

    const navigate = useNavigate();

    // FY Management
    const [selectedFY, setSelectedFY] = useState(() => sessionStorage.getItem('actuals_selectedFY') || getCurrentFiscalYear());
    const [fiscalYears, setFiscalYears] = useState(getAvailableFiscalYears().map(y => y.label));

    // Grid Filtering and Pagination
    const [filterModel, setFilterModel] = useState({ items: [] });
    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 25 });

    // Custom Toolbar
    const CustomToolbar = () => (
        <GridToolbarContainer sx={{ p: 1, display: 'flex', justifyContent: 'space-between' }}>
            <Box>
                <GridToolbarColumnsButton />
                <GridToolbarFilterButton />
                <GridToolbarDensitySelector />
            </Box>
            <GridToolbarQuickFilter
                placeholder="Search Net Actuals..."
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

    // Fetch available FYs and Master Data on mount
    useEffect(() => {
        const fetchFYs = async () => {
            try {
                const res = await api.get('/budgets/fys');
                const fys = res.data || res;
                if (Array.isArray(fys) && fys.length > 0) {
                    setFiscalYears(fys);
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

    // FETCH NET ACTUALS
    const fetchNetActual = async (params = {}) => {
        if (!selectedFY) return;

        setLoading(true);
        setError(null);
        try {
            // Using /budgets/tracker/actual_v2 as determined by backend analysis
            let url = `/budgets/tracker/actual_v2`;
            const queryParams = {
                fy: selectedFY,
                search: searchQuery || '',
                page: paginationModel.page,
                pageSize: paginationModel.pageSize,
                filters: JSON.stringify(filterModel),
                refresh: params.refresh || false
            };

            const response = await api.get(url, { params: queryParams });
            const data = response.data || response;

            if (data.columns) {
                setDynamicColumns(data.columns);
            }

            setRows(data.rows || []);
            setTotalRows(data.totalRows || 0);
            setLastUpdated(new Date().toLocaleTimeString());
        } catch (err) {
            console.error('❌ Error fetching net actuals:', err);
            const detail = err.response?.data?.detail || err.message || 'Unknown network error';
            setError(`Failed to load data: ${detail}`);
            setRows([]);
            setTotalRows(0);
        } finally {
            setLoading(false);
        }
    };

    // Auto-refresh logic
    useEffect(() => {
        if (selectedFY) {
            setRows([]);
            setTotalRows(0);
            setError(null);
            sessionStorage.setItem('actuals_selectedFY', selectedFY);
            fetchNetActual();
        }
    }, [selectedFY, searchQuery, paginationModel.page, paginationModel.pageSize, filterModel]);

    const handleRecalculate = () => {
        setSnackbar({ open: true, message: `Recalculating Actuals for ${selectedFY}...`, severity: 'info' });
        fetchNetActual({ refresh: true });
    };

    const handleExport = async () => {
        try {
            const response = await api.get('/budgets/tracker/net/export', {
                params: { fy: selectedFY },
                responseType: 'blob'
            });
            const url = window.URL.createObjectURL(new Blob([response]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `Net_Actuals_${selectedFY}_${new Date().toISOString().slice(0,10)}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);
        } catch {
            setSnackbar({ open: true, message: 'Export failed. Please try again.', severity: 'error' });
        }
    };

    // Columns Definition - STRICT PARITY WITH NetBudget.jsx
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
                field: 'renewal_date',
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
                // Explicitly handle zero or blank PO entity (Parity with NetBudget)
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
                field: 'actuals',
                headerName: 'Actual (Lacs)',
                width: 110,
                type: 'number',
                align: 'right',
                headerAlign: 'right',
                valueGetter: (value, row) => (row?.actuals || 0) / 100000,
                valueFormatter: (value) => formatLacs(value),
                cellClassName: 'gross-budget-cell' // Keeping style class same for visual consistency
            },
        ];

        // 2. Dynamic Entity Columns from API
        // Matches logic in NetBudget.jsx (lines 320-386)
        const seriesPrefixes = ["01", "02", "03", "04", "05"];
        const dynamicCols = [];

        seriesPrefixes.forEach(prefix => {
            const colsForPrefix = dynamicColumns.filter(col => col.startsWith(`${prefix}_`));

            colsForPrefix.forEach(colField => {
                const isTotal = colField.endsWith('_TOTAL');
                const isPercentage = prefix === "01";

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
                    // Logic updated: Pin 03 total for Actuals view, vs 01/02 for Budget view
                    pinned: isTotal && (prefix === "03") ? 'left' : undefined,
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
                    cellClassName: isTotal ? 'total-cell' : 'allocation-cell',
                    // Contextual Tooltip (Parity with NetBudget Bug 16)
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
    }, [dynamicColumns]);

    return (
        <Box sx={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', backgroundColor: '#fff', overflow: 'hidden' }}>
            {/* Header */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5, px: 2, pt: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Receipt sx={{ fontSize: 28, color: '#1a237e' }} />
                    <Box>
                        <Stack direction="row" spacing={1} alignItems="center">
                            <Typography sx={{ fontWeight: 800, color: '#1a237e', fontSize: '1rem' }}>
                                ACTUALS MANAGEMENT - {selectedFY} (DRAFT)
                            </Typography>
                            {lastUpdated && (
                                <Typography variant="caption" sx={{ color: '#2e7d32', fontStyle: 'italic', fontWeight: 600 }}>
                                    • Updated {lastUpdated}
                                </Typography>
                            )}
                        </Stack>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                            <Typography variant="caption" sx={{ fontSize: '0.7rem', color: 'text.secondary', fontWeight: 600 }}>
                                Active Context: {selectedFY} | Net Actuals View
                            </Typography>
                        </Box>
                    </Box>
                </Box>

                <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
                    <Button
                        variant="contained"
                        size="small"
                        startIcon={<OpenInNew />}
                        onClick={() => navigate('/po-details')}
                        sx={{
                            textTransform: 'none',
                            borderRadius: 1.5,
                            fontWeight: 700,
                            backgroundColor: '#1a237e',
                            '&:hover': { backgroundColor: '#3949ab' },
                            fontSize: '0.75rem', py: 0.5
                        }}
                    >
                        Update via PO Details
                    </Button>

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

                    <Tooltip title="Recalculate Actuals Distribution">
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

                    <Tooltip title="Export Net Actuals to Excel">
                        <span>
                            <Button
                                variant="contained"
                                size="small"
                                startIcon={<Download />}
                                onClick={handleExport}
                                disabled={loading}
                                sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, backgroundColor: '#2e7d32' }}
                            >
                                Export
                            </Button>
                        </span>
                    </Tooltip>
                </Box>
            </Box>

            {/* Error Alert */}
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

            {/* DataGrid */}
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

export default ActualsList;
