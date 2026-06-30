import { useEffect, useRef, useState } from "react";

export interface UseWebSocketOptions {
  onMessage?: (data: unknown) => void;
  onOpen?: () => void;
  onClose?: () => void;
  onError?: (event: Event) => void;
}

/**
 * WebSocket hook for real-time simulation events — implementation pending.
 */
export function useWebSocket(path: string, options: UseWebSocketOptions = {}) {
  const wsRef = useRef<WebSocket | null>(null);
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    const wsBaseUrl = import.meta.env.VITE_WS_BASE_URL ?? "ws://localhost:8000";
    const ws = new WebSocket(`${wsBaseUrl}${path}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      options.onOpen?.();
    };

    ws.onmessage = (event) => {
      try {
        options.onMessage?.(JSON.parse(event.data));
      } catch {
        options.onMessage?.(event.data);
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
      options.onClose?.();
    };

    ws.onerror = (event) => {
      options.onError?.(event);
    };

    return () => {
      ws.close();
    };
  }, [path]);

  return { isConnected, ws: wsRef };
}
