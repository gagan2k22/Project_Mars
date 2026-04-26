/**
 * Custom hook for managing WebSocket connections for real-time notifications.
 *
 * Security improvements:
 * - Token is NOT passed in the URL (prevents logging in server/proxy access logs).
 * - Token is sent as a JSON auth message immediately after the connection opens.
 * - Reconnection uses exponential backoff with jitter (max 30 s, unlimited retries
 *   while the tab is visible).
 * - Uses WSS (WebSocket Secure) automatically in production.
 */
import { useState, useEffect, useRef, useCallback } from 'react';

const MAX_RECONNECT_DELAY_MS = 30_000;

/** Return the WebSocket base URL using the correct protocol for the environment. */
function resolveWsBaseUrl() {
    const env = import.meta.env.VITE_WS_URL;
    if (env) return env;

    // Auto-derive: http → ws, https → wss
    if (typeof window !== 'undefined') {
        const isSecure = window.location.protocol === 'https:';
        const host = window.location.hostname;
        return `${isSecure ? 'wss' : 'ws'}://${host}:8000`;
    }
    return 'ws://localhost:8000';
}

const useWebSocket = (token) => {
    const [status, setStatus] = useState('idle');
    const [lastMessage, setLastMessage] = useState(null);

    const socketRef = useRef(null);
    const reconnectTimerRef = useRef(null);
    const reconnectCountRef = useRef(0);
    const unmountedRef = useRef(false);

    const connect = useCallback(() => {
        if (!token || unmountedRef.current) return;

        const wsBaseUrl = resolveWsBaseUrl();
        // No token in the URL — authenticate via a JSON message after open
        const wsUrl = `${wsBaseUrl}/ws/notifications`;

        setStatus('connecting');
        const socket = new WebSocket(wsUrl);
        socketRef.current = socket;

        socket.onopen = () => {
            if (unmountedRef.current) { socket.close(1000); return; }

            setStatus('connected');
            reconnectCountRef.current = 0;

            // Send authentication as the very first message
            socket.send(JSON.stringify({ type: 'auth', token }));
        };

        socket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'auth_error') {
                    // Server rejected our token — close cleanly, no reconnect
                    socket.close(4001, 'Authentication failed');
                    return;
                }
                setLastMessage(data);
            } catch {
                // Non-JSON heartbeat/ping frames — ignore
            }
        };

        socket.onclose = (event) => {
            if (unmountedRef.current) return;

            setStatus('disconnected');

            // 1000 = normal close, 4001 = auth error — don't reconnect
            if (event.code === 1000 || event.code === 4001) return;

            // Exponential backoff with ±20 % jitter
            const base = Math.min(1000 * 2 ** reconnectCountRef.current, MAX_RECONNECT_DELAY_MS);
            const jitter = base * (0.8 + Math.random() * 0.4);
            reconnectTimerRef.current = setTimeout(() => {
                if (!unmountedRef.current) {
                    reconnectCountRef.current += 1;
                    connect();
                }
            }, jitter);
        };

        socket.onerror = () => {
            // onclose will fire immediately after — let it handle reconnection
            socket.close();
        };
    }, [token]);

    useEffect(() => {
        unmountedRef.current = false;
        connect();

        return () => {
            unmountedRef.current = true;
            clearTimeout(reconnectTimerRef.current);
            if (socketRef.current) {
                socketRef.current.close(1000, 'Component unmounted');
                socketRef.current = null;
            }
        };
    }, [connect]);

    const sendMessage = useCallback((message) => {
        if (socketRef.current?.readyState === WebSocket.OPEN) {
            socketRef.current.send(
                typeof message === 'string' ? message : JSON.stringify(message)
            );
        }
    }, []);

    return { status, lastMessage, sendMessage };
};

export default useWebSocket;
