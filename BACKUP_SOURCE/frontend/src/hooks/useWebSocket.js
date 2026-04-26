import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * Custom hook for managing WebSocket connections for real-time notifications
 * @param {string} token - Authentication token
 * @returns {Object} - WebSocket status and received messages
 */
const useWebSocket = (token) => {
    const [status, setStatus] = useState('connecting');
    const [lastMessage, setLastMessage] = useState(null);
    const socketRef = useRef(null);
    const reconnectTimeoutRef = useRef(null);
    const maxReconnectAttempts = 5;
    const reconnectAttemptRef = useRef(0);

    const connect = useCallback(() => {
        if (!token) return;

        // Determine WebSocket URL
        const wsBaseUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';
        const wsUrl = `${wsBaseUrl}/ws/notifications?token=${token}`;

        console.log(`[WS] Connecting to ${wsBaseUrl}...`);
        
        const socket = new WebSocket(wsUrl);
        socketRef.current = socket;

        socket.onopen = () => {
            console.log('[WS] Connected');
            setStatus('connected');
            reconnectAttemptRef.current = 0;
            if (reconnectTimeoutRef.current) {
                clearTimeout(reconnectTimeoutRef.current);
            }
        };

        socket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                setLastMessage(data);
            } catch (error) {
                console.error('[WS] Failed to parse message:', error);
            }
        };

        socket.onclose = (event) => {
            console.log(`[WS] Disconnected (Code: ${event.code})`);
            setStatus('disconnected');
            
            // Reconnect logic (except for specific close codes)
            if (event.code !== 1000 && event.code !== 4001 && reconnectAttemptRef.current < maxReconnectAttempts) {
                const delay = Math.min(1000 * Math.pow(2, reconnectAttemptRef.current), 30000);
                console.log(`[WS] Reconnecting in ${delay}ms...`);
                
                reconnectTimeoutRef.current = setTimeout(() => {
                    reconnectAttemptRef.current += 1;
                    connect();
                }, delay);
            }
        };

        socket.onerror = (error) => {
            console.error('[WS] Error:', error);
            socket.close();
        };
    }, [token]);

    useEffect(() => {
        connect();
        return () => {
            if (socketRef.current) {
                socketRef.current.close(1000);
            }
            if (reconnectTimeoutRef.current) {
                clearTimeout(reconnectTimeoutRef.current);
            }
        };
    }, [connect]);

    const sendMessage = useCallback((message) => {
        if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
            socketRef.current.send(typeof message === 'string' ? message : JSON.stringify(message));
        }
    }, []);

    return { status, lastMessage, sendMessage };
};

export default useWebSocket;
