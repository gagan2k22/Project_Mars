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
 * GAP 8 FIX: Budget Data Management Hook
 * 
 * Extracted from BudgetList.jsx to improve maintainability.
 * Handles all data fetching, state management, and API interactions.
 * 
 * NO UI CHANGES - Pure refactoring for code quality
 */

import { useState, useEffect, useCallback } from 'react';
import api from '../utils/api';

export const useBudgetData = (selectedFY, searchQuery, paginationModel, filterModel) => {
    const [rows, setRows] = useState([]);
    const [totalRows, setTotalRows] = useState(0);
    const [loading, setLoading] = useState(true);
    const [currencyRates, setCurrencyRates] = useState({});
    const [fiscalYears, setFiscalYears] = useState(['FY2024', 'FY2025']);

    // Fetch currency rates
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

    // Fetch fiscal years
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

    // Fetch tracker data
    const fetchTrackerData = useCallback(async () => {
        setLoading(true);
        try {
            const fyParam = selectedFY;
            const { page, pageSize } = paginationModel;

            let url = `/budgets/tracker?page=${page}&pageSize=${pageSize}&search=${searchQuery}&fy=${fyParam}`;

            if (filterModel && filterModel.items && filterModel.items.length > 0) {
                const filtersJson = JSON.stringify(filterModel);
                url += `&filters=${encodeURIComponent(filtersJson)}`;
            }

            const result = await api.get(url);
            setRows((result.rows || result.data?.rows || []).map((r, index) => ({ ...r, id: r.id || index })));
            setTotalRows(result.totalCount || result.data?.totalCount || 0);
        } catch (error) {
            console.error('Fetch error:', error);
        } finally {
            setLoading(false);
        }
    }, [selectedFY, searchQuery, paginationModel, filterModel]);

    useEffect(() => {
        fetchTrackerData();
    }, [fetchTrackerData]);

    return {
        rows,
        setRows,
        totalRows,
        loading,
        currencyRates,
        fiscalYears,
        fetchTrackerData
    };
};

export default useBudgetData;
