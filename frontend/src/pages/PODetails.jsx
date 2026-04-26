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

import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Button, Snackbar, Alert, IconButton, CircularProgress,
    Dialog, DialogTitle, DialogContent, DialogActions, TextField, Chip, Tooltip
} from '@mui/material';
import { DataGrid, GridToolbar, GridActionsCellItem } from '@mui/x-data-grid';
import { Add, Timeline, Download, Edit, Error as ErrorIcon } from '@mui/icons-material';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';

const formatCurrency = (amount) => {
    if (amount === undefined || amount === null) return '-';
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: 0
    }).format(amount);
};

const formatLacs = (amount) => {
    if (amount === undefined || amount === null) return '-';
    return Number(amount).toLocaleString('en-IN', {
        maximumFractionDigits: 2,
        minimumFractionDigits: 2
    });
};

const formatDate = (dateString) => {
    if (!dateString) return '-';
    try {
        const date = new Date(dateString);
        if (isNaN(date.getTime())) return '-';
        const day = date.toLocaleString('en-IN', { day: '2-digit', timeZone: 'Asia/Kolkata' });
        const month = date.toLocaleString('en-IN', { month: 'short', timeZone: 'Asia/Kolkata' }).toUpperCase();
        const year = date.toLocaleString('en-IN', { year: '2-digit', timeZone: 'Asia/Kolkata' });
        return `${day}-${month}-${year}`;
    } catch (e) {
        return '-';
    }
};

const formatDateForInput = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    if (isNaN(date.getTime())) return '';
    return date.toISOString().split('T')[0];
};

