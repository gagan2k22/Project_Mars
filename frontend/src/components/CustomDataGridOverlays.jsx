import React from 'react';
import { Box, Typography, Stack, CircularProgress } from '@mui/material';
import { ErrorOutline, SearchOff, InboxOutlined } from '@mui/icons-material';

/**
 * Enhanced No Rows Overlay for DataGrid
 * Handles Loading, Error, No Results (Search), and Empty states
 */
export const CustomNoRowsOverlay = ({ loading, error, hasFilter, message }) => {
    if (loading) {
        return (
            <Stack height="100%" alignItems="center" justifyContent="center" spacing={2}>
                <CircularProgress size={40} thickness={4} sx={{ color: '#1a237e' }} />
                <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 500 }}>
                    Fetching financial data...
                </Typography>
            </Stack>
        );
    }

    if (error) {
        return (
            <Stack height="100%" alignItems="center" justifyContent="center" spacing={1} sx={{ px: 3 }}>
                <ErrorOutline sx={{ fontSize: 48, color: '#d32f2f', mb: 1 }} />
                <Typography variant="h6" sx={{ color: '#d32f2f', fontWeight: 700 }}>
                    Data Load Failed
                </Typography>
                <Typography variant="body2" color="text.secondary" align="center" sx={{ maxWidth: 400 }}>
                    {error || 'An unexpected error occurred while fetching budget data.'}
                </Typography>
            </Stack>
        );
    }

    if (hasFilter) {
        return (
            <Stack height="100%" alignItems="center" justifyContent="center" spacing={1}>
                <SearchOff sx={{ fontSize: 48, color: 'text.disabled', mb: 1 }} />
                <Typography variant="body1" color="text.secondary" sx={{ fontWeight: 600 }}>
                    No matching records found
                </Typography>
                <Typography variant="caption" color="text.secondary">
                    Try adjusting your search or filters
                </Typography>
            </Stack>
        );
    }

    return (
        <Stack height="100%" alignItems="center" justifyContent="center" spacing={1}>
            <InboxOutlined sx={{ fontSize: 48, color: 'text.disabled', mb: 1 }} />
            <Typography variant="body1" color="text.secondary" sx={{ fontWeight: 600 }}>
                {message || 'No budget data available for this FY'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
                Data will appear once uploaded in the Budget Tracker
            </Typography>
        </Stack>
    );
};

export const CustomLoadingOverlay = () => (
    <Box sx={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: 'rgba(255, 255, 255, 0.7)',
        zIndex: 1000,
        backdropFilter: 'blur(2px)'
    }}>
        <Stack alignItems="center" spacing={2}>
            <CircularProgress size={50} thickness={4} sx={{ color: '#1a237e' }} />
            <Typography variant="body1" sx={{ fontWeight: 600, color: '#1a237e' }}>
                RECALCULATING NET BUDGET...
            </Typography>
        </Stack>
    </Box>
);
