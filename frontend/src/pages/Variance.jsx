/**
 * Variance.jsx — Variance Analysis
 * Budget vs Actual comparison view with FY + Tower filters, summary KPIs, and PPT export.
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Button, CircularProgress, Chip,
    FormControl, InputLabel, Select, MenuItem,
    Snackbar, Alert, Stack, Tooltip
} from '@mui/material';
import {
    DataGrid,
    GridToolbarContainer, GridToolbarQuickFilter,
    GridToolbarColumnsButton, GridToolbarFilterButton,
    GridToolbarDensitySelector, GridToolbarExport
} from '@mui/x-data-grid';
import { CompareArrows, Refresh, Slideshow } from '@mui/icons-material';
import api from '../utils/api';
import { exportTrackerPPT } from '../utils/exportPPT';
import { CustomNoRowsOverlay, CustomLoadingOverlay } from '../components/CustomDataGridOverlays';
import { getCurrentFiscalYear, getAvailableFiscalYears } from '../utils/fiscalYearUtils';

// ── Formatters ────────────────────────────────────────────────────────────────

const fmtLacs = (val) => {
    if (val == null || val === '') return '-';
    return Number(val / 100000).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
};

const fmtLacsRaw = (val) => {
    if (val == null || val === '') return '-';
    return Number(val).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
};

// ── Component ─────────────────────────────────────────────────────────────────

const Variance = () => {
    const { searchQuery } = useOutletContext();

    const [rows, setRows]             = useState([]);
    const [totalRows, setTotalRows]   = useState(0);
    const [loading, setLoading]       = useState(true);
    const [error, setError]           = useState(null);
    const [snackbar, setSnackbar]     = useState({ open: false, message: '', severity: 'success' });
    const [lastUpdated, setLastUpdated] = useState(null);

    // FY & filters
    const [selectedFY, setSelectedFY]     = useState(() => sessionStorage.getItem('variance_fy') || getCurrentFiscalYear());
    const [fiscalYears, setFiscalYears]   = useState(getAvailableFiscalYears().map(y => y.label));
    const [selectedTower, setSelectedTower] = useState('');
    const [towers, setTowers]             = useState([]);

    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 100 });
    const [pptLoading, setPptLoading]           = useState(false);

    const handleExportPPT = async () => {
        setPptLoading(true);
        try {
            await exportTrackerPPT(rows, selectedFY);
        } finally {
            setPptLoading(false);
        }
    };

    // ── Toolbar ───────────────────────────────────────────────────────────────
    const CustomToolbar = () => (
        <GridToolbarContainer sx={{ p: 1, display: 'flex', justifyContent: 'space-between' }}>
            <Box sx={{ display: 'flex', gap: 0.5 }}>
                <GridToolbarColumnsButton />
                <GridToolbarFilterButton />
                <GridToolbarDensitySelector />
                <GridToolbarExport />
            </Box>
            <GridToolbarQuickFilter
                placeholder="Search UID, Vendor, Service..."
                variant="outlined"
                size="small"
                sx={{ width: 280, '& .MuiInputBase-root': { fontSize: '0.75rem', height: 32 } }}
            />
        </GridToolbarContainer>
    );

    // ── Fetch fiscal years ────────────────────────────────────────────────────
    useEffect(() => {
        api.get('/budgets/fys')
            .then(res => {
                const fys = res.data || res;
                if (Array.isArray(fys) && fys.length > 0) {
                    setFiscalYears(fys);
                    if (!fys.includes(selectedFY)) setSelectedFY(fys[fys.length - 1]);
                }
            })
            .catch(() => { /* keep defaults */ });
    }, []);

    // ── Fetch variance data ───────────────────────────────────────────────────
    const fetchData = useCallback(async () => {
        if (!selectedFY) return;
        setLoading(true);
        setError(null);

        try {
            const params = {
                fy: selectedFY,
                page: paginationModel.page,
                pageSize: paginationModel.pageSize,
                search: searchQuery || '',
            };

            if (selectedTower) {
                params.filters = JSON.stringify({
                    items: [{ field: 'tower', operator: 'equals', value: selectedTower }]
                });
            }

            const response = await api.get('/budgets/tracker', { params });
            const data = response.data || response;

            // The tracker returns { rows: [...], totalCount: N }
            const rawRows = data.rows || data.data || [];
            const total   = data.totalCount || data.total || rawRows.length;

            // Populate tower filter from live data (first load)
            if (towers.length === 0 && rawRows.length > 0) {
                const unique = [...new Set(rawRows.map(r => r.tower).filter(Boolean))].sort();
                setTowers(unique);
            }

            setRows(rawRows);
            setTotalRows(total);
            setLastUpdated(new Date().toLocaleTimeString());
        } catch (err) {
            const msg = err.response?.data?.detail || err.message || 'Failed to load data';
            setError(msg);
            setRows([]);
            setTotalRows(0);
        } finally {
            setLoading(false);
        }
    }, [selectedFY, selectedTower, searchQuery, paginationModel]);

    useEffect(() => {
        sessionStorage.setItem('variance_fy', selectedFY);
        fetchData();
    }, [fetchData]);

    // Reset page when FY or tower changes
    useEffect(() => {
        setPaginationModel(prev => ({ ...prev, page: 0 }));
    }, [selectedFY, selectedTower]);

    // ── Summary KPIs ──────────────────────────────────────────────────────────
    const stats = useMemo(() => {
        const totalBudget = rows.reduce((s, r) => s + (r.fy_budget  || 0), 0);
        const totalActual = rows.reduce((s, r) => s + (r.fy_actuals || 0), 0);
        const variance    = totalBudget - totalActual;
        const pct         = totalBudget > 0 ? (totalActual / totalBudget) * 100 : 0;
        const overBudget  = rows.filter(r => (r.fy_actuals || 0) > (r.fy_budget || 0)).length;
        return { totalBudget, totalActual, variance, pct, overBudget };
    }, [rows]);

    // ── Column definitions ────────────────────────────────────────────────────
    const columns = useMemo(() => [
        {
            field: 'uid',
            headerName: 'UID',
            width: 140,
            pinned: 'left',
        },
        {
            field: 'vendor',
            headerName: 'Vendor',
            width: 140,
        },
        {
            field: 'description',
            headerName: 'Service Description',
            flex: 1,
            minWidth: 200,
        },
        {
            field: 'tower',
            headerName: 'Tower',
            width: 110,
        },
        {
            field: 'budget_head',
            headerName: 'Budget Head',
            width: 120,
        },
        {
            field: 'po_entity',
            headerName: 'Entity',
            width: 80,
            align: 'center',
            headerAlign: 'center',
            valueFormatter: (v) => v || '-',
        },
        {
            field: 'initiative_type',
            headerName: 'Initiative',
            width: 90,
        },
        {
            field: 'fy_budget',
            headerName: 'Budget (Lacs)',
            width: 115,
            type: 'number',
            align: 'right',
            headerAlign: 'right',
            valueGetter: (v) => (v || 0) / 100000,
            valueFormatter: (v) => fmtLacsRaw(v),
            cellClassName: 'budget-cell',
        },
        {
            field: 'fy_actuals',
            headerName: 'Actual (Lacs)',
            width: 115,
            type: 'number',
            align: 'right',
            headerAlign: 'right',
            valueGetter: (v) => (v || 0) / 100000,
            valueFormatter: (v) => fmtLacsRaw(v),
            cellClassName: 'actual-cell',
        },
        {
            field: 'variance',
            headerName: 'Variance (Lacs)',
            width: 120,
            type: 'number',
            align: 'right',
            headerAlign: 'right',
            valueGetter: (_v, row) => ((row?.fy_budget || 0) - (row?.fy_actuals || 0)) / 100000,
            valueFormatter: (v) => fmtLacsRaw(v),
            cellClassName: (_p) => (_p.value >= 0 ? 'variance-pos' : 'variance-neg'),
        },
        {
            field: 'utilized_pct',
            headerName: '% Utilized',
            width: 140,
            type: 'number',
            align: 'center',
            headerAlign: 'center',
            valueGetter: (_v, row) => {
                const b = row?.fy_budget  || 0;
                const a = row?.fy_actuals || 0;
                return b > 0 ? (a / b) * 100 : 0;
            },
            valueFormatter: (v) => `${Number(v).toFixed(1)}%`,
            renderCell: (params) => {
                const pct   = params.value || 0;
                const color = pct > 100 ? '#dc2626' : pct > 80 ? '#d97706' : '#16a34a';
                return (
                    <Box sx={{ width: '100%', display: 'flex', alignItems: 'center', gap: 0.75 }}>
                        <Box sx={{
                            flex: 1, height: 7, bgcolor: '#e5e7eb',
                            borderRadius: 3, overflow: 'hidden'
                        }}>
                            <Box sx={{
                                width: `${Math.min(pct, 100)}%`,
                                height: '100%', bgcolor: color, borderRadius: 3
                            }} />
                        </Box>
                        <Typography sx={{ fontSize: '8px', fontWeight: 700, color, minWidth: 32 }}>
                            {`${pct.toFixed(0)}%`}
                        </Typography>
                    </Box>
                );
            }
        },
        {
            field: 'remarks',
            headerName: 'Remarks',
            flex: 0.7,
            minWidth: 110,
        },
    ], []);

    // ── Render ────────────────────────────────────────────────────────────────
    return (
        <Box sx={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', bgcolor: '#fff', overflow: 'hidden' }}>

            {/* ── Header bar ─────────────────────────────────────────────── */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', px: 2, pt: 1, mb: 0.5 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <CompareArrows sx={{ fontSize: 28, color: '#1a237e' }} />
                    <Box>
                        <Stack direction="row" spacing={1} alignItems="center">
                            <Typography sx={{ fontWeight: 800, color: '#1a237e', fontSize: '1rem' }}>
                                VARIANCE ANALYSIS — {selectedFY}
                            </Typography>
                            {lastUpdated && (
                                <Typography variant="caption" sx={{ color: '#2e7d32', fontStyle: 'italic', fontWeight: 600 }}>
                                    • Updated {lastUpdated}
                                </Typography>
                            )}
                        </Stack>
                        <Typography variant="caption" sx={{ color: 'text.secondary', fontSize: '0.7rem', fontWeight: 600 }}>
                            Budget vs Actual | {rows.length} services
                            {stats.overBudget > 0 && ` | ⚠ ${stats.overBudget} over budget`}
                        </Typography>
                    </Box>
                </Box>

                <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center' }}>
                    {/* Tower filter */}
                    <FormControl size="small" sx={{ minWidth: 130 }}>
                        <InputLabel sx={{ fontSize: '0.75rem' }}>Tower</InputLabel>
                        <Select
                            value={selectedTower}
                            label="Tower"
                            onChange={e => setSelectedTower(e.target.value)}
                            sx={{ fontSize: '0.75rem', borderRadius: 1.5 }}
                        >
                            <MenuItem value=""><em>All Towers</em></MenuItem>
                            {towers.map(t => (
                                <MenuItem key={t} value={t} sx={{ fontSize: '0.75rem' }}>{t}</MenuItem>
                            ))}
                        </Select>
                    </FormControl>

                    {/* FY selector */}
                    <FormControl size="small" sx={{ minWidth: 110 }}>
                        <InputLabel sx={{ fontSize: '0.75rem' }}>FY</InputLabel>
                        <Select
                            value={selectedFY}
                            label="FY"
                            onChange={e => setSelectedFY(e.target.value)}
                            disabled={loading}
                            sx={{ fontSize: '0.75rem', borderRadius: 1.5 }}
                        >
                            {fiscalYears.map(fy => (
                                <MenuItem key={fy} value={fy} sx={{ fontSize: '0.75rem' }}>{fy}</MenuItem>
                            ))}
                        </Select>
                    </FormControl>

                    <Tooltip title="Export as PowerPoint">
                        <span>
                            <Button
                                variant="outlined"
                                size="small"
                                startIcon={pptLoading ? <CircularProgress size={14} /> : <Slideshow />}
                                onClick={handleExportPPT}
                                disabled={loading || pptLoading || rows.length === 0}
                                sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, color: '#7c3aed', borderColor: '#7c3aed' }}
                            >
                                PPT
                            </Button>
                        </span>
                    </Tooltip>

                    <Tooltip title="Refresh data">
                        <span>
                            <Button
                                variant="outlined"
                                size="small"
                                startIcon={loading ? <CircularProgress size={14} /> : <Refresh />}
                                onClick={fetchData}
                                disabled={loading}
                                sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5 }}
                            >
                                Refresh
                            </Button>
                        </span>
                    </Tooltip>
                </Box>
            </Box>

            {/* ── Summary chips ───────────────────────────────────────────── */}
            <Box sx={{ px: 2, mb: 0.5, display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                <Chip size="small"
                    label={`Budget: ₹${fmtLacs(stats.totalBudget)} L`}
                    sx={{ bgcolor: '#dbeafe', color: '#1d4ed8', fontWeight: 700, fontSize: '0.7rem' }}
                />
                <Chip size="small"
                    label={`Actual: ₹${fmtLacs(stats.totalActual)} L`}
                    sx={{ bgcolor: '#dcfce7', color: '#166534', fontWeight: 700, fontSize: '0.7rem' }}
                />
                <Chip size="small"
                    label={`${stats.variance >= 0 ? 'Saved' : 'Over'}: ₹${fmtLacs(Math.abs(stats.variance))} L`}
                    sx={{
                        bgcolor: stats.variance >= 0 ? '#dcfce7' : '#fee2e2',
                        color:   stats.variance >= 0 ? '#166534' : '#991b1b',
                        fontWeight: 700, fontSize: '0.7rem'
                    }}
                />
                <Chip size="small"
                    label={`${Number(stats.pct).toFixed(1)}% Utilized`}
                    sx={{
                        bgcolor: stats.pct > 100 ? '#fee2e2' : stats.pct > 80 ? '#fef3c7' : '#dcfce7',
                        color:   stats.pct > 100 ? '#991b1b' : stats.pct > 80 ? '#92400e' : '#166534',
                        fontWeight: 700, fontSize: '0.7rem'
                    }}
                />
                {stats.overBudget > 0 && (
                    <Chip size="small"
                        label={`${stats.overBudget} Over Budget`}
                        sx={{ bgcolor: '#fee2e2', color: '#991b1b', fontWeight: 700, fontSize: '0.7rem' }}
                    />
                )}
            </Box>

            {/* ── Error alert ─────────────────────────────────────────────── */}
            {error && (
                <Alert severity="error" onClose={() => setError(null)}
                    sx={{ mx: 2, mb: 0.5, fontSize: '0.75rem' }}>
                    {error}
                </Alert>
            )}

            {/* ── Data grid ───────────────────────────────────────────────── */}
            <Box sx={{ flexGrow: 1, overflow: 'hidden' }}>
                <DataGrid
                    rows={rows}
                    columns={columns}
                    rowCount={totalRows}
                    loading={loading}
                    paginationMode="server"
                    paginationModel={paginationModel}
                    onPaginationModelChange={setPaginationModel}
                    pageSizeOptions={[50, 100, 200]}
                    slots={{
                        toolbar:        CustomToolbar,
                        loadingOverlay: CustomLoadingOverlay,
                        noRowsOverlay:  () => <CustomNoRowsOverlay />,
                    }}
                    slotProps={{
                        loadingOverlay: { variant: 'skeleton', noRowsVariant: 'skeleton' },
                    }}
                    density="compact"
                    disableRowSelectionOnClick
                    sx={{
                        border: 'none',
                        '& .MuiDataGrid-columnHeaders': {
                            backgroundColor: '#f1f3f4',
                            minHeight: '28px !important',
                            maxHeight: '28px !important',
                            lineHeight: '1 !important',
                        },
                        '& .MuiDataGrid-columnHeaderTitle': {
                            fontSize: '8.5px',
                            fontWeight: 900,
                            whiteSpace: 'normal',
                            lineHeight: '1.1',
                            textAlign: 'center',
                        },
                        '& .MuiDataGrid-cell': {
                            fontSize: '8.5px',
                            padding: '0 2px !important',
                            borderBottom: '1px solid #f5f5f5',
                        },
                        '& .MuiDataGrid-footerContainer': {
                            minHeight: '30px !important',
                            maxHeight: '30px !important',
                        },
                        '& .budget-cell': {
                            color: '#1d4ed8',
                            fontWeight: 700,
                            backgroundColor: 'rgba(29,78,216,0.04)',
                        },
                        '& .actual-cell': {
                            color: '#166534',
                            fontWeight: 700,
                            backgroundColor: 'rgba(22,101,52,0.04)',
                        },
                        '& .variance-pos': {
                            color: '#166534',
                            fontWeight: 700,
                        },
                        '& .variance-neg': {
                            color: '#dc2626',
                            fontWeight: 700,
                        },
                    }}
                />
            </Box>

            <Snackbar
                open={snackbar.open}
                autoHideDuration={3000}
                onClose={() => setSnackbar(p => ({ ...p, open: false }))}
            >
                <Alert severity={snackbar.severity} sx={{ width: '100%' }}>
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
};

export default Variance;
