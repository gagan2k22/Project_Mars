import React, { useState, useEffect } from 'react';
import { Box, Typography, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Skeleton } from '@mui/material';
import { pageContainerStyles } from '../../styles/commonStyles';
import api from '../../utils/api';

const HRPayroll = () => {
    const [employees, setEmployees] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchEmployees = async () => {
            try {
                const data = await api.get('/erp/employees');
                setEmployees(data || []);
            } catch (err) {
                console.error("Failed to fetch employees", err);
            } finally {
                setLoading(false);
            }
        };
        fetchEmployees();
    }, []);

    return (
        <Box sx={pageContainerStyles}>
            <Typography variant="h5" sx={{ mb: 3, fontWeight: 700 }}>HR & Payroll Management</Typography>
            <Paper sx={{ width: '100%', overflow: 'hidden', borderRadius: 2 }}>
                <TableContainer>
                    <Table size="small">
                        <TableHead>
                            <TableRow sx={{ bgcolor: 'rgba(0,0,0,0.04)' }}>
                                <TableCell>ID</TableCell>
                                <TableCell>Name</TableCell>
                                <TableCell>Department</TableCell>
                                <TableCell>Designation</TableCell>
                                <TableCell align="right">Salary</TableCell>
                            </TableRow>
                        </TableHead>
                        <TableBody>
                            {loading ? (
                                <TableRow>
                                    <TableCell colSpan={5}><Skeleton height={40} /></TableCell>
                                </TableRow>
                            ) : employees.length === 0 ? (
                                <TableRow>
                                    <TableCell colSpan={5} align="center">No employees found. Please seed the database.</TableCell>
                                </TableRow>
                            ) : (
                                employees.map((emp) => (
                                    <TableRow key={emp.id} hover>
                                        <TableCell>{emp.id}</TableCell>
                                        <TableCell>{emp.first_name} {emp.last_name}</TableCell>
                                        <TableCell>{emp.department}</TableCell>
                                        <TableCell>{emp.designation}</TableCell>
                                        <TableCell align="right">${emp.salary?.toLocaleString()}</TableCell>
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

export default HRPayroll;
