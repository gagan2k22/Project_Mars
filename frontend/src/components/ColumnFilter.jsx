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

import React, { useState } from 'react';
import { TableCell, IconButton, Popover, TextField, Box, InputAdornment } from '@mui/material';
import { FilterList, Search } from '@mui/icons-material';
import { excelTableStyles } from '../styles/excelTableStyles';

const ColumnFilter = ({
    label,
    value,
    onChange,
    minWidth = '120px',
    type = 'text',
    placeholder = 'Filter...',
    sx = {}
}) => {
    const [anchorEl, setAnchorEl] = useState(null);

    const handleClick = (event) => {
        setAnchorEl(event.currentTarget);
    };

    const handleClose = () => {
        setAnchorEl(null);
    };

    const open = Boolean(anchorEl);
    const id = open ? `filter-popover-${label}` : undefined;

    const isActive = value && value.length > 0;

    return (
        <TableCell
            sx={{
                ...excelTableStyles.headerCell,
                minWidth,
                position: 'relative',
                pr: 4, // Make space for icon
                bgcolor: isActive ? '#e3f2fd' : 'inherit', // Highlight if active
                ...sx
            }}
        >
            {label}
            <IconButton
                size="small"
                onClick={handleClick}
                sx={{
                    position: 'absolute',
                    right: 4,
                    top: '50%',
                    transform: 'translateY(-50%)',
                    opacity: isActive || open ? 1 : 0.3,
                    '&:hover': { opacity: 1 },
                    color: isActive ? 'primary.main' : 'inherit'
                }}
            >
                <FilterList fontSize="small" />
            </IconButton>

            <Popover
                id={id}
                open={open}
                anchorEl={anchorEl}
                onClose={handleClose}
                anchorOrigin={{
                    vertical: 'bottom',
                    horizontal: 'left',
                }}
                transformOrigin={{
                    vertical: 'top',
                    horizontal: 'left',
                }}
            >
                <Box sx={{ p: 2, minWidth: 200 }}>
                    <TextField
                        autoFocus
                        size="small"
                        fullWidth
                        type={type}
                        placeholder={placeholder}
                        value={value || ''}
                        onChange={(e) => onChange(e.target.value)}
                        InputProps={{
                            startAdornment: (
                                <InputAdornment position="start">
                                    <Search fontSize="small" color="action" />
                                </InputAdornment>
                            ),
                        }}
                    />
                </Box>
            </Popover>
        </TableCell>
    );
};

export default ColumnFilter;
