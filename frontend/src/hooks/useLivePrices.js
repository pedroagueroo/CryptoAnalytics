import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * Custom hook: connects to Binance WebSocket for real-time crypto prices.
 * 
 * Uses the public Binance WebSocket API (no API key needed).
 * Streams: <symbol>@ticker for 24hr rolling window stats.
 * 
 * @returns {{ prices, connected }} - live price map + connection status
 */

// Map our symbols to Binance trading pairs
const SYMBOL_MAP = {
  BTC: 'btcusdt',
  ETH: 'ethusdt',
  SOL: 'solusdt',
  ADA: 'adausdt',
  LINK: 'linkusdt',
};

const STREAMS = Object.values(SYMBOL_MAP).map(s => `${s}@ticker`).join('/');
const WS_URL = `wss://stream.binance.com:9443/stream?streams=${STREAMS}`;

export default function useLivePrices() {
  const [prices, setPrices] = useState({});
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);
  const reconnectTimer = useRef(null);
  const mountedRef = useRef(true);

  // Reverse map: btcusdt -> BTC
  const reverseMap = useRef(
    Object.fromEntries(Object.entries(SYMBOL_MAP).map(([k, v]) => [v, k]))
  );

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        if (mountedRef.current) {
          setConnected(true);
          console.log('[WS] Binance connected');
        }
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          const data = msg.data;
          if (!data || !data.s) return;

          const pair = data.s.toLowerCase(); // e.g. "btcusdt"
          const symbol = reverseMap.current[pair];
          if (!symbol) return;

          setPrices(prev => ({
            ...prev,
            [symbol]: {
              price: parseFloat(data.c),          // Current price
              change24h: parseFloat(data.P),       // Price change percent 24h
              high24h: parseFloat(data.h),         // High 24h
              low24h: parseFloat(data.l),          // Low 24h
              volume: parseFloat(data.v),          // Volume
              quoteVolume: parseFloat(data.q),     // Quote volume
              prevPrice: prev[symbol]?.price || parseFloat(data.c),
              lastUpdate: Date.now(),
            }
          }));
        } catch (e) {
          // ignore parse errors
        }
      };

      ws.onclose = () => {
        if (mountedRef.current) {
          setConnected(false);
          console.log('[WS] Binance disconnected, reconnecting in 3s...');
          reconnectTimer.current = setTimeout(connect, 3000);
        }
      };

      ws.onerror = (err) => {
        console.warn('[WS] Binance error:', err);
        ws.close();
      };

    } catch (e) {
      console.warn('[WS] Failed to connect:', e);
      reconnectTimer.current = setTimeout(connect, 5000);
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    connect();

    return () => {
      mountedRef.current = false;
      clearTimeout(reconnectTimer.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);

  return { prices, connected };
}
