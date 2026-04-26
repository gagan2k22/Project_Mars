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
import { Box, Card, CardContent, TextField, Button, Typography, Alert, Container, Dialog, DialogTitle, DialogContent, DialogActions, Link } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../utils/api';

const Login = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [resetDialogOpen, setResetDialogOpen] = useState(false);
    const [resetEmail, setResetEmail] = useState('');
    const [resetError, setResetError] = useState('');
    const [resetSuccess, setResetSuccess] = useState(false);
    const [resetLoading, setResetLoading] = useState(false);
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');

        const result = await login(email, password);
        if (result.success) {
            navigate('/');
        } else {
            setError(result.message || 'Invalid email or password');
        }
    };

    const handleResetPassword = async (e) => {
        e.preventDefault();
        setResetError('');
        setResetSuccess(false);
        setResetLoading(true);

        try {
            await api.post('/auth/request-password-reset', {
                email: resetEmail
            });
            setResetSuccess(true);
        } catch (err) {
            setResetError(err.message || 'Failed to send reset email. Please try again.');
        } finally {
            setResetLoading(false);
        }
    };

    return (
        <Box
            sx={{
                minHeight: '100vh',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: 'linear-gradient(135deg, #003399 0%, #1A73E8 50%, #78BE20 100%)',
                position: 'relative',
                overflow: 'hidden',
                '&::before': {
                    content: '""',
                    position: 'absolute',
                    top: '-50%',
                    left: '-50%',
                    width: '200%',
                    height: '200%',
                    background: 'radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%)',
                    animation: 'rotate 20s linear infinite',
                },
                '@keyframes rotate': {
                    '0%': { transform: 'rotate(0deg)' },
                    '100%': { transform: 'rotate(360deg)' },
                },
                '@keyframes float': {
                    '0%, 100%': { transform: 'translateY(0px)' },
                    '50%': { transform: 'translateY(-20px)' },
                },
            }}
        >
            <Container maxWidth="sm" sx={{ position: 'relative', zIndex: 1 }}>
                <Card
                    elevation={8}
                    sx={{
                        borderRadius: 3,
                        background: 'rgba(255, 255, 255, 0.98)',
                        backdropFilter: 'blur(10px)',
                        border: '2px solid rgba(0, 51, 153, 0.2)',
                        boxShadow: '0 16px 48px rgba(0, 51, 153, 0.3), 0 0 80px rgba(120, 190, 32, 0.2)',
                        animation: 'float 6s ease-in-out infinite',
                        transition: 'all 0.3s ease',
                        '&:hover': {
                            boxShadow: '0 20px 60px rgba(0, 51, 153, 0.4), 0 0 100px rgba(120, 190, 32, 0.3)',
                            transform: 'scale(1.02)',
                        }
                    }}
                >
                    <CardContent sx={{ p: 5 }}>
                        <Box sx={{ textAlign: 'center', mb: 4 }}>
                            <Typography
                                variant="h1"
                                component="h1"
                                gutterBottom
                                sx={{
                                    fontFamily: '"Poppins", sans-serif',
                                    fontWeight: 800,
                                    fontSize: { xs: '2rem', sm: '2.5rem' },
                                    background: 'linear-gradient(135deg, #003399 0%, #1A73E8 50%, #78BE20 100%)',
                                    WebkitBackgroundClip: 'text',
                                    WebkitTextFillColor: 'transparent',
                                    mb: 1,
                                    letterSpacing: '0.02em',
                                }}
                            >
                                OPEX MANAGER
                            </Typography>
                            <Typography
                                variant="h6"
                                sx={{
                                    color: '#374151',
                                    fontWeight: 500,
                                    mb: 1,
                                    fontFamily: '"Poppins", sans-serif',
                                }}
                            >
                                Jubilant Pharma
                            </Typography>
                            <Typography
                                variant="body2"
                                sx={{
                                    color: '#9CA3AF',
                                    opacity: 0.9,
                                }}
                            >
                                Sign in to manage your operational expenses
                            </Typography>
                        </Box>

                        {error && (
                            <Alert
                                severity="error"
                                sx={{
                                    mb: 3,
                                    background: 'rgba(220, 38, 38, 0.1)',
                                    border: '1px solid #DC2626',
                                    color: '#DC2626',
                                    borderRadius: 2,
                                }}
                            >
                                {error}
                            </Alert>
                        )}

                        <form onSubmit={handleSubmit}>
                            <TextField
                                fullWidth
                                label="Email Address"
                                type="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                margin="normal"
                                required
                                autoFocus
                                autoComplete="email"
                                sx={{
                                    mb: 2,
                                    '& .MuiOutlinedInput-root': {
                                        '& fieldset': {
                                            borderColor: 'rgba(0, 51, 153, 0.3)',
                                            borderWidth: '2px',
                                        },
                                        '&:hover fieldset': {
                                            borderColor: '#003399',
                                            boxShadow: '0 0 8px rgba(0, 51, 153, 0.3)',
                                        },
                                        '&.Mui-focused fieldset': {
                                            borderColor: '#003399',
                                            boxShadow: '0 0 12px rgba(0, 51, 153, 0.5)',
                                        },
                                    },
                                    '& .MuiInputLabel-root': {
                                        color: '#374151',
                                        '&.Mui-focused': {
                                            color: '#003399',
                                        },
                                    },
                                }}
                            />
                            <TextField
                                fullWidth
                                label="Password"
                                type="password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                margin="normal"
                                required
                                autoComplete="current-password"
                                sx={{
                                    mb: 3,
                                    '& .MuiOutlinedInput-root': {
                                        '& fieldset': {
                                            borderColor: 'rgba(0, 51, 153, 0.3)',
                                            borderWidth: '2px',
                                        },
                                        '&:hover fieldset': {
                                            borderColor: '#003399',
                                            boxShadow: '0 0 8px rgba(0, 51, 153, 0.3)',
                                        },
                                        '&.Mui-focused fieldset': {
                                            borderColor: '#003399',
                                            boxShadow: '0 0 12px rgba(0, 51, 153, 0.5)',
                                        },
                                    },
                                    '& .MuiInputLabel-root': {
                                        color: '#374151',
                                        '&.Mui-focused': {
                                            color: '#003399',
                                        },
                                    },
                                }}
                            />
                            <Button
                                type="submit"
                                fullWidth
                                variant="contained"
                                size="large"
                                sx={{
                                    mt: 2,
                                    mb: 2,
                                    py: 1.8,
                                    fontWeight: 700,
                                    fontSize: '1rem',
                                    borderRadius: '12px',
                                    background: 'linear-gradient(135deg, #003399 0%, #1A73E8 100%)',
                                    color: '#FFFFFF',
                                    boxShadow: '0 4px 16px rgba(0, 51, 153, 0.4)',
                                    transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                                    position: 'relative',
                                    overflow: 'hidden',
                                    '&::before': {
                                        content: '""',
                                        position: 'absolute',
                                        top: '50%',
                                        left: '50%',
                                        width: '0',
                                        height: '0',
                                        borderRadius: '50%',
                                        background: 'rgba(255, 255, 255, 0.3)',
                                        transform: 'translate(-50%, -50%)',
                                        transition: 'width 0.6s, height 0.6s',
                                    },
                                    '&:hover::before': {
                                        width: '300px',
                                        height: '300px',
                                    },
                                    '&:hover': {
                                        transform: 'translateY(-2px) scale(1.02)',
                                        boxShadow: '0 8px 24px rgba(0, 51, 153, 0.6)',
                                        background: 'linear-gradient(135deg, #1A73E8 0%, #003399 100%)',
                                    },
                                    '&:active': {
                                        transform: 'translateY(0) scale(0.98)',
                                    },
                                }}
                            >
                                Sign In
                            </Button>
                        </form>
                        
                        <Box sx={{ textAlign: 'center', mt: 2 }}>
                            <Link
                                component="button"
                                type="button"
                                onClick={() => setResetDialogOpen(true)}
                                sx={{
                                    color: '#003399',
                                    textDecoration: 'none',
                                    cursor: 'pointer',
                                    fontSize: '0.875rem',
                                    '&:hover': {
                                        textDecoration: 'underline',
                                    },
                                }}
                            >
                                Forgot Password?
                            </Link>
                        </Box>
                    </CardContent>
                </Card>
            </Container>

            {/* Password Reset Dialog */}
            <Dialog open={resetDialogOpen} onClose={() => {
                setResetDialogOpen(false);
                setResetEmail('');
                setResetError('');
                setResetSuccess(false);
            }} maxWidth="sm" fullWidth>
                <DialogTitle sx={{ fontFamily: '"Poppins", sans-serif', fontWeight: 600, color: '#003399' }}>
                    Reset Password
                </DialogTitle>
                <DialogContent>
                    {resetSuccess ? (
                        <Alert severity="success" sx={{ mt: 2 }}>
                            If the email exists, a password reset link has been sent. Please check your email.
                        </Alert>
                    ) : (
                        <>
                            <Typography variant="body2" sx={{ mb: 2, color: '#666' }}>
                                Enter your email address and we'll send you a link to reset your password.
                            </Typography>
                            {resetError && (
                                <Alert severity="error" sx={{ mb: 2 }}>
                                    {resetError}
                                </Alert>
                            )}
                            <TextField
                                fullWidth
                                label="Email Address"
                                type="email"
                                value={resetEmail}
                                onChange={(e) => setResetEmail(e.target.value)}
                                autoFocus
                                sx={{
                                    mt: 1,
                                    '& .MuiOutlinedInput-root': {
                                        '& fieldset': {
                                            borderColor: 'rgba(0, 51, 153, 0.3)',
                                        },
                                        '&:hover fieldset': {
                                            borderColor: '#003399',
                                        },
                                        '&.Mui-focused fieldset': {
                                            borderColor: '#003399',
                                        },
                                    },
                                }}
                            />
                        </>
                    )}
                </DialogContent>
                <DialogActions sx={{ p: 2, pt: 1 }}>
                    {resetSuccess ? (
                        <Button
                            onClick={() => {
                                setResetDialogOpen(false);
                                setResetEmail('');
                                setResetError('');
                                setResetSuccess(false);
                            }}
                            variant="contained"
                            sx={{
                                background: 'linear-gradient(135deg, #003399 0%, #1A73E8 100%)',
                                '&:hover': {
                                    background: 'linear-gradient(135deg, #1A73E8 0%, #003399 100%)',
                                },
                            }}
                        >
                            Close
                        </Button>
                    ) : (
                        <>
                            <Button
                                onClick={() => {
                                    setResetDialogOpen(false);
                                    setResetEmail('');
                                    setResetError('');
                                }}
                            >
                                Cancel
                            </Button>
                            <Button
                                onClick={handleResetPassword}
                                variant="contained"
                                disabled={resetLoading || !resetEmail}
                                sx={{
                                    background: 'linear-gradient(135deg, #003399 0%, #1A73E8 100%)',
                                    '&:hover': {
                                        background: 'linear-gradient(135deg, #1A73E8 0%, #003399 100%)',
                                    },
                                }}
                            >
                                {resetLoading ? 'Sending...' : 'Send Reset Link'}
                            </Button>
                        </>
                    )}
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default Login;
