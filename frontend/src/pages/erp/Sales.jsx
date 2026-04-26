import React, { useState, useEffect } from 'react';
import { Box, Typography, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Skeleton, Chip } from '@mui/material';
import { pageContainerStyles } from '../../styles/commonStyles';
import api from '../../utils/api';

const Sales = () => {
    const [invoices, setInvoices] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchInvoices = async () => {
            try {
                const data = await api.get('/erp/invoices');
                setInvoices(data || []);
            } catch (err) {
                console.error("Failed to fetch invoices", err);
            } finally {
                setLoading(false);
            }
        };
        fetchInvoices();
    }, []);

    return (
        <Box sx={pageContainerStyles}>
            <Typography variant="h5" sx={{ mb: 3, fontWeight: 700 }}>Sales & Invoicing</Typography>
            <Paper sx={{ width: '100%', overflow: 'hidden', borderRadius: 2 }}>
                <TableContainer>
                    <Table size="small">
                        <TableHead>
                            <TableRow sx={{ bgcolor: 'rgba(0,0,0,0.04)' }}>
                                <TableCell>Invoice #</TableCell>
                                <TableCell>Customer</TableCell>
                                <TableCell>Date</TableCell>
                                <TableCell>Status</TableCell>
                                <TableCell align="right">Amount</TableCell>
                            </TableRow>
                        </TableHead>
                        <TableBody>
                            {loading ? (
                                <TableRow>
                                    <TableCell colSpan={5}><Skeleton height={40} /></TableCell>
                                </TableRow>
                            ) : invoices.length === 0 ? (
                                <TableRow>
                                    <TableCell colSpan={5} align="center">No invoices found.</TableCell>
                                </TableRow>
                            ) : (
                                invoices.map((inv) => (
                                    <TableRow key={inv.id} hover>
                                        <TableCell sx={{ fontWeight: 600 }}>{inv.invoice_number}</TableCell>
                                        <TableCell>{inv.customer_name}</TableCell>
                                        <TableCell>{new Date(inv.issue_date).toLocaleDateString()}</TableCell>
                                        <TableCell>
                                            <Chip 
                                                label={inv.status} 
                                                size="small" 
                                                color={inv.status === 'PAID' ? 'success' : inv.status === 'PENDING' ? 'warning' : 'default'} 
                                            />
                                        </TableCell>
                                        <TableCell align="right" sx={{ fontWeight: 600 }}>${inv.amount?.toLocaleString()}</TableCell>
                                    </TableRow>
                                ))
                            )}
                        </TableBody>
                    </Table>
                </TableContainer>
            </Paper>
        </Box>
    );
};

export default Sales;
