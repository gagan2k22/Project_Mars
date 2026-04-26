/**
 * ⚠️ 🛑 LOCKED FILE - DO NOT EDIT 🛑 ⚠️
 * This file contains stable, verified code for the Budget Tracker UI.
 * Any changes here risk destabilizing the application.
 * Backup timestamp: 2026-01-07
 */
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
import axios from 'axios';
import { useOutletContext } from 'react-router-dom';
import {
    Box, Typography, Button, Snackbar, Alert, IconButton, CircularProgress,
    Dialog, DialogTitle, DialogContent, DialogContentText, DialogActions, TextField,
    Autocomplete, Select, MenuItem, FormControl, InputLabel
} from '@mui/material';
import { DataGrid, GridToolbar, GridActionsCellItem } from '@mui/x-data-grid';
import { UploadFile, Download, Edit, Delete, Timeline, CompareArrows } from '@mui/icons-material';
import { pageContainerStyles, pageHeaderStyles, pageTitleStyles } from '../styles/commonStyles';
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

const BudgetList = () => {
    const { searchQuery, triggerAddEntry, setTriggerAddEntry } = useOutletContext();
    const { user } = useAuth();
    const isAdmin = user?.roles?.includes('Admin') || user?.roles?.includes('ADMIN');
    const isSuperAdmin = user?.roles?.includes('ADMIN') || user?.isSuperAdmin;

    const [rows, setRows] = useState([]);
    const [totalRows, setTotalRows] = useState(0);
    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);

    // Server-side pagination with default pageSize of 100
    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 100 });

    // Server-side filtering to apply filters on entire dataset
    const [filterModel, setFilterModel] = useState({ items: [] });

    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });
    const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
    const [rowToDelete, setRowToDelete] = useState(null);
    const [addDialogOpen, setAddDialogOpen] = useState(false);
    const [newEntry, setNewEntry] = useState({});

    // Master Data Options
    const [budgetHeads, setBudgetHeads] = useState([]);
    const [towers, setTowers] = useState([]);
    const [poEntities, setPoEntities] = useState([]);
    const [allocTypes, setAllocTypes] = useState([]); // Maps to service_type
    const [allocBases, setAllocBases] = useState([]);
    const [currencyRates, setCurrencyRates] = useState({});

    // Multi-Year Management
    const [selectedFY, setSelectedFY] = useState('FY2024');
    const [fiscalYears, setFiscalYears] = useState(['FY2024', 'FY2025']);

    // UID Check Status
    const [uidStatus, setUidStatus] = useState('idle'); // idle, checking, available, taken

    // Comparison Feature
    const [compareOpen, setCompareOpen] = useState(false);
    // Default for Users: Last (FY23) vs Current (FY24)
    const [compareYear1, setCompareYear1] = useState('FY2023');
    const [compareYear2, setCompareYear2] = useState('FY2024');
    const [compareRows, setCompareRows] = useState([]);
    const [compareLoading, setCompareLoading] = useState(false);

    // Staging / Re-upload Flow
    const [stagingBatch, setStagingBatch] = useState(null);
    const [reviewDialogOpen, setReviewDialogOpen] = useState(false);
    const [stagedChanges, setStagedChanges] = useState([]);
    const [stagedLoading, setStagedLoading] = useState(false);

    const [historyDialogOpen, setHistoryDialogOpen] = useState(false);
    const [historyData, setHistoryData] = useState([]);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [currentRecordId, setCurrentRecordId] = useState(null);

    // Debounced UID check
    useEffect(() => {
        const checkUID = async () => {
            const uid = newEntry.uid;
            if (!uid || uid.length < 5 || !addDialogOpen) {
                setUidStatus('idle');
                return;
            }
            setUidStatus('checking');
            try {
                const res = await api.get(`/budgets/tracker/check-uid/${encodeURIComponent(uid)}`);
                setUidStatus(res.exists ? 'taken' : 'available');
            } catch (e) {
                console.error(e);
                setUidStatus('idle');
            }
        };
        const timer = setTimeout(checkUID, 500);
        return () => clearTimeout(timer);
    }, [newEntry.uid, addDialogOpen]);

    const handleCompareClick = async () => {
        setCompareOpen(true);
        // Fetch handled by effect
    };

    const fetchComparison = async () => {
        setCompareLoading(true);
        try {
            const res = await api.get(`/budgets/compare-data?fy1=${compareYear1}&fy2=${compareYear2}`);
            setCompareRows(res || []);
        } catch (e) {
            console.error("Comparison fetch failed", e);
            showSnackbar("Failed to fetch comparison data", "error");
        } finally {
            setCompareLoading(false);
        }
    };

    // Effect to re-fetch comparison if years change while dialog is open or admin status changes
    useEffect(() => {
        if (compareOpen) {
            // If not admin, force comparison years to FY2023 and FY2024
            if (!isAdmin) {
                setCompareYear1('FY2023');
                setCompareYear2('FY2024');
            }
            fetchComparison();
        }
    }, [compareOpen, compareYear1, compareYear2, isAdmin]);

    // Fetch currency rates globally
    useEffect(() => {
        api.get('/master/currencies')
            .then(response => {
                const map = {};
                const rates = Array.isArray(response) ? response : response.data || [];
                rates.forEach(c => map[c.code] = c.rate);
                setCurrencyRates(map);
            })
            .catch(err => console.error("Failed to fetch rates", err));
    }, []);

    // Fetch dynamic FYs
    useEffect(() => {
        api.get('/budgets/fys')
            .then(res => {
                if (res.data && res.data.length > 0) {
                    setFiscalYears(res.data);
                } else if (Array.isArray(res) && res.length > 0) {
                    setFiscalYears(res);
                }
            })
            .catch(err => console.error("Failed to fetch FYs", err));
    }, []);

    // Helper to Convert to INR
    const toINR = (amount, currencyCode) => {
        if (!amount) return 0;
        const rate = currencyRates[currencyCode] || 1;
        return amount * rate;
    };

    // Fetch master data for autocomplete
    useEffect(() => {
        if (addDialogOpen) {
            Promise.all([
                api.get('/master/budget-heads'),
                api.get('/master/towers'),
                api.get('/master/po-entities'),
                api.get('/master/allocation-types'),
                api.get('/master/allocation-bases')
            ]).then(([heads, towersData, pos, types, bases]) => {
                setBudgetHeads(heads.map(i => i.head_name));
                setTowers(towersData.map(i => i.tower_name));
                setPoEntities(pos.map(i => i.entity_name));
                setAllocTypes(types.map(i => i.type_name));
                setAllocBases(bases.map(i => i.basis_name));
            }).catch(err => console.error("Failed to fetch master data", err));
        }
    }, [addDialogOpen]);

    useEffect(() => {
        if (triggerAddEntry) {
            setAddDialogOpen(true);
            setNewEntry({}); // Clear form on new add
            setUidStatus('idle'); // Reset UID status
            setTriggerAddEntry(false); // Reset trigger
        }
    }, [triggerAddEntry, setTriggerAddEntry]);

    useEffect(() => {
        fetchTrackerData();
    }, [searchQuery, selectedFY, paginationModel, filterModel]);

    const fetchTrackerData = async () => {
        setLoading(true);
        try {
            const fyParam = selectedFY;
            const { page, pageSize } = paginationModel;

            // Build query parameters
            let url = `/budgets/tracker?page=${page}&pageSize=${pageSize}&search=${searchQuery}&fy=${fyParam}`;

            // Add filters if present
            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                const filtersJson = JSON.stringify(filterModel);
                url += `&filters=${encodeURIComponent(filtersJson)}`;
            }

            const result = await api.get(url);
            setRows((result.rows || result.data?.rows || []).map((r, index) => ({ ...r, id: r.id || index })));
            setTotalRows(result.totalCount || result.data?.totalCount || 0);
        } catch (error) {
            console.error('Fetch error:', error);
            showSnackbar('Failed to fetch data', 'error');
        } finally {
            setLoading(false);
        }
    };

    const handleExport = async () => {
        try {
            // Build export URL
            let url = `/budgets/export?fy=${selectedFY}&search=${searchQuery}`;

            // Add filters if present
            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                const filtersJson = JSON.stringify(filterModel);
                url += `&filters=${encodeURIComponent(filtersJson)}`;
            }

            console.log('Exporting Budget Tracker with URL:', url);

            // Use direct axios call to get access to headers (bypass api interceptor which swallows headers)
            // We need to manually attach the token
            const token = localStorage.getItem('token');
            const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

            const response = await axios.get(`${baseURL}/api${url}`, {
                responseType: 'blob',
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            // Check content length or size
            if (response.data && response.data.size > 0) {
                // Try to get filename from Content-Disposition header
                const contentDisposition = response.headers['content-disposition'] || response.headers['Content-Disposition'];
                let filename = `budget_tracker_${selectedFY}.xlsx`; // Default fallback

                if (contentDisposition) {
                    const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
                    if (filenameMatch && filenameMatch.length === 2) {
                        filename = filenameMatch[1];
                    }
                } else {
                    // Fallback generator if header is missing
                    const now = new Date();
                    const dateStr = now.toISOString().split('T')[0];
                    const timeStr = now.getHours().toString().padStart(2, '0') + '-' +
                        now.getMinutes().toString().padStart(2, '0');
                    filename = `budget_tracker_${selectedFY}_${dateStr}_${timeStr}.xlsx`;
                }

                // Use response.data directly to preserve MIME type
                const url = window.URL.createObjectURL(response.data);
                const link = document.createElement('a');
                link.href = url;
                link.setAttribute('download', filename);
                document.body.appendChild(link);
                link.click();
                link.remove();
                showSnackbar('Export successful - All rows exported');
            } else {
                throw new Error('Empty response from server');
            }
        } catch (error) {
            console.error('Export failed:', error);
            showSnackbar('Export failed: ' + (error.message || 'Unknown error'), 'error');
        }
    };

    const handleExportComparison = async () => {
        try {
            // Try backend export first
            const response = await api.get(`/budgets/export-comparison?fy1=${compareYear1}&fy2=${compareYear2}`, {
                responseType: 'blob'
            });

            // Check if response is valid
            if (response && response.size > 0) {
                const url = window.URL.createObjectURL(new Blob([response]));
                const link = document.createElement('a');
                link.href = url;
                const now = new Date();
                const dateStr = now.toISOString().split('T')[0];
                const timeStr = now.getHours().toString().padStart(2, '0') + '-' +
                    now.getMinutes().toString().padStart(2, '0');
                link.setAttribute('download', `comparison_${compareYear1}_vs_${compareYear2}_${dateStr}_${timeStr}.xlsx`);
                document.body.appendChild(link);
                link.click();
                link.remove();
                showSnackbar('Comparison Export successful');
            } else {
                throw new Error('Empty response from server');
            }
        } catch (error) {
            console.error('Backend export failed:', error);
            console.log('Attempting client-side export fallback...');

            // Fallback to client-side export using compareRows
            try {
                if (!compareRows || compareRows.length === 0) {
                    showSnackbar('No comparison data available to export', 'warning');
                    return;
                }

                console.log('Exporting', compareRows.length, 'comparison rows');

                // Prepare export data with proper field mapping
                const exportData = compareRows.map(row => ({
                    'UID': row.uid || '',
                    'Vendor': row.vendor || '',
                    'Service Description': row.description || '',
                    'Start Date': row.service_start_date ? formatDate(row.service_start_date) : '',
                    'End Date': row.service_end_date ? formatDate(row.service_end_date) : '',
                    [`${compareYear1} Budget`]: row.budget1 || 0,
                    [`${compareYear1} Actual`]: row.actual1 || 0,
                    [`${compareYear2} Budget`]: row.budget2 || 0,
                    [`${compareYear2} Actual`]: row.actual2 || 0,
                    'Budget Difference': (row.budget2 || 0) - (row.budget1 || 0),
                    'Actual Difference': (row.actual2 || 0) - (row.actual1 || 0)
                }));

                console.log('Export data sample:', exportData[0]);

                // Create Excel file using XLSX library (if available)
                if (typeof XLSX !== 'undefined') {
                    const ws = XLSX.utils.json_to_sheet(exportData);
                    const wb = XLSX.utils.book_new();
                    XLSX.utils.book_append_sheet(wb, ws, 'Comparison');
                    const now = new Date();
                    const dateStr = now.toISOString().split('T')[0];
                    const timeStr = now.getHours().toString().padStart(2, '0') + '-' +
                        now.getMinutes().toString().padStart(2, '0');
                    XLSX.writeFile(wb, `comparison_${compareYear1}_vs_${compareYear2}_${dateStr}_${timeStr}.xlsx`);
                    showSnackbar('Comparison exported successfully (client-side)');
                } else {
                    // Fallback to CSV if XLSX not available
                    const csv = [
                        Object.keys(exportData[0]).join(','),
                        ...exportData.map(row => Object.values(row).join(','))
                    ].join('\n');

                    const blob = new Blob([csv], { type: 'text/csv' });
                    const url = window.URL.createObjectURL(blob);
                    const link = document.createElement('a');
                    link.href = url;
                    const now = new Date();
                    const dateStr = now.toISOString().split('T')[0];
                    link.setAttribute('download', `comparison_${compareYear1}_vs_${compareYear2}_${dateStr}.csv`);
                    document.body.appendChild(link);
                    link.click();
                    link.remove();
                    showSnackbar('Comparison exported as CSV');
                }
            } catch (fallbackError) {
                console.error('Client-side export also failed:', fallbackError);
                showSnackbar('Export failed: ' + fallbackError.message, 'error');
            }
        }
    };

    const showSnackbar = (message, severity = 'success') => {
        setSnackbar({ open: true, message, severity });
    };

    const handleFileUpload = async (event) => {
        const file = event.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);
        formData.append('fy', selectedFY);

        setUploading(true);
        try {
            await api.post('/budgets/xls', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            showSnackbar('Import successful!');
            fetchTrackerData();
        } catch (error) {
            console.error('Upload error:', error);
            showSnackbar('Import failed: ' + (error.message || 'Unknown error'), 'error');
        } finally {
            setUploading(false);
            event.target.value = null;
        }
    };

    const handleReupload = async (event) => {
        const file = event.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);
        formData.append('fy', selectedFY);

        setUploading(true);
        try {
            const res = await api.post('/budgets/upload/compare', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            setStagingBatch(res);
            fetchStagedChanges(res.batch_id);
            setReviewDialogOpen(true);
            showSnackbar('File staged for review. Use the comparison screen to confirm.');
        } catch (error) {
            console.error('Re-upload error:', error);
            showSnackbar('Re-upload failed: ' + (error.message || 'Unknown error'), 'error');
        } finally {
            setUploading(false);
            event.target.value = null;
        }
    };

    const fetchStagedChanges = async (batchId) => {
        setStagedLoading(true);
        try {
            const res = await api.get(`/budgets/upload/comparison/${batchId}`);
            setStagedChanges(res || []);
        } catch (e) {
            showSnackbar('Failed to fetch changes', 'error');
        } finally {
            setStagedLoading(false);
        }
    };

    const handleConfirmStaging = async () => {
        if (!stagingBatch) return;
        setUploading(true);
        try {
            await api.post(`/budgets/upload/confirm/${stagingBatch.batch_id}`);
            showSnackbar('Database updated successfully!');
            setReviewDialogOpen(false);
            setStagingBatch(null);
            fetchTrackerData();
        } catch (error) {
            showSnackbar('Confirmation failed', 'error');
        } finally {
            setUploading(false);
        }
    };

    const handleCancelStaging = async () => {
        if (!stagingBatch) return;
        try {
            await api.post(`/budgets/upload/cancel/${stagingBatch.batch_id}`);
            setReviewDialogOpen(false);
            setStagingBatch(null);
            showSnackbar('Staging discarded');
        } catch (e) {
            showSnackbar('Cancel failed', 'error');
        }
    };

    const handleExportStagedComparison = async () => {
        if (!stagingBatch) return;
        try {
            const response = await api.get(`/budgets/export/comparison/${stagingBatch.batch_id}`, {
                responseType: 'blob'
            });
            const url = window.URL.createObjectURL(new Blob([response]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `comparison_report_${stagingBatch.batch_id}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (e) {
            showSnackbar('Export failed', 'error');
        }
    };

    const handleDeleteRow = (id) => {
        setRowToDelete(id);
        setDeleteDialogOpen(true);
    };

    const confirmDelete = async () => {
        if (!rowToDelete) return;
        try {
            console.log('Deleting row:', rowToDelete);
            const params = isAdmin ? { params: { fy: selectedFY } } : { params: { fy: 'FY2024' } };
            await api.delete(`/budgets/tracker/${rowToDelete}`, params);
            setRows(prev => prev.filter(r => r.id != rowToDelete));
            showSnackbar('Deleted successfully');
            fetchTrackerData();
        } catch (error) {
            console.error('Delete failed:', error);
            const msg = error.message || 'Unknown error';
            showSnackbar('Delete failed: ' + msg, 'error');
        } finally {
            setDeleteDialogOpen(false);
            setRowToDelete(null);
        }
    };

    const handleAddSubmit = async () => {
        if (!newEntry.uid || !newEntry.vendor || !newEntry.description) {
            window.alert('Please update the information to add the budget');
            return;
        }
        if (uidStatus === 'taken' || uidStatus === 'checking') {
            window.alert('Please resolve UID issue before adding.');
            return;
        }

        try {
            const payload = { ...newEntry };
            const params = isAdmin ? { params: { fy: selectedFY } } : { params: { fy: 'FY2024' } };

            const response = await api.post('/budgets/tracker', payload, params);
            setRows([...rows, { ...newEntry, id: response.id, fy_budget: newEntry.budget || 0, fy_actuals: newEntry.actuals || 0 }]);
            fetchTrackerData();
            setAddDialogOpen(false);
            setNewEntry({});
            showSnackbar('Entry created successfully');
        } catch (error) {
            console.error('Create failed:', error);
            const msg = error.message || 'Unknown error';
            showSnackbar('Create failed: ' + msg, 'error');
        }
    };

    const handleViewHistory = async (serviceId) => {
        setCurrentRecordId(serviceId);
        setHistoryDialogOpen(true);
        setHistoryLoading(true);
        try {
            const res = await api.get(`/budgets/tracker/${serviceId}/history`);
            setHistoryData(res || []);
        } catch (e) {
            console.error("Failed to fetch history", e);
            showSnackbar("Failed to fetch remarks history", "error");
        } finally {
            setHistoryLoading(false);
        }
    };

    const handleInputChange = (field, value) => {
        setNewEntry(prev => ({ ...prev, [field]: value }));
    };

    const columns = useMemo(() => [
        {
            field: 'sr_no',
            headerName: 'Sr. No',
            width: 70,
            filterable: false,
            sortable: false,
            renderCell: (params) => params.api.getRowIndexRelativeToVisibleRows(params.id) + 1,
            align: 'center', headerAlign: 'center', pinned: 'left'
        },
        { field: 'uid', headerName: 'UID', width: 100, pinned: 'left', editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'parent_uid', headerName: 'Parent UID', width: 90, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'vendor', headerName: 'Vendor', width: 100, pinned: 'left', editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'description', headerName: 'Service Description', width: 150, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        {
            field: 'service_start_date', headerName: 'Start Date', width: 90,
            valueGetter: (value) => value ? new Date(value) : null,
            valueFormatter: (value) => value ? formatDate(value) : '-',
            editable: isSuperAdmin, align: 'center', headerAlign: 'center'
        },
        {
            field: 'service_end_date', headerName: 'End Date', width: 90,
            valueGetter: (value) => value ? new Date(value) : null,
            valueFormatter: (value) => value ? formatDate(value) : '-',
            editable: isSuperAdmin, align: 'center', headerAlign: 'center'
        },
        {
            field: 'renewal_month', headerName: 'Renewal Month', width: 90,
            valueGetter: (value) => value ? new Date(value) : null,
            valueFormatter: (value) => value ? formatDate(value) : '-',
            editable: isSuperAdmin, align: 'center', headerAlign: 'center'
        },
        { field: 'budget_head', headerName: 'Budget Head', width: 100, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'tower', headerName: 'Tower', width: 70, editable: isSuperAdmin, align: 'center', headerAlign: 'center' },
        { field: 'contract', headerName: 'Contract', width: 80, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'po_entity', headerName: 'PO Entity', width: 150, editable: isSuperAdmin, align: 'center', headerAlign: 'center' },
        { field: 'initiative_type', headerName: 'Initiative Type', width: 100, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'service_type', headerName: 'Service Type', width: 90, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'allocation_basis', headerName: 'Allocation Basis', width: 120, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        { field: 'currency', headerName: 'Cur', width: 60, editable: isSuperAdmin, align: 'center', headerAlign: 'center' },
        {
            field: 'fy_budget', headerName: 'Budget (INR)', width: 110, type: 'number',
            valueGetter: (value, row) => toINR(value, row.currency),
            valueFormatter: (value) => formatCurrency(value),
            editable: isSuperAdmin, align: 'right', headerAlign: 'right'
        },
        {
            field: 'fy_actuals', headerName: 'Actual (INR)', width: 110, type: 'number',
            valueGetter: (value, row) => toINR(value, row.currency),
            valueFormatter: (value) => formatCurrency(value),
            editable: isSuperAdmin, align: 'right', headerAlign: 'right'
        },
        { field: 'remarks', headerName: 'Remarks', width: 120, editable: isSuperAdmin, align: 'left', headerAlign: 'left' },
        {
            field: 'variance', headerName: 'Variance (INR)', width: 110, type: 'number',
            valueGetter: (value, row) => {
                const b = toINR(row.fy_budget, row.currency);
                const a = toINR(row.fy_actuals, row.currency);
                return b - a;
            },
            valueFormatter: (value) => formatCurrency(value),
            cellClassName: (params) => (params.value || 0) < 0 ? 'negative-variance' : 'positive-variance',
            align: 'right', headerAlign: 'right'
        },
        {
            field: 'value_in_lac', headerName: 'Variance in Lac', width: 110, type: 'number',
            valueGetter: (value, row) => {
                const b = toINR(row.fy_budget, row.currency);
                const a = toINR(row.fy_actuals, row.currency);
                const variance = b - a;
                return variance / 100000;
            },
            valueFormatter: (value) => value != null ? `₹${Number(value).toFixed(1)} L` : '-',
            cellClassName: (params) => (params.value || 0) < 0 ? 'negative-variance' : 'positive-variance',
            align: 'right', headerAlign: 'right'
        },
        {
            field: 'actions',
            type: 'actions',
            headerName: 'Actions',
            width: 120,
            getActions: (params) => [
                // Edit (Super Admin Only)
                ...(isSuperAdmin ? [
                    <GridActionsCellItem
                        icon={<Edit />}
                        label="Edit"
                        onClick={() => { }}
                        showInMenu
                    />
                ] : []),
                // Delete and View History (All Admins)
                ...(isAdmin ? [
                    <GridActionsCellItem
                        icon={<Delete />}
                        label="Delete"
                        onClick={() => handleDeleteRow(params.id)}
                        sx={{ color: '#d32f2f' }}
                    />,
                    <GridActionsCellItem
                        icon={<Timeline color="primary" />}
                        label="View History"
                        onClick={() => handleViewHistory(params.id)}
                    />
                ] : [])
            ]
        }
    ], [budgetHeads, towers, poEntities, allocTypes, allocBases, currencyRates, isSuperAdmin]);

    return (
        <Box sx={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', backgroundColor: '#fff', overflow: 'hidden' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5, px: 2, pt: 1 }}>
                <Typography sx={{ fontWeight: 800, color: '#1a237e', fontSize: '1rem' }}>
                    BUDGET TRACKER
                </Typography>
                <Box sx={{ display: 'flex', gap: 2 }}>
                    {isSuperAdmin && (
                        <Button
                            variant="outlined"
                            size="small"
                            startIcon={<CompareArrows />}
                            onClick={handleCompareClick}
                            sx={{ textTransform: 'none' }}
                        >
                            Compare Years
                        </Button>
                    )}
                    {isAdmin && (
                        <FormControl size="small" sx={{ minWidth: 110 }}>
                            <InputLabel>View FY</InputLabel>
                            <Select
                                value={selectedFY}
                                label="View FY"
                                onChange={(e) => setSelectedFY(e.target.value)}
                            >
                                {fiscalYears.map((fy) => (
                                    <MenuItem key={fy} value={fy}>{fy}</MenuItem>
                                ))}
                            </Select>
                        </FormControl>
                    )}
                    <Button
                        variant="contained"
                        size="small"
                        startIcon={<Download />}
                        onClick={handleExport}
                        sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, backgroundColor: '#2e7d32' }}
                    >
                        Export
                    </Button>
                    <Button
                        variant="contained"
                        size="small"
                        component="label"
                        color="primary"
                        startIcon={uploading ? <CircularProgress size={16} color="inherit" /> : <UploadFile />}
                        disabled={uploading}
                        sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5, display: !isSuperAdmin ? 'flex' : 'none' }}
                    >
                        {uploading ? 'Importing...' : 'Import Excel'}
                        <input type="file" hidden accept=".xlsx,.xls" onChange={handleFileUpload} />
                    </Button>
                    {isSuperAdmin && (
                        <Button
                            variant="contained"
                            size="small"
                            component="label"
                            color="error"
                            startIcon={uploading ? <CircularProgress size={16} color="inherit" /> : <UploadFile />}
                            disabled={uploading}
                            sx={{ textTransform: 'none', borderRadius: 1.5, fontSize: '0.75rem', py: 0.5 }}
                        >
                            {uploading ? 'Comparing...' : 'Re-Upload Excel'}
                            <input type="file" hidden accept=".xlsx,.xls" onChange={handleReupload} />
                        </Button>
                    )}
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
                    processRowUpdate={async (newRow, oldRow) => {
                        if (!isSuperAdmin) return oldRow;
                        try {
                            const params = { params: { fy: selectedFY } };
                            // Pass last_updated_at for concurrency check
                            const payload = { ...newRow, last_updated_at: oldRow.updated_at };
                            const updatedRow = await api.put(`/budgets/tracker/${newRow.id}`, payload, params);
                            showSnackbar('Entry updated successfully');
                            await fetchTrackerData();
                            return { ...newRow, ...updatedRow };
                        } catch (error) {
                            const errorMsg = error.response?.data?.detail || error.message || 'Unknown error';
                            showSnackbar('Update failed: ' + errorMsg, 'error');
                            return oldRow;
                        }
                    }}
                    onProcessRowUpdateError={(error) => {
                        console.error('Row update error:', error);
                        showSnackbar('Update error: ' + error.message, 'error');
                    }}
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
                        },
                        '& .negative-variance': { color: '#d32f2f', fontWeight: 700 },
                        '& .positive-variance': { color: '#2e7d32', fontWeight: 700 }
                    }}
                />
            </Box>

            <Snackbar open={snackbar.open} autoHideDuration={3000} onClose={() => setSnackbar({ ...snackbar, open: false })}>
                <Alert severity={snackbar.severity} sx={{ width: '100%' }}>{snackbar.message}</Alert>
            </Snackbar>

            <Dialog open={deleteDialogOpen} onClose={() => setDeleteDialogOpen(false)}>
                <DialogTitle>Confirm Delete</DialogTitle>
                <DialogContent>
                    <DialogContentText>
                        Are you sure you want to delete this record? This action cannot be undone.
                    </DialogContentText>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setDeleteDialogOpen(false)}>Cancel</Button>
                    <Button onClick={confirmDelete} color="error" autoFocus>Delete</Button>
                </DialogActions>
            </Dialog>

            <Dialog open={addDialogOpen} onClose={() => setAddDialogOpen(false)} maxWidth="md" fullWidth>
                <DialogTitle>Add New Budget Entry</DialogTitle>
                <DialogContent>
                    <DialogContentText sx={{ mb: 2 }}>
                        Fill in the details for the new budget line item.
                    </DialogContentText>
                    <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, mt: 1 }}>
                        {['uid', 'parent_uid', 'vendor', 'description', 'budget_head', 'tower', 'contract', 'po_entity', 'allocation_basis', 'initiative_type', 'service_type', 'currency', 'remarks'].map(field => {
                            const dropdownOptions = {
                                budget_head: budgetHeads,
                                tower: towers,
                                po_entity: poEntities,
                                service_type: allocTypes,
                                allocation_basis: allocBases
                            };

                            if (dropdownOptions[field]) {
                                return (
                                    <Autocomplete
                                        key={field}
                                        options={dropdownOptions[field]}
                                        value={newEntry[field] || ''}
                                        onChange={(event, newValue) => handleInputChange(field, newValue)}
                                        renderInput={(params) => (
                                            <TextField
                                                {...params}
                                                label={field.replace(/_/g, ' ').toUpperCase()}
                                                size="small"
                                                fullWidth
                                            />
                                        )}
                                    />
                                );
                            }
                            return (
                                <TextField
                                    key={field}
                                    label={field.replace(/_/g, ' ').toUpperCase()}
                                    value={newEntry[field] || ''}
                                    onChange={(e) => handleInputChange(field, e.target.value)}
                                    size="small"
                                    fullWidth
                                    error={field === 'uid' && uidStatus === 'taken'}
                                    helperText={
                                        field === 'uid' ? (
                                            uidStatus === 'checking' ? 'Checking...' :
                                                uidStatus === 'taken' ? 'UID already exists!' :
                                                    uidStatus === 'available' ? 'UID Available' : ''
                                        ) : ''
                                    }
                                    color={field === 'uid' && uidStatus === 'available' ? 'success' : undefined}
                                />
                            );
                        })}
                        <TextField label="Start Date" type="date" InputLabelProps={{ shrink: true }} value={newEntry.service_start_date || ''} onChange={(e) => handleInputChange('service_start_date', e.target.value)} size="small" />
                        <TextField label="End Date" type="date" InputLabelProps={{ shrink: true }} value={newEntry.service_end_date || ''} onChange={(e) => handleInputChange('service_end_date', e.target.value)} size="small" />
                        <TextField label="Renewal Month" type="date" InputLabelProps={{ shrink: true }} value={newEntry.renewal_month || ''} onChange={(e) => handleInputChange('renewal_month', e.target.value)} size="small" />
                        <TextField label="Budget" type="number" value={newEntry.budget || ''} onChange={(e) => handleInputChange('budget', parseFloat(e.target.value))} size="small" />
                        <TextField label="Actuals" type="number" value={newEntry.actuals || ''} onChange={(e) => handleInputChange('actuals', parseFloat(e.target.value))} size="small" />
                    </Box>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setAddDialogOpen(false)}>Cancel</Button>
                    <Button onClick={handleAddSubmit} variant="contained" disabled={uidStatus === 'taken' || uidStatus === 'checking'}>Add Entry</Button>
                </DialogActions>
            </Dialog>

            <Dialog open={compareOpen} onClose={() => setCompareOpen(false)} maxWidth="xl" fullWidth>
                <DialogTitle>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        Comparison Analysis
                        {isAdmin ? (
                            <>
                                <FormControl size="small" sx={{ width: 120 }}>
                                    <Select value={compareYear1} onChange={(e) => setCompareYear1(e.target.value)}>
                                        {fiscalYears.map(fy => <MenuItem key={fy} value={fy}>{fy}</MenuItem>)}
                                    </Select>
                                </FormControl>
                                <CompareArrows />
                                <FormControl size="small" sx={{ width: 120 }}>
                                    <Select value={compareYear2} onChange={(e) => setCompareYear2(e.target.value)}>
                                        {fiscalYears.map(fy => <MenuItem key={fy} value={fy}>{fy}</MenuItem>)}
                                    </Select>
                                </FormControl>
                            </>
                        ) : (
                            <Typography variant="subtitle1" sx={{ ml: 2, fontWeight: 'bold' }}>
                                {compareYear1} vs {compareYear2}
                            </Typography>
                        )}
                        <Box sx={{ flexGrow: 1 }} />
                        <Button
                            variant="outlined"
                            size="small"
                            startIcon={<Download />}
                            onClick={handleExportComparison}
                            sx={{ textTransform: 'none' }}
                        >
                            Export Comparison
                        </Button>
                    </Box>
                </DialogTitle>
                <DialogContent sx={{ height: '80vh' }}>
                    <DataGrid
                        rows={compareRows}
                        getRowId={(row) => row.uid}
                        loading={compareLoading}
                        density="compact"
                        columns={[
                            { field: 'uid', headerName: 'UID', width: 120 },
                            { field: 'vendor', headerName: 'Vendor', width: 120 },
                            { field: 'description', headerName: 'Service Description', width: 200 },
                            {
                                field: 'service_start_date', headerName: 'Start Date', width: 100,
                                valueFormatter: (v) => formatDate(v)
                            },
                            {
                                field: 'service_end_date', headerName: 'End Date', width: 100,
                                valueFormatter: (v) => formatDate(v)
                            },
                            {
                                field: 'budget1', headerName: `${compareYear1} Budget`, width: 110, type: 'number',
                                valueGetter: (v, r) => toINR(v, r.currency), valueFormatter: (v) => formatCurrency(v)
                            },
                            {
                                field: 'actual1', headerName: `${compareYear1} Actual`, width: 110, type: 'number',
                                valueGetter: (v, r) => toINR(v, r.currency), valueFormatter: (v) => formatCurrency(v)
                            },
                            {
                                field: 'budget2', headerName: `${compareYear2} Budget`, width: 110, type: 'number',
                                valueGetter: (v, r) => toINR(v, r.currency), valueFormatter: (v) => formatCurrency(v)
                            },
                            {
                                field: 'actual2', headerName: `${compareYear2} Actual`, width: 110, type: 'number',
                                valueGetter: (v, r) => toINR(v, r.currency), valueFormatter: (v) => formatCurrency(v)
                            },
                            {
                                field: 'diff_budget', headerName: 'Budget Diff', width: 110, type: 'number',
                                valueGetter: (v, r) => toINR(r.budget2 - r.budget1, r.currency),
                                valueFormatter: (v) => formatCurrency(v),
                                cellClassName: (params) => params.value > 0 ? 'negative-variance' : 'positive-variance'
                            }
                        ]}
                    />
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setCompareOpen(false)}>Close</Button>
                </DialogActions>
            </Dialog>

            {/* Admin Re-upload Review Dialog */}
            <Dialog open={reviewDialogOpen} onClose={() => { }} maxWidth="lg" fullWidth>
                <DialogTitle sx={{ backgroundColor: '#f8f9fa', borderBottom: '1px solid #dee2e6' }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="h6" sx={{ fontWeight: 'bold', color: '#dc3545' }}>
                            Data Comparison & Review - {stagingBatch?.filename} ({stagingBatch?.fy})
                        </Typography>
                        <Button
                            variant="outlined"
                            size="small"
                            startIcon={<Download />}
                            onClick={handleExportStagedComparison}
                        >
                            Export Review
                        </Button>
                    </Box>
                </DialogTitle>
                <DialogContent>
                    {/* Summary Cards */}
                    <Box sx={{ display: 'flex', gap: 3, my: 3, justifyContent: 'center' }}>
                        {[
                            { label: 'New', count: stagingBatch?.summary?.new, color: '#28a745' },
                            { label: 'Modified', count: stagingBatch?.summary?.modified, color: '#ffc107' },
                            { label: 'Deleted', count: stagingBatch?.summary?.deleted, color: '#dc3545' },
                            { label: 'Unchanged', count: stagingBatch?.summary?.unchanged, color: '#6c757d' }
                        ].map(card => (
                            <Box key={card.label} sx={{
                                textAlign: 'center', p: 2, minWidth: 120,
                                borderRadius: 2, border: `1px solid ${card.color}`,
                                backgroundColor: `${card.color}08`
                            }}>
                                <Typography variant="h4" sx={{ color: card.color, fontWeight: 'bold' }}>
                                    {card.count || 0}
                                </Typography>
                                <Typography variant="caption" sx={{ fontWeight: 'bold', textTransform: 'uppercase' }}>
                                    {card.label} Records
                                </Typography>
                            </Box>
                        ))}
                    </Box>

                    {/* Detailed Diff Table */}
                    <Box sx={{ height: 400 }}>
                        <DataGrid
                            rows={stagedChanges}
                            getRowId={(row) => row.uid}
                            loading={stagedLoading}
                            density="compact"
                            columns={[
                                { field: 'uid', headerName: 'UID', width: 120 },
                                {
                                    field: 'type', headerName: 'Status', width: 100,
                                    renderCell: (params) => (
                                        <Box sx={{
                                            px: 1, borderRadius: 1, fontSize: '0.7rem', fontWeight: 'bold',
                                            backgroundColor:
                                                params.value === 'NEW' ? '#28a74522' :
                                                    params.value === 'MODIFIED' ? '#ffc10722' :
                                                        params.value === 'DELETED' ? '#dc354522' : '#f8f9fa',
                                            color:
                                                params.value === 'NEW' ? '#28a745' :
                                                    params.value === 'MODIFIED' ? '#856404' :
                                                        params.value === 'DELETED' ? '#dc3545' : '#6c757d'
                                        }}>
                                            {params.value}
                                        </Box>
                                    )
                                },
                                { field: 'fields', headerName: 'Changed Fields', width: 200, valueGetter: (v) => v?.join(', ') || '-' },
                                {
                                    field: 'diff', headerName: 'Details', flex: 1,
                                    renderCell: (params) => {
                                        if (params.row.type === 'UNCHANGED') return '-';
                                        if (params.row.type === 'DELETED') return 'Missing in Excel';
                                        if (params.row.type === 'NEW') return 'New record to be inserted';
                                        return (
                                            <Box sx={{ fontSize: '0.75rem', py: 0.5 }}>
                                                {Object.entries(params.value).map(([f, vals]) => (
                                                    <Box key={f}>
                                                        <strong>{f}:</strong> <span style={{ color: '#dc3545' }}>{vals.old}</span> → <span style={{ color: '#28a745' }}>{vals.new}</span>
                                                    </Box>
                                                ))}
                                            </Box>
                                        );
                                    }
                                }
                            ]}
                        />
                    </Box>
                </DialogContent>
                <DialogActions sx={{ p: 3, borderTop: '1px solid #dee2e6' }}>
                    <Button onClick={handleCancelStaging} color="inherit">
                        Discard Changes
                    </Button>
                    <Box sx={{ flexGrow: 1 }} />
                    <Button
                        onClick={handleConfirmStaging}
                        variant="contained"
                        color="error"
                        disabled={uploading}
                        startIcon={uploading && <CircularProgress size={20} />}
                    >
                        Confirm & Update Database
                    </Button>
                </DialogActions>
            </Dialog>

            <Dialog open={historyDialogOpen} onClose={() => setHistoryDialogOpen(false)} maxWidth="sm" fullWidth>
                <DialogTitle sx={{ borderBottom: '1px solid #eee', pb: 1, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Typography variant="h6">Remarks History</Typography>
                    <Typography variant="caption" sx={{ color: 'text.secondary' }}>ID: {currentRecordId}</Typography>
                </DialogTitle>
                <DialogContent sx={{ mt: 2, minHeight: 300 }}>
                    {historyLoading ? (
                        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}><CircularProgress /></Box>
                    ) : historyData.length === 0 ? (
                        <Typography sx={{ textAlign: 'center', p: 4, color: 'text.secondary' }}>No remarks history found for this record.</Typography>
                    ) : (
                        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                            {historyData.map((item) => (
                                <Box key={item.id} sx={{ p: 2, borderRadius: 1, backgroundColor: '#f8f9fa', borderLeft: '4px solid #1a237e' }}>
                                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                                        <Typography sx={{ fontWeight: 'bold', color: '#1a237e', fontSize: '0.85rem' }}>
                                            {item.created_by}
                                        </Typography>
                                        <Typography sx={{ fontSize: '0.75rem', color: 'text.secondary' }}>
                                            {new Date(item.created_at).toLocaleString('en-IN', {
                                                day: '2-digit', month: 'short', year: '2-digit',
                                                hour: '2-digit', minute: '2-digit', hour12: false,
                                                timeZone: 'Asia/Kolkata'
                                            }).toUpperCase().replace(/(\d+)\s([a-zA-Z]+)\s(\d+),\s(\d+:\d+)/, '$1-$2-$3 $4')}
                                        </Typography>
                                    </Box>
                                    <Typography sx={{ fontSize: '0.85rem', whiteSpace: 'pre-wrap' }}>
                                        {item.remark_text}
                                    </Typography>
                                </Box>
                            ))}
                        </Box>
                    )}
                </DialogContent>
                <DialogActions sx={{ borderTop: '1px solid #eee' }}>
                    <Button onClick={() => setHistoryDialogOpen(false)}>Close</Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default BudgetList;
