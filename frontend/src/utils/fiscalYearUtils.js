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

// Utility functions for Fiscal Year and Month handling

/**
 * Get fiscal year months (April to March)
 * @param {number} fiscalYear - e.g., 2026 for FY26
 * @returns {Array} Array of month objects with label and value
 */
export const getFiscalYearMonths = (fiscalYear) => {
    const months = [
        { value: 4, label: 'April', calendarYear: fiscalYear - 1 },
        { value: 5, label: 'May', calendarYear: fiscalYear - 1 },
        { value: 6, label: 'June', calendarYear: fiscalYear - 1 },
        { value: 7, label: 'July', calendarYear: fiscalYear - 1 },
        { value: 8, label: 'August', calendarYear: fiscalYear - 1 },
        { value: 9, label: 'September', calendarYear: fiscalYear - 1 },
        { value: 10, label: 'October', calendarYear: fiscalYear - 1 },
        { value: 11, label: 'November', calendarYear: fiscalYear - 1 },
        { value: 12, label: 'December', calendarYear: fiscalYear - 1 },
        { value: 1, label: 'January', calendarYear: fiscalYear },
        { value: 2, label: 'February', calendarYear: fiscalYear },
        { value: 3, label: 'March', calendarYear: fiscalYear },
    ];

    return months.map((month, index) => ({
        ...month,
        displayLabel: `${month.label} ${month.calendarYear}`,
        fiscalMonth: index + 1, // 1-12 for fiscal year
    }));
};

/**
 * Get all available fiscal years
 * @returns {Array} Array of fiscal year objects
 */
export const getAvailableFiscalYears = () => {
    const currentYear = new Date().getFullYear();
    const startYear = 2024;
    const endYear = currentYear + 2;
    const years = [];
    
    for (let y = startYear; y <= endYear; y++) {
        years.push({
            value: y,
            label: `FY ${y}`,
            range: `Apr ${y-1} - Mar ${y}`
        });
    }
    return years;
};

/**
 * Get month name from month number
 * @param {number} month - Month number (1-12)
 * @returns {string} Month name
 */
export const getMonthName = (month) => {
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return months[month - 1] || '';
};

/**
 * Get fiscal month display (e.g., "April 2025" for FY26 Month 1)
 * @param {number} fiscalYear - Fiscal year
 * @param {number} fiscalMonth - Fiscal month (1-12)
 * @returns {string} Display string
 */
export const getFiscalMonthDisplay = (fiscalYear, fiscalMonth) => {
    const months = getFiscalYearMonths(fiscalYear);
    const month = months[fiscalMonth - 1];
    return month ? month.displayLabel : '';
};

/**
 * Get current fiscal year string (e.g., "FY25")
 */
export const getCurrentFiscalYear = () => {
    const now = new Date();
    const year = now.getFullYear();
    // If we are in April (month 3) or later, we are in the FY that ends next year
    const fyEnd = now.getMonth() >= 3 ? year + 1 : year;
    return `FY${fyEnd}`;
};

/**
 * Extract year number from FY string (e.g., "FY2027" -> 2027)
 * @param {string} fy - FY string
 * @returns {number} Year number
 */
export const getYearFromFY = (fy) => {
    if (!fy) return new Date().getFullYear();
    const match = fy.match(/\d{4}/);
    return match ? parseInt(match[0]) : new Date().getFullYear();
};
