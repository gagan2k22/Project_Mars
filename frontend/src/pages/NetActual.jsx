import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Paper, Alert, Button, CircularProgress,
    FormControl, InputLabel, Select, MenuItem, Tooltip
} from '@mui/material';
import { DataGrid, GridToolbar } from '@mui/x-data-grid';
import { Download, BarChart, InfoOutlined } from '@mui/icons-material';
import { pageContainerStyles, pageHeaderStyles, pageTitleStyles } from '../styles/commonStyles';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';
import { getCurrentFiscalYear, getAvailableFiscalYears } from '../utils/fiscalYearUtils';

const formatLacs = (amount) => {
    if (amount === undefined || amount === null) return '-';
    return Number(amount).toLocaleString('en-IN', {
        maximumFractionDigits: 2,
        minimumFractionDigits: 2
    });
};

const NetActual = () => {
    // Get global search from Layout via Outlet context
    const { searchQuery } = useOutletContext();
    const { user } = useAuth();

    const [rows, setRows] = useState([]);
    const [entities, setEntities] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // FY Management
    const [selectedFY, setSelectedFY] = useState(getCurrentFiscalYear());
    const [fiscalYears, setFiscalYears] = useState(getAvailableFiscalYears().map(y => y.label));

    // Grid Filtering
    const [filterModel, setFilterModel] = useState({ items: [] });

    // Fetch available FYs on mount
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


    const fetchNetActual = async (params = {}) => {
        setLoading(true);
        setError(null);
        try {
            let url = `/budgets/net-actual?fy=${selectedFY}&search=${searchQuery || ''}`;

            if (params.refresh) {
                url += `&refresh=true`;
            }

            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                url += `&filters=${encodeURIComponent(JSON.stringify(filterModel))}`;
            }

            const response = await api.get(url);

            // Flatten the distributions into columns for DataGrid
            const flattenedRows = (response.rows || []).map(row => {
                const flatRow = { ...row };
                if (row.distributions) {
                    Object.keys(row.distributions).forEach(col => {
                        flatRow[col] = row.distributions[col];
                    });
                }
                return flatRow;
            });

            setRows(flattenedRows);

            // 🎯 Add Global Total Row
            if (flattenedRows.length > 0 && response.columns) {
                const totalRow = {
                    id: 'GLOBAL_TOTAL_ROW_ACTUALS',
                    uid: 'TOTALS',
                    vendor: '★ GRAND TOTAL ★',
                    service_description: 'Summary of all visible rows',
                    budget_head: 'TOTAL',
                    tower: 'TOTAL',
                    allocation_basis: 'N/A',
                    isTotalRow: true,
                    actuals: flattenedRows.reduce((sum, r) => sum + (r.actuals || 0), 0)
                };

                // Sum all entity columns
                response.columns.forEach(col => {
                    totalRow[col] = flattenedRows.reduce((sum, r) => sum + (r[col] || 0), 0);
                });

                setRows([totalRow, ...flattenedRows]);
            } else {
                setRows(flattenedRows);
            }

            setEntities(response.columns || []);
        } catch (err) {
            console.error('Error fetching net actual:', err);
            setError('Failed to calculate net actual for ' + selectedFY + '. ' + (err.response?.data?.detail || ''));
            setRows([]);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchNetActual();
    }, [selectedFY, searchQuery, filterModel]);

    const handleExport = async () => {
        // Fallback to DataGrid CSV export
    };

    const columns = useMemo(() => {
        const baseCols = [
            { field: 'uid', headerName: 'UID', width: 110, pinned: 'left' },
            { field: 'vendor', headerName: 'Vendor', width: 140 },
            { field: 'service_description', headerName: 'Service Description', width: 220 },
            { field: 'tower', headerName: 'Tower', width: 90, align: 'center', headerAlign: 'center' },
            { field: 'budget_head', headerName: 'Budget Head', width: 140 },
            { field: 'service_type', headerName: 'Type', width: 100 },
            {
                field: 'actuals',
                headerName: 'Gross Actuals (Lacs)',
                width: 140,
                type: 'number',
                valueGetter: ({ value }) => (value || 0) / 100000,
                valueFormatter: ({ value }) => formatLacs(value),
                cellClassName: 'gross-actuals-cell'
            },
            { field: 'allocation_basis', headerName: 'Basis', width: 140 },
            {
                field: 'explain',
                headerName: 'Info',
                width: 60,
                sortable: false,
                filterable: false,
                renderCell: (params) => (
                    <Tooltip title={params.row.allocation_reason || 'No explanation available'}>
                        <InfoOutlined sx={{ fontSize: 20, color: 'text.secondary', cursor: 'help' }} />
                    </Tooltip>
                )
            },
        ];

        const entityCols = entities.map(entityCol => ({
            field: entityCol,
            headerName: entityCol,
            width: 130,
            type: 'number',
            valueGetter: (params) => {
                const val = params?.value;
                return val ? val / 100000 : 0;
            },
            valueFormatter: (params) => {
                const val = params?.value;
                return val ? formatLacs(val) : '0.00';
            },
            headerClassName: 'entity-header',
            cellClassName: 'entity-cell'
        }));

        return [...baseCols, ...entityCols];
    }, [entities]);

    return (
        <Box sx={pageContainerStyles}>
            <Box sx={pageHeaderStyles}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <BarChart sx={{ fontSize: 32, color: 'secondary.main' }} />
                    <Box>
                        <Typography sx={pageTitleStyles}>Net Actual Report</Typography>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                            <Typography variant="caption" color="text.secondary">
                                Actual spend split across entities based on BOA rules
                            </Typography>
                            <Tooltip title="This report splits Gross Actuals using BOA Allocation Bases or PO Entities.">
                                <InfoOutlined sx={{ fontSize: 14, color: 'text.secondary', cursor: 'pointer' }} />
                            </Tooltip>
                        </Box>
                    </Box>
                </Box>

                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <FormControl size="small" sx={{ minWidth: 120 }}>
                        <InputLabel>Fiscal Year</InputLabel>
                        <Select
                            value={selectedFY}
                            label="Fiscal Year"
                            onChange={(e) => setSelectedFY(e.target.value)}
                        >
                            {fiscalYears.map(fy => (
                                <MenuItem key={fy} value={fy}>{fy}</MenuItem>
                            ))}
                        </Select>
                    </FormControl>

                    <Button
                        variant="outlined"
                        color="primary"
                        startIcon={loading ? <CircularProgress size={16} /> : <BarChart />}
                        onClick={() => fetchNetActual({ refresh: true })}
                        disabled={loading}
                        sx={{ borderRadius: 2, textTransform: 'none' }}
                    >
                        Recalculate
                    </Button>

                    <Button
                        variant="contained"
                        color="success"
                        startIcon={<Download />}
                        onClick={handleExport}
                        disabled={loading || rows.length === 0}
                        sx={{ borderRadius: 2, textTransform: 'none', px: 3 }}
                    >
                        Export
                    </Button>
                </Box>
            </Box>

            {error && (
                <Alert severity="warning" variant="outlined" sx={{ mb: 2, borderRadius: 2, bgcolor: 'rgba(255, 152, 0, 0.05)' }}>
                    {error}
                </Alert>
            )}

            <Paper
                elevation={0}
                sx={{
                    height: 'calc(100vh - 200px)',
                    width: '100%',
                    borderRadius: 3,
                    overflow: 'hidden',
                    border: '1px solid #E5E7EB',
                    boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)'
                }}
            >
                <DataGrid
                    rows={rows}
                    columns={columns}
                    loading={loading}
                    onFilterModelChange={setFilterModel}
                    getRowClassName={(params) => params.row.isTotalRow ? 'total-row' : ''}
                    slots={{ toolbar: GridToolbar }}
                    slotProps={{
                        toolbar: {
                            showQuickFilter: true,
                            quickFilterProps: { debounceMs: 500 },
                        },
                    }}
                    sx={{
                        border: 'none',
                        '& .total-row': {
                            backgroundColor: '#F0FDF4 !important', // Success green background
                            fontWeight: 800,
                            '& .MuiDataGrid-cell': {
                                color: '#166534 !important',
                                fontWeight: '800 !important',
                                borderBottom: '2px solid #166534 !important'
                            }
                        },
                        '& .MuiDataGrid-columnHeaders': {
                            bgcolor: '#F9FAFB',
                            borderBottom: '1px solid #E5E7EB',
                        },
                        '& .entity-header': {
                            bgcolor: '#F0FDF4 !important',
                            color: '#15803d',
                            fontWeight: 'bold'
                        },
                        '& .gross-actuals-cell': {
                            fontWeight: 'bold',
                            color: '#111827',
                            bgcolor: 'rgba(0, 0, 0, 0.02)'
                        },
                        '& .entity-cell': {
                            color: '#16a34a',
                        },
                        '& .MuiDataGrid-focus-visible': {
                            outline: 'none'
                        }
                    }}
                    disableRowSelectionOnClick
                    density="comfortable"
                />
            </Paper>
        </Box>
    );
};

export default NetActual;
