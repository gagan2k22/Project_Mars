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
 * NotificationBell.jsx
 * OPEX Manager v3.0.0
 * 
 * Provides real-time notifications for approval results and other system events.
 * Features:
 * - Real-time polling for unread notifications
 * - Severity-based styling (Info, Warning, Critical)
 * - "Mark as read" and "Dismiss" functionality
 * - Reference links to related entities
 */

import React, { useState, useEffect } from 'react';
import {
    Box,
    IconButton,
    Badge,
    Menu,
    MenuItem,
    Typography,
    Divider,
    List,
    ListItem,
    ListItemText,
    ListItemIcon,
    Tooltip,
    Button,
    Chip,
    CircularProgress,
    Fade
} from '@mui/material';
import {
    Notifications as NotificationsIcon,
    NotificationsNone as NotificationsNoneIcon,
    Cancel as CancelIcon,
    CheckCircle as CheckCircleIcon,
    Info as InfoIcon,
    Warning as WarningIcon,
    Error as ErrorIcon,
    DeleteOutline as DeleteIcon,
    OpenInNew as OpenIcon,
    DoneAll as DoneAllIcon
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import api from '../utils/api';
import { useAuth } from '../context/AuthContext';
import useWebSocket from '../hooks/useWebSocket';
import { toast } from 'react-hot-toast';

const NotificationBell = () => {
    const [anchorEl, setAnchorEl] = useState(null);
    const [notifications, setNotifications] = useState([]);
    const [unreadCount, setUnreadCount] = useState(0);
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();
    const { user } = useAuth();
    const open = Boolean(anchorEl);

    const fetchNotifications = async () => {
        try {
            const data = await api.get('/notifications');
            setNotifications(data || []);
            
            const countData = await api.get('/notifications/unread-count');
            setUnreadCount(countData.unread_count || 0);
        } catch (error) {
            console.error('Failed to fetch notifications:', error);
        }
    };

    const fetchUnreadCount = async () => {
        try {
            const data = await api.get('/notifications/unread-count');
            setUnreadCount(data.unread_count || 0);
        } catch (error) {
            console.error('Failed to fetch unread count:', error);
        }
    };

    const { status, lastMessage } = useWebSocket(localStorage.getItem('token'));

    useEffect(() => {
        if (lastMessage && lastMessage.type === 'NOTIFICATION') {
            const { data } = lastMessage;
            setNotifications(prev => [data, ...prev]);
            setUnreadCount(prev => prev + 1);
            
            // Show toast for new notification
            toast.success(data.title, {
                icon: '🔔',
                duration: 5000,
                position: 'top-right'
            });
        }
    }, [lastMessage]);

    useEffect(() => {
        if (!user) return;
        
        // Initial fetch
        fetchUnreadCount();
        
        // Poll for unread count every 5 minutes (reduced frequency because of WS)
        const countInterval = setInterval(fetchUnreadCount, 300000);
        
        return () => clearInterval(countInterval);
    }, [user]);

    const handleClick = (event) => {
        setAnchorEl(event.currentTarget);
        setLoading(true);
        fetchNotifications().finally(() => setLoading(false));
    };

    const handleClose = () => {
        setAnchorEl(null);
    };

    const handleMarkAsRead = async (id) => {
        try {
            await api.post(`/notifications/${id}/read`);
            setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n));
            setUnreadCount(prev => Math.max(0, prev - 1));
        } catch (error) {
            console.error('Failed to mark notification as read:', error);
        }
    };

    const handleMarkAllRead = async () => {
        try {
            await api.post('/notifications/mark-all-read');
            setNotifications(prev => prev.map(n => ({ ...n, is_read: true })));
            setUnreadCount(0);
        } catch (error) {
            console.error('Failed to mark all read:', error);
        }
    };

    const handleDismiss = async (e, id) => {
        e.stopPropagation();
        try {
            await api.post(`/notifications/${notification_id}/dismiss`);
            setNotifications(prev => prev.filter(n => n.id !== id));
            // Update unread count if the dismissed one was unread
            const wasUnread = notifications.find(n => n.id === id && !n.is_read);
            if (wasUnread) setUnreadCount(prev => Math.max(0, prev - 1));
        } catch (error) {
            console.error('Failed to dismiss notification:', error);
        }
    };

    const handleNotificationClick = (notif) => {
        if (!notif.is_read) {
            handleMarkAsRead(notif.id);
        }
        
        // Navigation logic based on reference
        if (notif.reference_type === 'actual_approval' && notif.reference_id) {
            // Check if it's rejection or approval
            if (notif.type === 'ACTUAL_REJECTED') {
                // User might want to go to PODetails to resubmit
                // For simplicity, we navigate to reports or seeker
                navigate('/tracker');
            } else {
                navigate('/tracker');
            }
        }
        
        handleClose();
    };

    const getSeverityIcon = (severity) => {
        switch (severity) {
            case 'WARNING': return <WarningIcon sx={{ color: '#ed6c02' }} fontSize="small" />;
            case 'CRITICAL': return <ErrorIcon color="error" fontSize="small" />;
            default: return <InfoIcon color="primary" fontSize="small" />;
        }
    };

    const formatNotificationTime = (dateStr) => {
        if (!dateStr) return '';
        const date = new Date(dateStr);
        return format(date, 'MMM d, hh:mm a');
    };

    return (
        <>
            <Tooltip title="Notifications">
                <IconButton 
                    onClick={handleClick}
                    size="small"
                    sx={{ 
                        color: 'var(--color-slate-500)',
                        bgcolor: open ? 'var(--color-slate-100)' : 'transparent',
                        transition: 'all 0.2s cubic-bezier(0.175, 0.885, 0.32, 1.275)',
                        '&:hover': {
                            transform: 'scale(1.1)',
                            bgcolor: 'var(--color-slate-100)'
                        },
                        position: 'relative'
                    }}
                >
                    {/* WebSocket Status Indicator */}
                    <Box 
                        sx={{ 
                            position: 'absolute', 
                            bottom: 2, 
                            right: 2, 
                            width: 6, 
                            height: 6, 
                            borderRadius: '50%', 
                            bgcolor: status === 'connected' ? 'success.main' : 'error.main',
                            border: '1px solid white',
                            zIndex: 1
                        }} 
                    />
                    <Badge 
                        badgeContent={unreadCount} 
                        color="error"
                        sx={{
                            '& .MuiBadge-badge': {
                                fontSize: '10px',
                                height: 18,
                                minWidth: 18,
                                border: '2px solid white',
                                boxShadow: unreadCount > 0 ? '0 0 0 2px rgba(239, 68, 68, 0.2)' : 'none',
                                animation: unreadCount > 0 ? 'pulse-badge 2s infinite' : 'none'
                            },
                            '@keyframes pulse-badge': {
                                '0%': { transform: 'scale(1)', boxShadow: '0 0 0 0 rgba(239, 68, 68, 0.4)' },
                                '70%': { transform: 'scale(1.1)', boxShadow: '0 0 0 6px rgba(239, 68, 68, 0)' },
                                '100%': { transform: 'scale(1)', boxShadow: '0 0 0 0 rgba(239, 68, 68, 0)' }
                            }
                        }}
                    >
                        {unreadCount > 0 ? <NotificationsIcon sx={{ fontSize: '24px' }} /> : <NotificationsNoneIcon sx={{ fontSize: '24px' }} />}
                    </Badge>
                </IconButton>
            </Tooltip>

            <Menu
                anchorEl={anchorEl}
                open={open}
                onClose={handleClose}
                TransitionComponent={Fade}
                PaperProps={{
                    sx: {
                        width: '360px',
                        maxHeight: '480px',
                        mt: 1.5,
                        boxShadow: '0 10px 25px -5px rgba(0,0,0,0.1), 0 8px 10px -6px rgba(0,0,0,0.1)',
                        borderRadius: '12px',
                        overflow: 'hidden',
                        '& .MuiList-root': { py: 0 }
                    }
                }}
                transformOrigin={{ horizontal: 'right', vertical: 'top' }}
                anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
            >
                <Box sx={{ p: 2, display: 'flex', alignItems: 'center', justifyContent: 'space-between', bgcolor: 'white' }}>
                    <Typography variant="subtitle1" sx={{ fontWeight: 600, color: 'var(--color-slate-800)' }}>
                        Notifications
                        {unreadCount > 0 && (
                            <Chip 
                                label={`${unreadCount} New`} 
                                size="small" 
                                color="primary" 
                                sx={{ ml: 1, height: '20px', fontSize: '11px', fontWeight: 600 }} 
                            />
                        )}
                    </Typography>
                    {unreadCount > 0 && (
                        <Button 
                            size="small" 
                            startIcon={<DoneAllIcon />} 
                            onClick={handleMarkAllRead}
                            sx={{ textTransform: 'none', fontSize: '12px' }}
                        >
                            Mark all read
                        </Button>
                    )}
                </Box>
                <Divider />

                <Box sx={{ maxHeight: '380px', overflowY: 'auto' }}>
                    {loading ? (
                        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
                            <CircularProgress size={24} />
                        </Box>
                    ) : notifications.length === 0 ? (
                        <Box sx={{ p: 4, textAlign: 'center' }}>
                            <NotificationsNoneIcon sx={{ fontSize: 40, color: 'var(--color-slate-300)', mb: 1 }} />
                            <Typography variant="body2" sx={{ color: 'var(--color-slate-500)' }}>
                                No notifications yet
                            </Typography>
                        </Box>
                    ) : (
                        <List sx={{ p: 0 }}>
                            {notifications.map((notif) => (
                                <ListItem 
                                    key={notif.id}
                                    button
                                    onClick={() => handleNotificationClick(notif)}
                                    sx={{
                                        px: 2,
                                        py: 1.5,
                                        alignItems: 'flex-start',
                                        bgcolor: notif.is_read ? 'transparent' : 'rgba(30, 64, 175, 0.04)',
                                        borderLeft: notif.is_read ? '3px solid transparent' : '3px solid var(--color-blue-600)',
                                        transition: 'all 0.2s',
                                        '&:hover': {
                                            bgcolor: 'var(--color-slate-50)'
                                        }
                                    }}
                                >
                                    <ListItemIcon sx={{ minWidth: '40px', mt: 0.5 }}>
                                        <Box 
                                            sx={{ 
                                                width: 32, 
                                                height: 32, 
                                                borderRadius: '50%', 
                                                display: 'flex', 
                                                alignItems: 'center', 
                                                justifyContent: 'center',
                                                bgcolor: notif.is_read ? 'var(--color-slate-100)' : 'var(--color-blue-50)'
                                            }}
                                        >
                                            {getSeverityIcon(notif.severity)}
                                        </Box>
                                    </ListItemIcon>
                                    <ListItemText
                                        primary={
                                            <Typography variant="subtitle2" sx={{ fontWeight: notif.is_read ? 500 : 700, fontSize: '13px', mb: 0.5 }}>
                                                {notif.title}
                                            </Typography>
                                        }
                                        secondary={
                                            <Box>
                                                <Typography 
                                                    variant="body2" 
                                                    sx={{ 
                                                        color: 'var(--color-slate-600)', 
                                                        fontSize: '12px', 
                                                        lineHeight: 1.5,
                                                        display: '-webkit-box',
                                                        WebkitLineClamp: 2,
                                                        WebkitBoxOrient: 'vertical',
                                                        overflow: 'hidden'
                                                    }}
                                                >
                                                    {notif.message}
                                                </Typography>
                                                <Typography variant="caption" sx={{ color: 'var(--color-slate-400)', mt: 1, display: 'block' }}>
                                                    {formatNotificationTime(notif.created_at)}
                                                </Typography>
                                            </Box>
                                        }
                                    />
                                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                                        <Tooltip title="Dismiss">
                                            <IconButton 
                                                size="small" 
                                                onClick={(e) => handleDismiss(e, notif.id)}
                                                sx={{ '&:hover': { color: 'error.main' } }}
                                            >
                                                <CancelIcon sx={{ fontSize: '14px' }} />
                                            </IconButton>
                                        </Tooltip>
                                    </Box>
                                </ListItem>
                            ))}
                        </List>
                    )}
                </Box>
                
                {notifications.length > 5 && (
                    <>
                        <Divider />
                        <Box sx={{ p: 1, textAlign: 'center' }}>
                            <Button fullWidth size="small" variant="text" sx={{ textTransform: 'none', fontSize: '12px' }}>
                                View all notifications
                            </Button>
                        </Box>
                    </>
                )}
            </Menu>
        </>
    );
};

export default NotificationBell;
