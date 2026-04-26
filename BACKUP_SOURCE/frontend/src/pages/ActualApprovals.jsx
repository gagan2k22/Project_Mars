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
    Box, Typography, Button, Paper, Table, TableBody, TableCell,
    TableContainer, TableHead, TableRow, CircularProgress,
    Chip, Snackbar, Alert, Dialog, DialogTitle, DialogContent,
    DialogActions, TextField, MenuItem, Divider, Tooltip
} from '@mui/material';
import { Refresh, CheckCircle, Cancel } from '@mui/icons-material';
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

const ActualApprovals = () => {
    const { user } = useAuth();
    const [approvals, setApprovals] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedFY, setSelectedFY] = useState(''); // FIXED: Default to ALL (empty string)
    const [fiscalYears, setFiscalYears] = useState(['FY2024', 'FY2025']);
    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });

    // Reject Dialog
    const [rejectDialogOpen, setRejectDialogOpen] = useState(false);
    const [selectedApproval, setSelectedApproval] = useState(null);
    const [rejectionRemarks, setRejectionRemarks] = useState('');
    const [submitting, setSubmitting] = useState(false);

    // History Dialog
    const [historyDialogOpen, setHistoryDialogOpen] = useState(false);
    const [historyData, setHistoryData] = useState([]);
    const [historyLoading, setHistoryLoading] = useState(false);

    useEffect(() => {
        fetchFiscalYears();
    }, []);

    useEffect(() => {
        fetchPendingApprovals();
    }, [selectedFY]);

    const fetchFiscalYears = async () => {
        try {
            const res = await api.get('/budgets/fys');
            if (res && res.length > 0) setFiscalYears(res);
        } catch (e) {
            console.error("Failed to fetch FYs", e);
        }
    };

    const fetchPendingApprovals = async () => {
        setLoading(true);
        try {
            // FIXED: Only add fy parameter if selectedFY is not empty
            const url = selectedFY
                ? `/budgets/po-details/pending-approvals?fy=${selectedFY}`
                : `/budgets/po-details/pending-approvals`; // No FY filter = ALL
            const result = await api.get(url);
            setApprovals(result || []);
        } catch (error) {
            console.error('Fetch error:', error);
            showSnackbar('Failed to fetch pending approvals', 'error');
        } finally {
            setLoading(false);
        }
    };

    const handleApprove = async (approvalId, uid) => {
        if (!window.confirm(`Are you sure you want to APPROVE the actual amount for UID: ${uid}?`)) {
            return;
        }

        setSubmitting(true);
        try {
            await api.post(`/budgets/po-details/approve-actual/${approvalId}`);
            showSnackbar('Actual amount approved successfully!', 'success');
            fetchPendingApprovals(); // Refresh list
        } catch (error) {
            console.error('Approve error:', error);
            showSnackbar(error.response?.data?.detail || 'Failed to approve', 'error');
        } finally {
            setSubmitting(false);
        }
    };

    const handleRejectClick = (approval) => {
        setSelectedApproval(approval);
        setRejectionRemarks('');
        setRejectDialogOpen(true);
    };

    const handleRejectSubmit = async () => {
        if (!rejectionRemarks || rejectionRemarks.trim() === '') {
            showSnackbar('Rejection remarks are mandatory', 'warning');
            return;
        }

        setSubmitting(true);
        try {
            const formData = new FormData();
            formData.append('rejection_remarks', rejectionRemarks);

            await api.post(`/budgets/po-details/reject-actual/${selectedApproval.approval_id}`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            showSnackbar('Actual amount request rejected', 'success');
            setRejectDialogOpen(false);
            setSelectedApproval(null);
            setRejectionRemarks('');
            fetchPendingApprovals(); // Refresh list
        } catch (error) {
            console.error('Reject error:', error);
            showSnackbar(error.response?.data?.detail || 'Failed to reject', 'error');
        } finally {
            setSubmitting(false);
        }
    };

    const handleViewHistory = async (serviceId) => {
        setHistoryDialogOpen(true);
        setHistoryLoading(true);
        try {
            const res = await api.get(`/budgets/po-details/${serviceId}/history`);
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

    return (
        <Box sx={{ width: '100%', minHeight: '100%', display: 'flex', flexDirection: 'column', backgroundColor: '#f8f9fa', p: 3 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
                <Box>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        <Typography variant="h4" sx={{ fontWeight: 800, color: '#1a237e', letterSpacing: '-0.02em' }}>
                            Actual Approvals
                        </Typography>
                        {approvals.length > 0 && (
                            <Chip
                                label={`${approvals.length} Pending`}
                                color="error"
                                size="medium"
                                sx={{
                                    fontWeight: 700,
                                    fontSize: '0.85rem',
                                    animation: approvals.length > 0 ? 'pulse 2s infinite' : 'none',
                                    '@keyframes pulse': {
                                        '0%, 100%': { opacity: 1 },
                                        '50%': { opacity: 0.7 }
                                    }
                                }}
                            />
                        )}
                    </Box>
                    <Typography variant="body2" sx={{ color: '#666', mt: 0.5 }}>
                        Review and manage actual amount requests that exceed budget limits.
                    </Typography>
                </Box>
                <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
                    <TextField
                        select
                        size="small"
                        label="Fiscal Year"
                        value={selectedFY}
                        onChange={(e) => setSelectedFY(e.target.value)}
                        sx={{ minWidth: 120, bgcolor: 'white' }}
                    >
                        <MenuItem value="">All Fiscal Years</MenuItem>
                        {fiscalYears.map((fy) => (
                            <MenuItem key={fy} value={fy}>{fy}</MenuItem>
                        ))}
                    </TextField>
                    <Button
                        variant="contained"
                        size="medium"
                        startIcon={<Refresh />}
                        onClick={fetchPendingApprovals}
                        disabled={loading}
                        sx={{ textTransform: 'none', borderRadius: 2, boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                    >
                        Refresh List
                    </Button>
                </Box>
            </Box>

            {loading ? (
                <Box sx={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '400px', gap: 2 }}>
                    <CircularProgress size={48} />
                    <Typography sx={{ color: '#666', fontWeight: 500 }}>Fetching pending requests...</Typography>
                </Box>
            ) : approvals.length === 0 ? (
                <Paper
                    elevation={0}
                    sx={{
                        display: 'flex',
                        flexDirection: 'column',
                        justifyContent: 'center',
                        alignItems: 'center',
                        height: '400px',
                        borderRadius: 4,
                        border: '2px dashed #e0e0e0',
                        bgcolor: 'transparent'
                    }}
                >
                    <CheckCircle sx={{ fontSize: 80, color: '#4caf50', mb: 2, opacity: 0.5 }} />
                    <Typography variant="h5" sx={{ color: '#333', fontWeight: 700 }}>
                        All Caught Up!
                    </Typography>
                    <Typography variant="body1" sx={{ color: '#666', mt: 1 }}>
                        There are no pending actual amount approvals{selectedFY ? ` for ${selectedFY}` : ' for all fiscal years'}.
                    </Typography>
                </Paper>
            ) : (
                <TableContainer component={Paper} sx={{ borderRadius: 3, boxShadow: '0 8px 24px rgba(0,0,0,0.05)', overflow: 'hidden' }}>
                    <Table size="medium">
                        <TableHead>
                            <TableRow sx={{ backgroundColor: '#1a237e' }}>
                                <TableCell sx={{ fontWeight: 700, color: 'white' }}>UID / Vendor</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white' }}>Description</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white', textAlign: 'right' }}>Budget (Snapshot)</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white', textAlign: 'right' }}>Req. Actual</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white', textAlign: 'right' }}>Variance (Snap)</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white' }}>Remarks</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white' }}>Requested By</TableCell>
                                <TableCell sx={{ fontWeight: 700, color: 'white', textAlign: 'center' }}>Actions</TableCell>
                            </TableRow>
                        </TableHead>
                        <TableBody>
                            {approvals.map((approval) => {
                                // Highlight if created within last 24 hours
                                const isRecent = approval.requested_at &&
                                    (new Date() - new Date(approval.requested_at)) < (24 * 60 * 60 * 1000);

                                // 🔐 SELF-APPROVAL PROTECTION: Check if current user requested this
                                const isSelfApproval = user && approval.requested_by &&
                                    (approval.requested_by.toLowerCase() === user.name?.toLowerCase() ||
                                        approval.requested_by.toLowerCase() === user.email?.toLowerCase() ||
                                        approval.requested_by.toLowerCase() === user.username?.toLowerCase());

                                return (
                                    <TableRow
                                        key={approval.approval_id}
                                        hover
                                        sx={{
                                            '&:last-child td, &:last-child th': { border: 0 },
                                            backgroundColor: isRecent ? '#fff9c4' : 'inherit',
                                            transition: 'background-color 0.3s ease'
                                        }}
                                    >
                                        <TableCell>
                                            <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#1a237e' }}>{approval.uid}</Typography>
                                            <Typography variant="caption" sx={{ color: '#666' }}>{approval.vendor}</Typography>
                                            <Box sx={{ mt: 0.5 }}>
                                                <Chip label={approval.po_entity} size="small" variant="outlined" sx={{ height: 18, fontSize: '0.65rem' }} />
                                                {isRecent && <Chip label="NEW" size="small" color="warning" sx={{ height: 18, fontSize: '0.6rem', ml: 0.5, fontWeight: 700 }} />}
                                                {isSelfApproval && <Chip label="YOUR REQUEST" size="small" color="info" sx={{ height: 18, fontSize: '0.6rem', ml: 0.5, fontWeight: 700 }} />}
                                            </Box>
                                        </TableCell>
                                        <TableCell sx={{ maxWidth: 250 }}>
                                            <Typography variant="body2" sx={{
                                                fontSize: '0.8rem',
                                                display: '-webkit-box',
                                                WebkitLineClamp: 2,
                                                WebkitBoxOrient: 'vertical',
                                                overflow: 'hidden'
                                            }}>
                                                {approval.description}
                                            </Typography>
                                        </TableCell>
                                        <TableCell sx={{ textAlign: 'right', fontWeight: 500 }}>
                                            <Tooltip title={approval.budget_at_request ? `Snapshot at request: ${formatCurrency(approval.budget_at_request)}` : "Current Budget"}>
                                                <Box>
                                                    <Typography variant="body2">{formatCurrency(approval.budget_at_request || approval.budget)}</Typography>
                                                    {approval.budget_at_request && approval.budget_at_request !== approval.budget && (
                                                        <Typography variant="caption" sx={{ color: 'warning.main', display: 'block', fontSize: '0.65rem' }}>
                                                            Changed from {formatCurrency(approval.budget)}
                                                        </Typography>
                                                    )}
                                                </Box>
                                            </Tooltip>
                                        </TableCell>
                                        <TableCell sx={{ textAlign: 'right', fontWeight: 800, color: '#d32f2f' }}>
                                            {formatCurrency(approval.requested_actual)}
                                        </TableCell>
                                        <TableCell sx={{ textAlign: 'right' }}>
                                            <Tooltip title={`Variance at request: ${formatCurrency(approval.variance_at_request || approval.exceeds_by)}`}>
                                                <Chip
                                                    label={formatCurrency(approval.variance_at_request || approval.exceeds_by)}
                                                    size="small"
                                                    color="error"
                                                    sx={{ fontWeight: 700, fontSize: '0.7rem' }}
                                                />
                                            </Tooltip>
                                        </TableCell>
                                        <TableCell sx={{ maxWidth: 200 }}>
                                            <Tooltip title={approval.remarks}>
                                                <Typography variant="body2" sx={{
                                                    fontSize: '0.75rem',
                                                    fontStyle: 'italic',
                                                    overflow: 'hidden',
                                                    textOverflow: 'ellipsis',
                                                    whiteSpace: 'nowrap'
                                                }}>
                                                    "{approval.remarks}"
                                                </Typography>
                                            </Tooltip>
                                            <Button
                                                size="small"
                                                sx={{ fontSize: '10px', textTransform: 'none', mt: 0.5, p: 0 }}
                                                onClick={() => handleViewHistory(approval.service_id)}
                                            >
                                                View History
                                            </Button>
                                        </TableCell>
                                        <TableCell>
                                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                                <Box>
                                                    <Typography variant="body2" sx={{ fontWeight: 600, fontSize: '0.75rem' }}>{approval.requested_by}</Typography>
                                                    <Typography variant="caption" sx={{ color: '#999', display: 'block' }}>
                                                        {new Date(approval.requested_at).toLocaleString('en-IN', {
                                                            day: '2-digit', month: 'short', year: '2-digit', timeZone: 'Asia/Kolkata'
                                                        }).toUpperCase().replace(/ /g, '-')}
                                                    </Typography>
                                                </Box>
                                            </Box>
                                        </TableCell>
                                        <TableCell>
                                            {isSelfApproval ? (
                                                <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.5 }}>
                                                    <Chip
                                                        label="Self-approval not allowed"
                                                        size="small"
                                                        color="warning"
                                                        sx={{ fontSize: '0.65rem', fontWeight: 600 }}
                                                    />
                                                    <Typography variant="caption" sx={{ color: '#999', fontSize: '0.6rem', textAlign: 'center' }}>
                                                        Another admin must approve
                                                    </Typography>
                                                </Box>
                                            ) : (
                                                <Box sx={{ display: 'flex', gap: 1, justifyContent: 'center' }}>
                                                    <Button
                                                        variant="contained"
                                                        size="small"
                                                        color="success"
                                                        startIcon={<CheckCircle />}
                                                        onClick={() => handleApprove(approval.approval_id, approval.uid)}
                                                        disabled={submitting}
                                                        sx={{ borderRadius: 1.5, fontSize: '0.7rem', py: 0.5 }}
                                                    >
                                                        Approve
                                                    </Button>
                                                    <Button
                                                        variant="contained"
                                                        size="small"
                                                        color="error"
                                                        startIcon={<Cancel />}
                                                        onClick={() => handleRejectClick(approval)}
                                                        disabled={submitting}
                                                        sx={{ borderRadius: 1.5, fontSize: '0.7rem', py: 0.5 }}
                                                    >
                                                        Reject
                                                    </Button>
                                                </Box>
                                            )}
                                        </TableCell>
                                    </TableRow>
                                );
                            })}
                        </TableBody>
                    </Table>
                </TableContainer>
            )}

            {/* Reject Dialog */}
            <Dialog
                open={rejectDialogOpen}
                onClose={() => setRejectDialogOpen(false)}
                maxWidth="sm"
                fullWidth
                PaperProps={{ sx: { borderRadius: 3 } }}
            >
                <DialogTitle sx={{ fontWeight: 800, color: '#d32f2f' }}>Reject Actual Amount Request</DialogTitle>
                <DialogContent>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
                        <Alert severity="warning" variant="outlined" sx={{ borderRadius: 2 }}>
                            You are about to reject the actual amount request for <strong>{selectedApproval?.uid}</strong>.
                        </Alert>

                        <Box sx={{ p: 2, backgroundColor: '#f5f5f5', borderRadius: 2, border: '1px solid #e0e0e0' }}>
                            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1 }}>
                                <Typography variant="caption" color="textSecondary">BUDGET</Typography>
                                <Typography variant="caption" color="textSecondary">REQUESTED ACTUAL</Typography>
                                <Typography variant="body1" sx={{ fontWeight: 700 }}>{formatCurrency(selectedApproval?.budget)}</Typography>
                                <Typography variant="body1" sx={{ fontWeight: 700, color: '#d32f2f' }}>{formatCurrency(selectedApproval?.requested_actual)}</Typography>
                            </Box>
                            <Divider sx={{ my: 1.5 }} />
                            <Typography variant="caption" color="textSecondary" sx={{ mb: 0.5, display: 'block' }}>USER REMARKS</Typography>
                            <Typography variant="body2" sx={{ fontStyle: 'italic' }}>"{selectedApproval?.remarks}"</Typography>
                        </Box>

                        <TextField
                            label="Rejection Reason"
                            multiline
                            rows={4}
                            value={rejectionRemarks}
                            onChange={(e) => setRejectionRemarks(e.target.value)}
                            fullWidth
                            required
                            placeholder="Please provide a clear reason why this request is being rejected..."
                            helperText="This reason will be visible to the requester."
                            sx={{ '& .MuiOutlinedInput-root': { borderRadius: 2 } }}
                        />
                    </Box>
                </DialogContent>
                <DialogActions sx={{ p: 3 }}>
                    <Button onClick={() => setRejectDialogOpen(false)} disabled={submitting}>
                        Back
                    </Button>
                    <Button
                        onClick={handleRejectSubmit}
                        variant="contained"
                        color="error"
                        disabled={submitting}
                        startIcon={submitting ? <CircularProgress size={16} /> : <Cancel />}
                        sx={{ borderRadius: 2, px: 3 }}
                    >
                        {submitting ? 'Rejecting...' : 'Confirm Rejection'}
                    </Button>
                </DialogActions>
            </Dialog>

            {/* History Dialog */}
            <Dialog open={historyDialogOpen} onClose={() => setHistoryDialogOpen(false)} maxWidth="md" fullWidth>
                <DialogTitle>Remarks \u0026 Rejection History</DialogTitle>
                <DialogContent>
                    {historyLoading ? (
                        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                            <CircularProgress />
                        </Box>
                    ) : historyData.length === 0 ? (
                        <Typography sx={{ p: 2, textAlign: 'center', color: '#666' }}>No history available</Typography>
                    ) : (
                        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
                            {historyData.map((item) => {
                                const isRejection = item.remark_text?.includes('REJECTED') || item.remark_text?.includes('Rejected');
                                return (
                                    <Box
                                        key={item.id}
                                        sx={{
                                            p: 2,
                                            border: '1px solid',
                                            borderColor: isRejection ? 'error.light' : '#e0e0e0',
                                            borderRadius: 1,
                                            bgcolor: isRejection ? 'rgba(211, 47, 47, 0.04)' : 'transparent'
                                        }}
                                    >
                                        <Typography sx={{ fontSize: '0.875rem', fontWeight: 600, mb: 0.5, color: isRejection ? 'error.dark' : 'inherit' }}>
                                            {item.remark_text}
                                        </Typography>
                                        <Typography sx={{ fontSize: '0.75rem', color: '#666' }}>
                                            By: {item.created_by} | {new Date(item.created_at).toLocaleString('en-IN', {
                                                day: '2-digit', month: 'short', year: '2-digit',
                                                hour: '2-digit', minute: '2-digit', hour12: false,
                                                timeZone: 'Asia/Kolkata'
                                            }).toUpperCase().replace(/(\d+)\s([a-zA-Z]+)\s(\d+),\s(\d+:\d+)/, '$1-$2-$3 $4')}
                                        </Typography>
                                    </Box>
                                );
                            })}
                        </Box>
                    )}
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setHistoryDialogOpen(false)}>Close</Button>
                </DialogActions>
            </Dialog>

            <Snackbar open={snackbar.open} autoHideDuration={4000} onClose={() => setSnackbar({ ...snackbar, open: false })}>
                <Alert severity={snackbar.severity} sx={{ width: '100%', borderRadius: 2, boxShadow: 3 }} variant="filled">
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
};

export default ActualApprovals;
