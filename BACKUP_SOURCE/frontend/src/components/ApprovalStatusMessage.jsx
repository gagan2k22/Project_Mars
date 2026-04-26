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
 * GAP 12 FIX: Enhanced Approval UX Component
 * 
 * Provides clear, informative approval status messages with detailed context.
 * Shows budget, actual, variance, and threshold information to users.
 * 
 * NO BUSINESS LOGIC CHANGES - Pure UX enhancement
 */

import React from 'react';
import { Alert, Box, Typography, Chip, Divider } from '@mui/material';
import { Info, Warning, CheckCircle, Error as ErrorIcon } from '@mui/icons-material';

export const ApprovalStatusMessage = ({ 
    status, 
    budget, 
    actual, 
    variance, 
    threshold,
    approver,
    remarks 
}) => {
    const formatCurrency = (amount) => {
        if (amount === undefined || amount === null) return '-';
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR',
            maximumFractionDigits: 0
        }).format(amount);
    };

    const getStatusConfig = () => {
        switch (status) {
            case 'PENDING_APPROVAL':
                return {
                    severity: 'warning',
                    icon: <Warning />,
                    title: 'Approval Required',
                    color: '#ff9800'
                };
            case 'APPROVED':
                return {
                    severity: 'success',
                    icon: <CheckCircle />,
                    title: 'Approved',
                    color: '#4caf50'
                };
            case 'REJECTED':
                return {
                    severity: 'error',
                    icon: <ErrorIcon />,
                    title: 'Rejected',
                    color: '#f44336'
                };
            default:
                return {
                    severity: 'info',
                    icon: <Info />,
                    title: 'Information',
                    color: '#2196f3'
                };
        }
    };

    const config = getStatusConfig();
    const exceedsBy = actual - budget;
    const exceedsPercent = budget > 0 ? ((exceedsBy / budget) * 100).toFixed(1) : 0;

    return (
        <Alert 
            severity={config.severity} 
            icon={config.icon}
            sx={{ 
                mb: 2,
                '& .MuiAlert-message': { width: '100%' }
            }}
        >
            <Box>
                <Typography variant="h6" sx={{ mb: 1, fontWeight: 600 }}>
                    {config.title}
                </Typography>

                {/* Financial Details */}
                <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, mb: 2 }}>
                    <Box>
                        <Typography variant="caption" color="text.secondary" display="block">
                            Budget Allocated
                        </Typography>
                        <Typography variant="body1" fontWeight={600}>
                            {formatCurrency(budget)}
                        </Typography>
                    </Box>
                    <Box>
                        <Typography variant="caption" color="text.secondary" display="block">
                            Actual Amount
                        </Typography>
                        <Typography variant="body1" fontWeight={600} color={actual > budget ? 'error.main' : 'inherit'}>
                            {formatCurrency(actual)}
                        </Typography>
                    </Box>
                    <Box>
                        <Typography variant="caption" color="text.secondary" display="block">
                            Variance
                        </Typography>
                        <Typography variant="body1" fontWeight={600} color={exceedsBy > 0 ? 'error.main' : 'success.main'}>
                            {formatCurrency(Math.abs(exceedsBy))}
                            {exceedsBy > 0 && (
                                <Chip 
                                    label={`+${exceedsPercent}%`} 
                                    size="small" 
                                    color="error" 
                                    sx={{ ml: 1 }}
                                />
                            )}
                        </Typography>
                    </Box>
                </Box>

                <Divider sx={{ my: 1.5 }} />

                {/* Status-specific messages */}
                {status === 'PENDING_APPROVAL' && (
                    <Box>
                        <Typography variant="body2" sx={{ mb: 1 }}>
                            <strong>Why approval is required:</strong>
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                            • The actual amount <strong>{formatCurrency(actual)}</strong> exceeds the allocated budget <strong>{formatCurrency(budget)}</strong>
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                            • Exceeds by <strong>{formatCurrency(exceedsBy)}</strong> ({exceedsPercent}% over budget)
                        </Typography>
                        {threshold && (
                            <Typography variant="body2" color="text.secondary">
                                • Threshold limit: <strong>{threshold}%</strong>
                            </Typography>
                        )}
                        <Typography variant="body2" sx={{ mt: 1, fontStyle: 'italic' }}>
                            Your request has been sent to the admin for review. You will be notified once a decision is made.
                        </Typography>
                    </Box>
                )}

                {status === 'APPROVED' && approver && (
                    <Box>
                        <Typography variant="body2" color="success.dark">
                            ✓ Approved by <strong>{approver}</strong>
                        </Typography>
                        {remarks && (
                            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, fontStyle: 'italic' }}>
                                "{remarks}"
                            </Typography>
                        )}
                    </Box>
                )}

                {status === 'REJECTED' && (
                    <Box>
                        <Typography variant="body2" color="error.dark" sx={{ mb: 1 }}>
                            ✗ This request was rejected
                        </Typography>
                        {remarks && (
                            <Box sx={{ bgcolor: 'error.lighter', p: 1.5, borderRadius: 1, border: '1px solid', borderColor: 'error.light' }}>
                                <Typography variant="caption" color="error.dark" display="block" fontWeight={600}>
                                    Rejection Reason:
                                </Typography>
                                <Typography variant="body2" color="error.dark">
                                    {remarks}
                                </Typography>
                            </Box>
                        )}
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                            Please review the rejection reason and submit a new request if needed.
                        </Typography>
                    </Box>
                )}
            </Box>
        </Alert>
    );
};

export default ApprovalStatusMessage;
