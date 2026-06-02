import { useState, useEffect, useRef } from 'react';

type WebSocketStatus = 'Connecting...' | 'Connected' | 'Disconnected' | 'Error';

export function useWebSocket(url: string) {
  const [messages, setMessages] = useState<unknown[]>([]);
  const [status, setStatus] = useState<WebSocketStatus>('Connecting...');
  const ws = useRef<WebSocket | null>(null);

  useEffect(() => {
    ws.current = new WebSocket(url);
    
    ws.current.onopen = () => setStatus('Connected');
    ws.current.onclose = () => setStatus('Disconnected');
    ws.current.onerror = () => setStatus('Error');
    
    ws.current.onmessage = (event) => {
      let data: unknown;
      try {
        data = JSON.parse(event.data);
      } catch {
        data = { event: 'cos.event.raw', data: event.data };
      }
      setMessages((prev) => [...prev, data]);
    };

    return () => {
      ws.current?.close();
    };
  }, [url]);

  const sendMessage = (message: unknown) => {
    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify(message));
      return true;
    }
    return false;
  };

  return { messages, status, sendMessage };
}
