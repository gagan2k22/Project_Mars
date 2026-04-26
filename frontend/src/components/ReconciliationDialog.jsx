import React from 'react';
import {
    Dialog, DialogTitle, DialogContent, DialogActions,
    Button, Typography, Box, Table, TableBody,
    TableCell, TableContainer, TableHead, TableRow,
    Paper, Chip, Stack, IconButton
} from '@mui/material';
import { Close as CloseIcon, TrendingDown, TrendingUp, CheckCircle, Error as ErrorIcon } from '@mui/icons-material';

const ReconciliationDialog = ({ open, onClose, result }) => {
    if (!result) return null;

    const isMatch = result.status === 'MATCH';
    const mismatches = result.top_mismatches || [];

    const formatLacs = (val) => {
        return (val / 100000).toLocaleString('en-IN', {
            maximumFractionDigits: 2,
            minimumFractionDigits: 2
        });
    };

    return (
        <Dialog open={open} onClose={onClose} maxWidth="lg" fullWidth>
            <DialogTitle sx={{ backgroundColor: isMatch ? '#e8f5e9' : '#fff3e0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Stack direction="row" spacing={1} alignItems="center">
                    {isMatch ? <CheckCircle color="success" /> : <ErrorIcon color="warning" />}
                    <Typography variant="h6" sx={{ fontWeight: 800 }}>
                        Mars Reconciliation Report: {result.fy}
                    </Typography>
                </Stack>
                <IconButton onClick={onClose} size="small">
                    <CloseIcon />
                </IconButton>
            </DialogTitle>
            <DialogContent sx={{ p: 3 }}>
                {/* Summary Cards */}
                <Stack direction="row" spacing={3} sx={{ mb: 4, mt: 1 }}>
                    <Paper variant="outlined" sx={{ p: 2, flex: 1, textAlign: 'center', backgroundColor: '#f8f9fa' }}>
                        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, textTransform: 'uppercase' }}>Excel Total (Lacs)</Typography>
                        <Typography variant="h5" sx={{ fontWeight: 800 }}>{formatLacs(result.excel_total)}</Typography>
                    </Paper>
                    <Paper variant="outlined" sx={{ p: 2, flex: 1, textAlign: 'center', backgroundColor: '#f8f9fa' }}>
                        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, textTransform: 'uppercase' }}>System Total (Lacs)</Typography>
                        <Typography variant="h5" sx={{ fontWeight: 800 }}>{formatLacs(result.system_total)}</Typography>
                    </Paper>
                    <Paper variant="outlined" sx={{ p: 2, flex: 1, textAlign: 'center', backgroundColor: result.delta_total === 0 ? '#f8f9fa' : '#fff3e0' }}>
                        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, textTransform: 'uppercase' }}>Total Variance (Lacs)</Typography>
                        <Typography variant="h5" sx={{ fontWeight: 800, color: result.delta_total > 0 ? 'error.main' : 'success.main' }}>
                            {formatLacs(result.delta_total)}
                        </Typography>
                    </Paper>
                    <Paper variant="outlined" sx={{ p: 2, flex: 1, textAlign: 'center', backgroundColor: isMatch ? '#e8f5e9' : '#ffebee' }}>
                        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, textTransform: 'uppercase' }}>Status</Typography>
                        <Box sx={{ mt: 0.5 }}>
                            <Chip 
                                label={isMatch ? "FULLY MATCHED" : `${result.mismatch_count} MISMATCHES`} 
                                color={isMatch ? "success" : "error"}
                                size="small"
                                sx={{ fontWeight: 900 }}
                            />
                        </Box>
                    </Paper>
                </Stack>

                {/* Mismatches Table */}
                {!isMatch && (
                    <Box>
                        <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 700, color: '#d32f2f', display: 'flex', alignItems: 'center', gap: 1 }}>
                            <TrendingDown sx={{ fontSize: 18 }} /> Top Discrepancies (Abs Δ &gt; 0.1)
                        </Typography>
                        <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 400 }}>
                            <Table stickyHeader size="small">
                                <TableHead>
                                    <TableRow>
                                        <TableCell sx={{ fontWeight: 900, backgroundColor: '#fafafa' }}>UID</TableCell>
                                        <TableCell sx={{ fontWeight: 900, backgroundColor: '#fafafa' }}>Entity</TableCell>
                                        <TableCell align="right" sx={{ fontWeight: 900, backgroundColor: '#fafafa' }}>Excel (Lacs)</TableCell>
                                        <TableCell align="right" sx={{ fontWeight: 900, backgroundColor: '#fafafa' }}>System (Lacs)</TableCell>
                                        <TableCell align="right" sx={{ fontWeight: 900, backgroundColor: '#fafafa' }}>Variance (Lacs)</TableCell>
                                    </TableRow>
                                </TableHead>
                                <TableBody>
                                    {mismatches.map((m, idx) => (
                                        <TableRow key={idx} hover>
                                            <TableCell sx={{ fontFamily: 'monospace', fontWeight: 600 }}>{m.uid}</TableCell>
                                            <TableCell>{m.entity_code}</TableCell>
                                            <TableCell align="right">{formatLacs(m.excel_amount)}</TableCell>
                                            <TableCell align="right">{formatLacs(m.system_amount)}</TableCell>
                                            <TableCell align="right" sx={{ color: m.delta > 0 ? 'error.main' : 'success.main', fontWeight: 700 }}>
                                                {formatLacs(m.delta)}
                                            </TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        </TableContainer>
                        <Typography variant="caption" sx={{ mt: 1, display: 'block', color: 'text.secondary' }}>
                            Showing top {mismatches.length} mismatches out of {result.mismatch_count} total.
                        </Typography>
                    </Box>
                )}

                {isMatch && (
                    <Box sx={{ py: 6, textAlign: 'center' }}>
                        <CheckCircle sx={{ fontSize: 64, color: 'success.main', mb: 2, opacity: 0.8 }} />
                        <Typography variant="h5" sx={{ fontWeight: 300 }}>Data Integrity Verified</Typography>
                        <Typography variant="body2" color="text.secondary">
                            The system allocations perfectly match the source Excel file for {result.fy}.
                        </Typography>
                    </Box>
                )}
            </DialogContent>
            <DialogActions sx={{ p: 2, backgroundColor: '#f8f9fa' }}>
                <Button onClick={onClose} variant="contained" sx={{ textTransform: 'none', fontWeight: 700 }}>
                    Close Report
                </Button>
            </DialogActions>
        </Dialog>
    );
};

export default ReconciliationDialog;
