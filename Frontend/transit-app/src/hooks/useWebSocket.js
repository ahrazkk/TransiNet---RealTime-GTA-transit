import { useRef, useState, useEffect, useCallback } from 'react';

const WS_STATES = {
    CONNECTING: 'CONNECTING',
    OPEN: 'OPEN',
    RECONNECTING: 'RECONNECTING',
    CLOSED: 'CLOSED',
};

export function useWebSocket(url, onMessage) {
    const [status, setStatus] = useState(WS_STATES.CONNECTING);
    const wsRef = useRef(null);
    const reconnectTimer = useRef(null);
    const heartbeatTimer = useRef(null);
    const backoffDelay = useRef(1000);
    const mountedRef = useRef(true);

    const cleanup = useCallback(() => {
        if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
        if (heartbeatTimer.current) clearInterval(heartbeatTimer.current);
        if (wsRef.current) {
            wsRef.current.onclose = null;
            wsRef.current.close();
        }
    }, []);

    const connect = useCallback(() => {
        if (!mountedRef.current) return;
        cleanup();

        try {
            const ws = new WebSocket(url);
            wsRef.current = ws;

            ws.onopen = () => {
                if (!mountedRef.current) return;
                setStatus(WS_STATES.OPEN);
                backoffDelay.current = 1000;

                // Heartbeat ping every 20s to keep connection alive
                heartbeatTimer.current = setInterval(() => {
                    if (ws.readyState === WebSocket.OPEN) {
                        ws.send(JSON.stringify({ type: 'ping' }));
                    }
                }, 20000);
            };

            ws.onmessage = (event) => {
                if (!mountedRef.current) return;
                try {
                    const data = JSON.parse(event.data);
                    if (data.type === 'ping' || data.type === 'pong') return;
                    onMessage(data);
                } catch (err) {
                    console.error('[WS] Parse error:', err);
                }
            };

            ws.onclose = () => {
                if (!mountedRef.current) return;
                if (heartbeatTimer.current) clearInterval(heartbeatTimer.current);
                setStatus(WS_STATES.RECONNECTING);

                const delay = Math.min(backoffDelay.current, 30000);
                console.log(`[WS] Connection closed. Reconnecting in ${delay / 1000}s...`);
                reconnectTimer.current = setTimeout(() => {
                    backoffDelay.current = Math.min(backoffDelay.current * 2, 30000);
                    connect();
                }, delay);
            };

            ws.onerror = (err) => {
                console.error('[WS] Error:', err);
            };
        } catch (err) {
            console.error('[WS] Failed to create WebSocket:', err);
            setStatus(WS_STATES.CLOSED);
        }
    }, [url, onMessage, cleanup]);

    useEffect(() => {
        mountedRef.current = true;
        connect();
        return () => {
            mountedRef.current = false;
            cleanup();
        };
    }, [connect, cleanup]);

    return { status };
}

export { WS_STATES };
