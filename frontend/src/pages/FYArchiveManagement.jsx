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

/**
 * GAP 11 FIX: FY Archive Management UI
 * 
 * Provides comprehensive UI for:
 * - Viewing archived fiscal years
 * - Archiving and locking FYs
 * - Emergency unlocking with mandatory reasons
 * - Visual indicators for locked status
 */

import React, { useState, useEffect } from 'react';
import {
    Box, Typography, Button, Paper, Table, TableBody, TableCell, TableContainer,
    TableHead, TableRow, Chip, Dialog, DialogTitle, DialogContent, DialogActions,
    TextField, Alert, Snackbar, CircularProgress, IconButton, Tooltip
} from '@mui/material';
import {
    Lock, LockOpen, Archive, Warning, Info, History
} from '@mui/icons-material';
import { pageContainerStyles, pageHeaderStyles, pageTitleStyles } from '../styles/commonStyles';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';

const FYArchiveManagement = () => {
    const { user } = useAuth();
    const isSuperAdmin = user?.roles?.includes('ADMIN');

    const [archives, setArchives] = useState([]);
    const [loading, setLoading] = useState(true);
    const [archiveDialogOpen, setArchiveDialogOpen] = useState(false);
    const [unlockDialogOpen, setUnlockDialogOpen] = useState(false);
    const [selectedFY, setSelectedFY] = useState('');
    const [archiveRemarks, setArchiveRemarks] = useState('');
    const [unlockReason, setUnlockReason] = useState('');
    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });
    const [fiscalYears, setFiscalYears] = useState([]);

    useEffect(() => {
        if (isSuperAdmin) {
            fetchArchives();
            fetchFiscalYears();
        }
    }, [isSuperAdmin]);

    const fetchArchives = async () => {
        setLoading(true);
        try {
            const result = await api.get('/admin/archives');
            setArchives(result || []);
        } catch (error) {
            console.error('Failed to fetch archives:', error);
            showSnackbar('Failed to fetch archived fiscal years', 'error');
        } finally {
            setLoading(false);
        }
    };

    const fetchFiscalYears = async () => {
        try {
            const result = await api.get('/budgets/fys');
            setFiscalYears(result.data || result || []);
        } catch (error) {
            console.error('Failed to fetch fiscal years:', error);
        }
    };

    const handleArchiveFY = async () => {
        if (!selectedFY || !archiveRemarks.trim()) {
            showSnackbar('Please select a fiscal year and provide remarks', 'warning');
            return;
        }

        try {
            const formData = new FormData();
            formData.append('remarks', archiveRemarks);

            await api.post(`/admin/archive-fy/${selectedFY}`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            showSnackbar(`Fiscal year ${selectedFY} archived and locked successfully`, 'success');
            setArchiveDialogOpen(false);
            setSelectedFY('');
            setArchiveRemarks('');
            fetchArchives();
        } catch (error) {
            const errorMsg = error.response?.data?.detail || error.message || 'Archive failed';
            showSnackbar(`Archive failed: ${errorMsg}`, 'error');
        }
    };

    const handleUnlockFY = async () => {
        if (!selectedFY || !unlockReason.trim()) {
            showSnackbar('Please provide a detailed reason for emergency unlock', 'warning');
            return;
        }

        if (unlockReason.length < 20) {
            showSnackbar('Unlock reason must be at least 20 characters', 'warning');
            return;
        }

        try {
            const formData = new FormData();
            formData.append('unlock_reason', unlockReason);

            await api.post(`/admin/unlock-fy/${selectedFY}`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            showSnackbar(`Emergency unlock successful for ${selectedFY}`, 'success');
            setUnlockDialogOpen(false);
            setSelectedFY('');
            setUnlockReason('');
            fetchArchives();
        } catch (error) {
            const errorMsg = error.response?.data?.detail || error.message || 'Unlock failed';
            showSnackbar(`Unlock failed: ${errorMsg}`, 'error');
        }
    };

    const showSnackbar = (message, severity = 'success') => {
        setSnackbar({ open: true, message, severity });
    };

    const formatDate = (dateString) => {
        if (!dateString) return '-';
        try {
            const date = new Date(dateString);
            if (isNaN(date.getTime())) return '-';
            const day = date.toLocaleString('en-IN', { day: '2-digit', timeZone: 'Asia/Kolkata' });
            const month = date.toLocaleString('en-IN', { month: 'short', timeZone: 'Asia/Kolkata' }).toUpperCase();
            const year = date.toLocaleString('en-IN', { year: '2-digit', timeZone: 'Asia/Kolkata' });
            const time = date.toLocaleString('en-IN', {
                hour: '2-digit',
                minute: '2-digit',
                hour12: false,
                timeZone: 'Asia/Kolkata'
            });
            return `${day}-${month}-${year} ${time}`;
        } catch (e) {
            return '-';
        }
    };

    if (!isSuperAdmin) {
        return (
            <Box sx={pageContainerStyles}>
                <Alert severity="error">
                    Access Denied: Only Super Admins can manage fiscal year archives.
                </Alert>
            </Box>
        );
    }

    return (
        <Box sx={pageContainerStyles}>
            <Box sx={pageHeaderStyles}>
                <Box>
                    <Typography sx={pageTitleStyles}>Fiscal Year Archive Management</Typography>
                    <Typography variant="body2" color="text.secondary">
                        Archive, lock, and manage fiscal years for compliance and data protection
                    </Typography>
                </Box>
                <Button
                    variant="contained"
                    startIcon={<Archive />}
                    onClick={() => setArchiveDialogOpen(true)}
                    sx={{ textTransform: 'none' }}
                >
                    Archive New FY
                </Button>
            </Box>

            {/* Information Alert */}
            <Alert severity="info" icon={<Info />} sx={{ mb: 3 }}>
                <Typography variant="body2" fontWeight={600}>
                    Fiscal Year Archival Policy
                </Typography>
                <Typography variant="caption" display="block" sx={{ mt: 0.5 }}>
                    • Archived FYs are <strong>locked</strong> and cannot be modified<br />
                    • Database-level triggers enforce lock protection<br />
                    • Emergency unlock requires detailed justification<br />
                    • All actions are logged for audit compliance
                </Typography>
            </Alert>

            {/* Archives Table */}
            {loading ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
                    <CircularProgress />
                </Box>
            ) : (
                <TableContainer component={Paper} elevation={0} sx={{ border: '1px solid #e0e0e0' }}>
                    <Table>
                        <TableHead sx={{ bgcolor: '#f5f5f5' }}>
                            <TableRow>
                                <TableCell><strong>Fiscal Year</strong></TableCell>
                                <TableCell><strong>Status</strong></TableCell>
                                <TableCell><strong>Archived By</strong></TableCell>
                                <TableCell><strong>Archived At</strong></TableCell>
                                <TableCell><strong>Remarks</strong></TableCell>
                                <TableCell><strong>Unlock Info</strong></TableCell>
                                <TableCell align="center"><strong>Actions</strong></TableCell>
                            </TableRow>
                        </TableHead>
                        <TableBody>
                            {archives.length === 0 ? (
                                <TableRow>
                                    <TableCell colSpan={7} align="center" sx={{ py: 4 }}>
                                        <Typography color="text.secondary">
                                            No archived fiscal years found
                                        </Typography>
                                    </TableCell>
                                </TableRow>
                            ) : (
                                archives.map((archive) => (
                                    <TableRow key={archive.id} hover>
                                        <TableCell>
                                            <Typography fontWeight={600}>{archive.fy}</Typography>
                                        </TableCell>
                                        <TableCell>
                                            {archive.is_locked ? (
                                                <Chip
                                                    icon={<Lock />}
                                                    label="LOCKED"
                                                    color="error"
                                                    size="small"
                                                />
                                            ) : (
                                                <Chip
                                                    icon={<LockOpen />}
                                                    label="UNLOCKED"
                                                    color="warning"
                                                    size="small"
                                                />
                                            )}
                                        </TableCell>
                                        <TableCell>{archive.archived_by_name || `User #${archive.archived_by}`}</TableCell>
                                        <TableCell>{formatDate(archive.archived_at)}</TableCell>
                                        <TableCell>
                                            <Tooltip title={archive.remarks || 'No remarks'}>
                                                <Typography variant="body2" noWrap sx={{ maxWidth: 200 }}>
                                                    {archive.remarks || '-'}
                                                </Typography>
                                            </Tooltip>
                                        </TableCell>
                                        <TableCell>
                                            {archive.unlocked_at ? (
                                                <Box>
                                                    <Typography variant="caption" display="block">
                                                        <strong>Unlocked:</strong> {formatDate(archive.unlocked_at)}
                                                    </Typography>
                                                    <Typography variant="caption" display="block" color="text.secondary">
                                                        <strong>By:</strong> {archive.unlocked_by_name || `User #${archive.unlocked_by}`}
                                                    </Typography>
                                                    <Tooltip title={archive.unlock_reason || 'No reason'}>
                                                        <Typography variant="caption" display="block" noWrap sx={{ maxWidth: 150 }}>
                                                            <strong>Reason:</strong> {archive.unlock_reason || '-'}
                                                        </Typography>
                                                    </Tooltip>
                                                </Box>
                                            ) : (
                                                <Typography variant="caption" color="text.secondary">
                                                    Never unlocked
                                                </Typography>
                                            )}
                                        </TableCell>
                                        <TableCell align="center">
                                            {archive.is_locked && (
                                                <Tooltip title="Emergency Unlock">
                                                    <IconButton
                                                        size="small"
                                                        color="warning"
                                                        onClick={() => {
                                                            setSelectedFY(archive.fy);
                                                            setUnlockDialogOpen(true);
                                                        }}
                                                    >
                                                        <Warning />
                                                    </IconButton>
                                                </Tooltip>
                                            )}
                                        </TableCell>
                                    </TableRow>
                                ))
                            )}
                        </TableBody>
                    </Table>
                </TableContainer>
            )}

            {/* Archive Dialog */}
            <Dialog open={archiveDialogOpen} onClose={() => setArchiveDialogOpen(false)} maxWidth="sm" fullWidth>
                <DialogTitle>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Archive color="primary" />
                        Archive & Lock Fiscal Year
                    </Box>
                </DialogTitle>
                <DialogContent dividers>
                    <Alert severity="warning" sx={{ mb: 2 }}>
                        <strong>Warning:</strong> Archiving will <strong>lock</strong> the fiscal year and prevent all modifications.
                        This action is logged and requires emergency unlock to reverse.
                    </Alert>
                    <TextField
                        select
                        fullWidth
                        label="Select Fiscal Year"
                        value={selectedFY}
                        onChange={(e) => setSelectedFY(e.target.value)}
                        SelectProps={{ native: true }}
                        sx={{ mb: 2 }}
                    >
                        <option value="">-- Select FY --</option>
                        {fiscalYears.map((fy) => (
                            <option key={fy} value={fy}>{fy}</option>
                        ))}
                    </TextField>
                    <TextField
                        fullWidth
                        multiline
                        rows={4}
                        label="Archive Remarks (Mandatory)"
                        placeholder="Provide detailed reason for archiving this fiscal year..."
                        value={archiveRemarks}
                        onChange={(e) => setArchiveRemarks(e.target.value)}
                        required
                        helperText="Explain why this FY is being archived (e.g., 'End of fiscal year, all transactions finalized')"
                    />
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setArchiveDialogOpen(false)}>Cancel</Button>
                    <Button
                        variant="contained"
                        color="error"
                        onClick={handleArchiveFY}
                        disabled={!selectedFY || !archiveRemarks.trim()}
                        startIcon={<Lock />}
                    >
                        Archive & Lock
                    </Button>
                </DialogActions>
            </Dialog>

            {/* Unlock Dialog */}
            <Dialog open={unlockDialogOpen} onClose={() => setUnlockDialogOpen(false)} maxWidth="sm" fullWidth>
                <DialogTitle>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Warning color="warning" />
                        Emergency Unlock: {selectedFY}
                    </Box>
                </DialogTitle>
                <DialogContent dividers>
                    <Alert severity="error" sx={{ mb: 2 }}>
                        <strong>EMERGENCY ACTION:</strong> Unlocking an archived fiscal year should only be done in exceptional circumstances.
                        This action is logged and audited. Provide a detailed justification.
                    </Alert>
                    <TextField
                        fullWidth
                        multiline
                        rows={5}
                        label="Unlock Reason (Mandatory - Min 20 characters)"
                        placeholder="Provide detailed justification for emergency unlock..."
                        value={unlockReason}
                        onChange={(e) => setUnlockReason(e.target.value)}
                        required
                        error={unlockReason.length > 0 && unlockReason.length < 20}
                        helperText={
                            unlockReason.length > 0 && unlockReason.length < 20
                                ? `${20 - unlockReason.length} more characters required`
                                : 'Explain the emergency situation requiring unlock'
                        }
                    />
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setUnlockDialogOpen(false)}>Cancel</Button>
                    <Button
                        variant="contained"
                        color="warning"
                        onClick={handleUnlockFY}
                        disabled={!unlockReason.trim() || unlockReason.length < 20}
                        startIcon={<LockOpen />}
                    >
                        Emergency Unlock
                    </Button>
                </DialogActions>
            </Dialog>

            {/* Snackbar */}
            <Snackbar
                open={snackbar.open}
                autoHideDuration={6000}
                onClose={() => setSnackbar({ ...snackbar, open: false })}
                anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
            >
                <Alert severity={snackbar.severity} onClose={() => setSnackbar({ ...snackbar, open: false })}>
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
};

export default FYArchiveManagement;