const PODetails = () => {
    const { searchQuery } = useOutletContext();
    const { user } = useAuth();

    const [rows, setRows] = useState([]);
    const [totalRows, setTotalRows] = useState(0);
    const [loading, setLoading] = useState(true);

    // Server-side pagination
    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 100 });
    const [filterModel, setFilterModel] = useState({ items: [] });

    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });

    // Actual Update Dialog
    const [entryDialogOpen, setEntryDialogOpen] = useState(false);
    const [selectedRow, setSelectedRow] = useState(null);
    const [newActual, setNewActual] = useState('');
    const [remark, setRemark] = useState('');
    const [submitting, setSubmitting] = useState(false);

    // PR/PO Update Dialog
    const [prPoDialogOpen, setPrPoDialogOpen] = useState(false);
    const [prNumber, setPrNumber] = useState('');
    const [prDate, setPrDate] = useState('');
    const [poNumber, setPoNumber] = useState('');
    const [poDate, setPoDate] = useState('');

    // History \u0026 Rejection Dialog
    const [historyDialogOpen, setHistoryDialogOpen] = useState(false);
    const [historyData, setHistoryData] = useState([]);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [rejectionHistory, setRejectionHistory] = useState([]);

    // FY Selection
    const [selectedFY, setSelectedFY] = useState('FY2024');

    useEffect(() => {
        fetchPOData();
    }, [searchQuery, selectedFY, paginationModel, filterModel]);

    const fetchPOData = async () => {
        setLoading(true);
        try {
            const { page, pageSize } = paginationModel;
            let url = `/budgets/po-details?page=${page}&pageSize=${pageSize}&search=${searchQuery}&fy=${selectedFY}`;

            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                const filtersJson = JSON.stringify(filterModel);
                url += `&filters=${encodeURIComponent(filtersJson)}`;
            }

            const result = await api.get(url);
            setRows((result.rows || result.data?.rows || []).map((r, index) => ({ ...r, id: r.id || index })));
            setTotalRows(result.totalCount || result.data?.totalCount || 0);
        } catch (error) {
            console.error('Fetch error:', error);
            showSnackbar('Failed to fetch PO details', 'error');
        } finally {
            setLoading(false);
        }
    };

    const handleUpdateActual = async (row) => {
        setSelectedRow(row);
        setNewActual(row.actual || '');
        setRemark('');
        setEntryDialogOpen(true);

        // Fetch specific rejection history if status is REJECTED
        if (row.approval_status === 'REJECTED') {
            try {
                const res = await api.get(`/budgets/po-details/pending-approvals?uid=${row.uid}`);
                // Since this might return pending ones, we filter for rejected
                // Or better, we just use the history endpoint if it includes rejection remarks
                const hist = await api.get(`/budgets/po-details/${row.id}/history`);
                const rejections = hist.filter(h => h.remark_text.includes('REJECTED') || h.remark_text.includes('Rejected'));
                setRejectionHistory(rejections);
            } catch (e) {
                console.error("Failed to fetch rejection history", e);
            }
        } else {
            setRejectionHistory([]);
        }
    };

    const handleUpdatePrPo = (row) => {
        setSelectedRow(row);
        setPrNumber(row.pr_number || '');
        setPrDate(formatDateForInput(row.pr_date) || '');
        setPoNumber(row.po_number || '');
        setPoDate(formatDateForInput(row.po_date) || '');
        setPrPoDialogOpen(true);
    };

    const handleSubmitEntry = async () => {
        if (!newActual) {
            showSnackbar('Please enter actual amount', 'warning');
            return;
        }

        const actualValue = parseFloat(newActual);
        const budgetValue = selectedRow.budget || 0;

        // Remarks mandatory only when Actual > Budget
        if (actualValue > budgetValue && (!remark || remark.trim() === '')) {
            showSnackbar('Remarks are mandatory when Actual exceeds Budget', 'warning');
            return;
        }

        if (actualValue < 0) {
            showSnackbar('Actual amount cannot be negative', 'error');
            return;
        }

        setSubmitting(true);
        try {
            const formData = new FormData();
            formData.append('uid', selectedRow.uid);
            formData.append('po_entity', selectedRow.po_entity);
            formData.append('new_actual', actualValue);
            formData.append('remark', remark || '');
            formData.append('fy', selectedFY);
            if (selectedRow.updated_at) {
                formData.append('last_updated_at', selectedRow.updated_at);
            }

            const response = await api.post('/budgets/po-details/update-actual', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            // Check approval status
            if (response.approval_status === 'PENDING_APPROVAL') {
                showSnackbar('Actual exceeds budget. Sent for admin approval.', 'info');
            } else {
                showSnackbar('Actual value updated successfully!', 'success');
            }

            setEntryDialogOpen(false);
            setSelectedRow(null);
            setNewActual('');
            setRemark('');
            fetchPOData();
        } catch (error) {
            console.error('Update error:', error);
            showSnackbar(error.response?.data?.detail || 'Failed to update actual', 'error');
        } finally {
            setSubmitting(false);
        }
    };

    const handleSubmitPrPo = async () => {
        // Validate PO Date >= PR Date
        if (prDate && poDate) {
            const prDateObj = new Date(prDate);
            const poDateObj = new Date(poDate);
            if (poDateObj < prDateObj) {
                showSnackbar('PO Date cannot be earlier than PR Date', 'error');
                return;
            }
        }

        setSubmitting(true);
        try {
            const formData = new FormData();
            formData.append('uid', selectedRow.uid);
            formData.append('po_entity', selectedRow.po_entity);
            if (prNumber) formData.append('pr_number', prNumber);
            if (prDate) formData.append('pr_date', prDate);
            if (poNumber) formData.append('po_number', poNumber);
            if (poDate) formData.append('po_date', poDate);
            if (selectedRow.updated_at) {
                formData.append('last_updated_at', selectedRow.updated_at);
            }

            const response = await api.post('/budgets/po-details/update-pr-po', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            showSnackbar('PR/PO details updated successfully!', 'success');
            setPrPoDialogOpen(false);
            setSelectedRow(null);
            fetchPOData(); // Refresh to show auto-appended remarks
        } catch (error) {
            console.error('PR/PO Update error:', error);
            showSnackbar(error.response?.data?.detail || 'Failed to update PR/PO details', 'error');
        } finally {
            setSubmitting(false);
        }
    };

    const handleViewHistory = async (recordId) => {
        setHistoryDialogOpen(true);
        setHistoryLoading(true);
        try {
            const res = await api.get(`/budgets/po-details/${recordId}/history`);
            setHistoryData(res || []);
        } catch (e) {
            console.error("Failed to fetch history", e);
            showSnackbar("Failed to fetch remarks history", "error");
        } finally {
            setHistoryLoading(false);
        }
    };

    const showSnackbar = (message, severity = 'success') => {
        setSnackbar({ open: true, message, severity });
    };

    const columns = useMemo(() => [
        {
            field: 'sr_no',
            headerName: 'Sr. No',
            width: 70,
            filterable: false,
            sortable: false,
            renderCell: (params) => params.api.getRowIndexRelativeToVisibleRows(params.id) + 1,
            align: 'center', headerAlign: 'center'
        },
        { field: 'uid', headerName: 'UID', width: 120, align: 'left', headerAlign: 'left' },
        { field: 'vendor', headerName: 'Vendor', width: 150, align: 'left', headerAlign: 'left' },
        { field: 'parent_uid', headerName: 'Parent UID', width: 100, align: 'left', headerAlign: 'left' },
        { field: 'description', headerName: 'Service Description', width: 200, align: 'left', headerAlign: 'left' },
        {
            field: 'service_start_date', headerName: 'Start Date', width: 100,
            valueFormatter: (value) => formatDate(value),
            align: 'center', headerAlign: 'center'
        },
        {
            field: 'service_end_date', headerName: 'End Date', width: 100,
            valueFormatter: (value) => formatDate(value),
            align: 'center', headerAlign: 'center'
        },
        { field: 'renewal_month', headerName: 'Renewal Month', width: 100, align: 'center', headerAlign: 'center' },
        { field: 'budget_head', headerName: 'Budget Head', width: 120, align: 'left', headerAlign: 'left' },
        { field: 'tower', headerName: 'Tower', width: 80, align: 'center', headerAlign: 'center' },
        { field: 'po_entity', headerName: 'PO Entity', width: 150, align: 'left', headerAlign: 'left' },
        { field: 'pr_number', headerName: 'PR Number', width: 120, align: 'left', headerAlign: 'left' },
        {
            field: 'pr_date', headerName: 'PR Date', width: 100,
            valueFormatter: (value) => formatDate(value),
            align: 'center', headerAlign: 'center'
        },
        { field: 'po_number', headerName: 'PO Number', width: 120, align: 'left', headerAlign: 'left' },
        {
            field: 'po_date', headerName: 'PO Date', width: 100,
            valueFormatter: (value) => formatDate(value),
            align: 'center', headerAlign: 'center'
        },
        {
            field: 'budget', headerName: 'Budget (Lacs)', width: 120, type: 'number',
            valueGetter: (params) => (params.value || 0) / 100000,
            valueFormatter: (params) => formatLacs(params.value),
            align: 'right', headerAlign: 'right'
        },
        {
            field: 'actual', headerName: 'Actual (Lacs)', width: 120, type: 'number',
            valueGetter: (params) => (params.value || 0) / 100000,
            valueFormatter: (params) => formatLacs(params.value),
            renderCell: (params) => (
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '100%', justifyContent: 'flex-end' }}>
                    <Typography sx={{ fontSize: '8.5px', fontWeight: params.value > 0 ? 700 : 400 }}>
                        {formatLacs(params.value)}
                    </Typography>
                    {!params.row.has_actual && (
                        <Chip label="Update" size="small" color="warning" sx={{ height: 16, fontSize: '7px', cursor: 'pointer' }} onClick={() => handleUpdateActual(params.row)} />
                    )}
                </Box>
            ),
            align: 'right', headerAlign: 'right'
        },
        {
            field: 'approval_status',
            headerName: 'Status',
            width: 120,
            renderCell: (params) => {
                const status = params.value;
                let color = 'default';
                let label = status;

                if (status === 'APPROVED') color = 'success';
                if (status === 'PENDING_APPROVAL') color = 'warning';
                if (status === 'REJECTED') color = 'error';
                if (status === 'N/A') label = 'No Entry';

                return (
                    <Tooltip title={status === 'REJECTED' ? "Click to see rejection reason" : ""}>
                        <Chip
                            label={label}
                            size="small"
                            color={color}
                            onClick={status === 'REJECTED' ? () => handleViewHistory(params.row.id) : undefined}
                            sx={{
                                fontSize: '7px',
                                height: 20,
                                fontWeight: 700,
                                textTransform: 'uppercase',
                                letterSpacing: '0.05em',
                                cursor: status === 'REJECTED' ? 'pointer' : 'default'
                            }}
                        />
                    </Tooltip>
                );
            },
            align: 'center', headerAlign: 'center'
        },
        { field: 'remarks', headerName: 'Remarks', width: 200, align: 'left', headerAlign: 'left' },
        {
            field: 'actions',
            type: 'actions',
            headerName: 'Actions',
            width: 150,
            getActions: (params) => [
                <GridActionsCellItem
                    icon={<Add />}
                    label="Update Actual"
                    onClick={() => handleUpdateActual(params.row)}
                    showInMenu
                />,
                <GridActionsCellItem
                    icon={<Edit color="primary" />}
                    label="Update PR/PO"
                    onClick={() => handleUpdatePrPo(params.row)}
                    showInMenu
                />,
                <GridActionsCellItem
                    icon={<Timeline color="primary" />}
                    label="View History"
                    onClick={() => handleViewHistory(params.id)}
                    showInMenu
                />
            ]
        }
    ], []);

    return (
        <Box sx={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', backgroundColor: '#fff', overflow: 'hidden' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5, px: 2, pt: 1 }}>
                <Typography sx={{ fontWeight: 800, color: '#1a237e', fontSize: '1rem' }}>
                    PURCHASE ORDER DETAILS
                </Typography>
                <Box sx={{ display: 'flex', gap: 2 }}>
                    <Button
                        variant="contained"
                        size="small"
                        startIcon={<Download />}
                        sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, backgroundColor: '#2e7d32' }}
                    >
                        Export
                    </Button>
                </Box>
            </Box>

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
                        }
                    }}
                />
            </Box>

            {/* Update Actual Dialog */}
            <Dialog open={entryDialogOpen} onClose={() => setEntryDialogOpen(false)} maxWidth="md" fullWidth>
                <DialogTitle>Update Actual</DialogTitle>
                <DialogContent>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
                        {/* Read-Only Context Fields */}
                        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#1a237e', mb: 1 }}>
                            Record Information (Read-Only)
                        </Typography>

                        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                            <TextField
                                label="UID"
                                value={selectedRow?.uid || ''}
                                InputProps={{ readOnly: true }}
                                fullWidth
                                size="small"
                                variant="filled"
                            />
                            <TextField
                                label="PO Entity"
                                value={selectedRow?.po_entity || ''}
                                InputProps={{ readOnly: true }}
                                fullWidth
                                size="small"
                                variant="filled"
                            />
                        </Box>

                        <TextField
                            label="Service Description"
                            value={selectedRow?.description || ''}
                            InputProps={{ readOnly: true }}
                            fullWidth
                            size="small"
                            variant="filled"
                            multiline
                            rows={2}
                        />

                        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                            <TextField
                                label="Budget (Lacs Reference)"
                                value={formatLacs((selectedRow?.budget || 0) / 100000)}
                                InputProps={{ readOnly: true }}
                                fullWidth
                                size="small"
                                variant="filled"
                            />
                            <TextField
                                label="Current Actual (Lacs Reference)"
                                value={formatLacs((selectedRow?.actual || 0) / 100000)}
                                InputProps={{ readOnly: true }}
                                fullWidth
                                size="small"
                                variant="filled"
                            />
                        </Box>

                        {/* Editable Fields */}
                        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#2e7d32', mt: 2, mb: 1 }}>
                            Update Fields (Editable)
                        </Typography>

                        <TextField
                            label="New Actual Amount *"
                            type="number"
                            value={newActual}
                            onChange={(e) => setNewActual(e.target.value)}
                            fullWidth
                            size="small"
                            required
                            helperText="Enter the new actual amount in INR (it will be saved as INR)"
                        />

                        {/* Show Rejection History if any */}
                        {rejectionHistory.length > 0 && (
                            <Box sx={{ mb: 2 }}>
                                <Typography variant="caption" sx={{ color: 'error.main', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 0.5 }}>
                                    <ErrorIcon fontSize="inherit" /> PREVIOUS REJECTION REASONS
                                </Typography>
                                <Box sx={{ mt: 0.5, p: 1, bgcolor: 'error.lighter', borderRadius: 1, border: '1px solid', borderColor: 'error.light' }}>
                                    {rejectionHistory.map((rej, idx) => (
                                        <Typography key={idx} variant="caption" sx={{ display: 'block', color: 'error.dark', fontStyle: 'italic' }}>
                                            • {rej.remark_text} ({formatDate(rej.created_at)})
                                        </Typography>
                                    ))}
                                </Box>
                                <Typography variant="caption" sx={{ display: 'block', mt: 0.5, color: 'text.secondary' }}>
                                    Please address the above remarks in your new submission.
                                </Typography>
                            </Box>
                        )}

                        {/* Show warning if exceeds budget */}
                        {newActual && parseFloat(newActual) > (selectedRow?.budget || 0) && (
                            <Alert severity="warning" variant="outlined" sx={{ borderStyle: 'dashed' }}>
                                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                                    Actual exceeds Budget by {formatLacs((parseFloat(newActual) - (selectedRow?.budget || 0)) / 100000)}
                                </Typography>
                                <Typography variant="caption">
                                    This request will be sent to the Admin queue. <strong>Remarks are mandatory.</strong>
                                </Typography>
                            </Alert>
                        )}

                        <TextField
                            label={parseFloat(newActual) > (selectedRow?.budget || 0) ? "Remarks (MANDATORY)" : "Remarks (Optional)"}
                            multiline
                            rows={3}
                            value={remark}
                            onChange={(e) => setRemark(e.target.value)}
                            fullWidth
                            size="small"
                            required={parseFloat(newActual) > (selectedRow?.budget || 0)}
                            placeholder={parseFloat(newActual) > (selectedRow?.budget || 0)
                                ? "Explain why actual exceeds budget (mandatory)"
                                : "Enter remarks (optional)"}
                            helperText={parseFloat(newActual) > (selectedRow?.budget || 0)
                                ? "Remarks are mandatory when exceeding budget"
                                : "Remarks will be saved in history"}
                        />
                    </Box>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setEntryDialogOpen(false)} disabled={submitting}>Cancel</Button>
                    <Button
                        onClick={handleSubmitEntry}
                        variant="contained"
                        disabled={submitting}
                        startIcon={submitting ? <CircularProgress size={16} /> : null}
                    >
                        {submitting ? 'Submitting...' : 'Submit'}
                    </Button>
                </DialogActions>
            </Dialog>

            {/* PR/PO Update Dialog */}
            <Dialog open={prPoDialogOpen} onClose={() => setPrPoDialogOpen(false)} maxWidth="sm" fullWidth>
                <DialogTitle>Update PR/PO Details</DialogTitle>
                <DialogContent>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#1a237e', mb: 1 }}>
                            UID: {selectedRow?.uid} | PO Entity: {selectedRow?.po_entity}
                        </Typography>

                        <TextField
                            label="PR Number"
                            value={prNumber}
                            onChange={(e) => setPrNumber(e.target.value)}
                            fullWidth
                            size="small"
                        />

                        <TextField
                            label="PR Date"
                            type="date"
                            value={prDate}
                            onChange={(e) => setPrDate(e.target.value)}
                            fullWidth
                            size="small"
                            InputLabelProps={{ shrink: true }}
                        />

                        <TextField
                            label="PO Number"
                            value={poNumber}
                            onChange={(e) => setPoNumber(e.target.value)}
                            fullWidth
                            size="small"
                        />

                        <TextField
                            label="PO Date"
                            type="date"
                            value={poDate}
                            onChange={(e) => setPoDate(e.target.value)}
                            fullWidth
                            size="small"
                            InputLabelProps={{ shrink: true }}
                            helperText="PO Date must be greater than or equal to PR Date"
                        />

                        {prDate && poDate && new Date(poDate) < new Date(prDate) && (
                            <Alert severity="error">
                                PO Date cannot be earlier than PR Date
                            </Alert>
                        )}

                        <Alert severity="info">
                            Updating PR/PO details will auto-append a remark with timestamp.
                        </Alert>
                    </Box>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setPrPoDialogOpen(false)} disabled={submitting}>Cancel</Button>
                    <Button
                        onClick={handleSubmitPrPo}
                        variant="contained"
                        disabled={submitting}
                        startIcon={submitting ? <CircularProgress size={16} /> : null}
                    >
                        {submitting ? 'Updating...' : 'Update'}
                    </Button>
                </DialogActions>
            </Dialog>

            {/* History Dialog */}
            <Dialog open={historyDialogOpen} onClose={() => setHistoryDialogOpen(false)} maxWidth="md" fullWidth>
                <DialogTitle>Remarks History</DialogTitle>
                <DialogContent>
                    {historyLoading ? (
                        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                            <CircularProgress />
                        </Box>
                    ) : historyData.length === 0 ? (
                        <Typography sx={{ p: 2, textAlign: 'center', color: '#666' }}>No history available</Typography>
                    ) : (
                        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
                            {historyData.map((item) => (
                                <Box key={item.id} sx={{ p: 2, border: '1px solid #e0e0e0', borderRadius: 1 }}>
                                    <Typography sx={{ fontSize: '0.875rem', fontWeight: 600, mb: 0.5 }}>
                                        {item.remark_text}
                                    </Typography>
                                    <Typography sx={{ fontSize: '0.75rem', color: '#666' }}>
                                        By: {item.created_by} | {new Date(item.created_at).toLocaleString()}
                                    </Typography>
                                </Box>
                            ))}
                        </Box>
                    )}
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setHistoryDialogOpen(false)}>Close</Button>
                </DialogActions>
            </Dialog>

            <Snackbar open={snackbar.open} autoHideDuration={3000} onClose={() => setSnackbar({ ...snackbar, open: false })}>
                <Alert severity={snackbar.severity} sx={{ width: '100%' }}>{snackbar.message}</Alert>
            </Snackbar>
        </Box>
    );
};

export default PODetails;
