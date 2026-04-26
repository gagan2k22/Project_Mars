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
 * GAP 8 FIX (Part 2): Budget Actions Hook
 * 
 * Extracted from BudgetList.jsx to improve maintainability.
 * Handles all user actions: export, upload, delete, etc.
 * 
 * NO UI CHANGES - Pure refactoring for code quality
 */

import { useState } from 'react';
import api from '../utils/api';

export const useBudgetActions = (selectedFY, fetchTrackerData) => {
    const [uploading, setUploading] = useState(false);
    const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' });

    const showSnackbar = (message, severity = 'success') => {
        setSnackbar({ open: true, message, severity });
    };

    const handleExport = async (filterModel, searchQuery) => {
        try {
            let url = `/budgets/export?fy=${selectedFY}&search=${searchQuery}`;

            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                const filtersJson = JSON.stringify(filterModel);
                url += `&filters=${encodeURIComponent(filtersJson)}`;
            }

            const response = await api.get(url, { responseType: 'blob' });

            if (response && response.size > 0) {
                const url = window.URL.createObjectURL(new Blob([response]));
                const link = document.createElement('a');
                link.href = url;

                const now = new Date();
                const dateStr = now.toISOString().split('T')[0];
                const timeStr = now.getHours().toString().padStart(2, '0') + '-' +
                    now.getMinutes().toString().padStart(2, '0');
                link.setAttribute('download', `budget_tracker_${selectedFY}_${dateStr}_${timeStr}.xlsx`);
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
            showSnackbar('Import successful');
            fetchTrackerData();
        } catch (error) {
            const errorMsg = error.response?.data?.detail || error.message || 'Import failed';
            showSnackbar(`Import failed: ${errorMsg}`, 'error');
        } finally {
            setUploading(false);
            event.target.value = null;
        }
    };

    const handleDeleteRow = async (rowId) => {
        if (!window.confirm('Are you sure you want to delete this record?')) return;

        try {
            await api.delete(`/budgets/tracker/${rowId}?fy=${selectedFY}`);
            showSnackbar('Record deleted successfully');
            fetchTrackerData();
        } catch (error) {
            const errorMsg = error.response?.data?.detail || error.message || 'Delete failed';
            showSnackbar(`Delete failed: ${errorMsg}`, 'error');
        }
    };

    return {
        uploading,
        snackbar,
        setSnackbar,
        showSnackbar,
        handleExport,
        handleFileUpload,
        handleDeleteRow
    };
};

export default useBudgetActions;
