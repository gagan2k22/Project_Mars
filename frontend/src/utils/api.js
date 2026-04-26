/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                            OPEX MANAGER v3.0.0                                ║
 * ║                                                                                ║
 * ║  Project Architect & Lead Developer: Gagan Sharma                            ║
 * ║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

/**
 * Centralised Axios instance with interceptors, deduplication, and error handling.
 *
 * Token storage: sessionStorage (tab-scoped; never persisted to disk by the browser).
 * localStorage is checked as a fallback for backwards compatibility only and
 * migrated to sessionStorage on first use.
 */

import axios from 'axios';

// ── Base URL resolution ───────────────────────────────────────────────────────

const computedDefault = (() => {
    try {
        if (typeof window !== 'undefined' && window.location) {
            const proto = window.location.protocol; // 'http:' or 'https:'
            const host  = window.location.hostname;
            return `${proto}//${host}:8000`;
        }
    } catch { /* fallback */ }
    return 'http://localhost:8000';
})();

const BASE_URL = `${import.meta.env.VITE_API_BASE_URL || computedDefault}/api`;

// ── Axios instance ────────────────────────────────────────────────────────────

const api = axios.create({
    baseURL: BASE_URL,
    timeout: 30_000,
    headers: { 'Content-Type': 'application/json' },
});

// ── Token retrieval (sessionStorage > localStorage fallback) ──────────────────

function getStoredToken() {
    const token =
        sessionStorage.getItem('token') ||
        localStorage.getItem('token');   // legacy fallback

    if (!token || token === 'undefined' || token === 'null') return null;

    // Migrate legacy localStorage token to sessionStorage
    if (!sessionStorage.getItem('token') && localStorage.getItem('token')) {
        sessionStorage.setItem('token', token);
        localStorage.removeItem('token');
    }

    return token;
}

// ── Request deduplication (bounded map to prevent memory leaks) ───────────────

const MAX_PENDING = 100;
const pendingRequests = new Map();

function addPending(key, cancelToken) {
    if (pendingRequests.size >= MAX_PENDING) {
        // Evict oldest entry to prevent unbounded growth
        const firstKey = pendingRequests.keys().next().value;
        pendingRequests.delete(firstKey);
    }
    pendingRequests.set(key, cancelToken);
}

// ── Request interceptor ───────────────────────────────────────────────────────

api.interceptors.request.use(
    (config) => {
        // Inject Bearer token
        const token = getStoredToken();
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }

        // Deduplicate GET requests
        if (config.method === 'get') {
            const key = `${config.method}:${config.url}:${JSON.stringify(config.params || {})}`;
            if (pendingRequests.has(key)) {
                config.cancelToken = new axios.CancelToken((c) => c('Duplicate request cancelled'));
                return config;
            }
            config._dedupeKey = key;
            addPending(key, key);
        }

        return config;
    },
    (error) => Promise.reject(error)
);

// ── Response interceptor ──────────────────────────────────────────────────────

api.interceptors.response.use(
    (response) => {
        if (response.config._dedupeKey) {
            pendingRequests.delete(response.config._dedupeKey);
        }
        return response.data;
    },
    (error) => {
        if (error.config?._dedupeKey) {
            pendingRequests.delete(error.config._dedupeKey);
        }

        // Swallow duplicate-request cancellations silently
        if (axios.isCancel(error)) {
            return Promise.reject({ message: 'Request cancelled', cancelled: true });
        }

        const err = {
            message: 'An unexpected error occurred',
            statusCode: 500,
            errors: [],
        };

        if (error.response) {
            const { data, status } = error.response;
            err.statusCode = status;
            err.message = data?.detail || data?.message || error.message;
            err.errors   = data?.errors || [];

            if (status === 401) {
                // Remove stale credentials and signal the UI
                sessionStorage.removeItem('token');
                sessionStorage.removeItem('user');
                localStorage.removeItem('token');
                localStorage.removeItem('user');
                window.dispatchEvent(new Event('auth:unauthorized'));
            }

            if (status === 429) {
                const retryAfter = error.response.headers['retry-after'];
                err.message = retryAfter
                    ? `Rate limit exceeded. Please wait ${retryAfter} seconds.`
                    : 'Too many requests. Please slow down.';
            }
        } else if (error.request) {
            err.message    = 'Network error. Please check your connection.';
            err.statusCode = 0;

            if (error.code === 'ECONNABORTED') {
                err.message = 'Request timed out. The server is taking too long to respond.';
            }
        } else {
            err.message = error.message;
        }

        return Promise.reject(err);
    }
);

export default api;
