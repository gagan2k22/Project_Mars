/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                            OPEX MANAGER v3.0.0                                ║
 * ║                                                                                ║
 * ║  Project Architect & Lead Developer: Gagan Sharma                            ║
 * ║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import React, { createContext, useState, useContext, useEffect, useCallback } from 'react';
import api from '../utils/api';

const AuthContext = createContext(null);

// ── Token helpers ──────────────────────────────────────────────────────────

/**
 * Decode a JWT payload without verification (verification is on the server).
 * Returns null if the token is malformed or clearly expired.
 */
function decodeTokenPayload(token) {
    try {
        const parts = token.split('.');
        if (parts.length !== 3) return null;
        const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')));
        // Reject if already expired (with 30-second grace)
        if (payload.exp && Date.now() / 1000 > payload.exp + 30) return null;
        return payload;
    } catch {
        return null;
    }
}

function isTokenValid(token) {
    if (!token || token === 'undefined' || token === 'null') return false;
    return decodeTokenPayload(token) !== null;
}

function msUntilExpiry(token) {
    const payload = decodeTokenPayload(token);
    if (!payload?.exp) return 0;
    return payload.exp * 1000 - Date.now();
}

// ── Provider ───────────────────────────────────────────────────────────────

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [token, setToken] = useState(null);
    const [isLoading, setIsLoading] = useState(true);

    // Clear all auth state and storage
    const clearAuth = useCallback(() => {
        setToken(null);
        setUser(null);
        sessionStorage.removeItem('token');
        sessionStorage.removeItem('user');
        // Also clear any legacy localStorage entries
        localStorage.removeItem('token');
        localStorage.removeItem('user');
    }, []);

    // ── Initialise from storage on mount ──────────────────────────────────
    useEffect(() => {
        // Prefer sessionStorage (tab-scoped) over localStorage
        const storedToken =
            sessionStorage.getItem('token') || localStorage.getItem('token');
        const storedUser =
            sessionStorage.getItem('user') || localStorage.getItem('user');

        if (storedToken && isTokenValid(storedToken) && storedUser) {
            try {
                const parsedUser = JSON.parse(storedUser);
                setToken(storedToken);
                setUser(parsedUser);
                // Migrate from localStorage to sessionStorage if needed
                sessionStorage.setItem('token', storedToken);
                sessionStorage.setItem('user', storedUser);
                localStorage.removeItem('token');
                localStorage.removeItem('user');
            } catch {
                clearAuth();
            }
        } else {
            clearAuth();
        }
        setIsLoading(false);
    }, [clearAuth]);

    // ── Auto-logout when token expires ────────────────────────────────────
    useEffect(() => {
        if (!token) return;
        const remaining = msUntilExpiry(token);
        if (remaining <= 0) { clearAuth(); return; }

        // Schedule automatic logout 1 minute before expiry so the user
        // isn't surprised mid-operation
        const timer = setTimeout(() => {
            clearAuth();
            window.dispatchEvent(new CustomEvent('auth:session_expired'));
        }, Math.max(remaining - 60_000, 0));

        return () => clearTimeout(timer);
    }, [token, clearAuth]);

    // ── Listen for 401 events from the API interceptor ────────────────────
    useEffect(() => {
        const handleUnauthorized = () => clearAuth();
        window.addEventListener('auth:unauthorized', handleUnauthorized);
        return () => window.removeEventListener('auth:unauthorized', handleUnauthorized);
    }, [clearAuth]);

    // ── Login ─────────────────────────────────────────────────────────────
    const login = async (email, password) => {
        try {
            const data = await api.post('/auth/login', { email, password });
            const { token: newToken, user: newUser } = data;

            if (!isTokenValid(newToken)) {
                return { success: false, message: 'Received invalid token from server' };
            }

            setToken(newToken);
            setUser(newUser);

            // Store in sessionStorage (tab-scoped; not persisted across browser restarts)
            sessionStorage.setItem('token', newToken);
            sessionStorage.setItem('user', JSON.stringify(newUser));

            return { success: true };
        } catch (error) {
            return { success: false, message: error.message || 'Login failed' };
        }
    };

    // ── Logout ────────────────────────────────────────────────────────────
    const logout = useCallback(async () => {
        // Tell the server to revoke the token (best-effort)
        try {
            await api.post('/auth/logout');
        } catch {
            // Ignore — we clear local state regardless
        }
        clearAuth();
    }, [clearAuth]);

    const value = {
        user,
        token,
        login,
        logout,
        isAuthenticated: !!token && isTokenValid(token),
        isLoading,
    };

    return (
        <AuthContext.Provider value={value}>
            {!isLoading && children}
        </AuthContext.Provider>
    );
};

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) throw new Error('useAuth must be used within an AuthProvider');
    return context;
};

export default AuthContext;
