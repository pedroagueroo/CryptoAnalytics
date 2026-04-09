/**
 * API Client - Communicates with the FastAPI backend
 * Falls back to mock data when backend is unavailable
 */

const API_BASE = 'http://localhost:8000';

async function request(endpoint, options = {}) {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 2000);
    const response = await fetch(`${API_BASE}${endpoint}`, {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      signal: controller.signal,
      ...options,
    });
    clearTimeout(timeoutId);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
  } catch (error) {
    console.warn(`[API] ${endpoint} failed:`, error.message);
    return null;
  }
}

// ---- Market Data ----
export async function getMarketData(assetType = null) {
  const params = assetType ? `?asset_type=${assetType}` : '';
  return await request(`/market-data/${params}`);
}

export async function getMarketDataBySymbol(symbol, days = 7) {
  return await request(`/market-data/${symbol}?days=${days}`);
}

// ---- Analysis ----
export async function getMarketOverview() {
  return await request('/analysis/overview');
}

export async function getAssetAnalysis(symbol, days = 30) {
  return await request(`/analysis/${symbol}?days=${days}`);
}

export async function runAnalysis() {
  return await request('/analysis/run', { method: 'POST' });
}

// ---- Predictions ----
export async function getTodayPredictions() {
  return await request('/predictions/today');
}

export async function getPredictionsBySymbol(symbol, days = 7) {
  return await request(`/predictions/${symbol}?days=${days}`);
}

// ---- Reports ----
export async function getLatestReport() {
  return await request('/reports/latest');
}

export async function getReports(limit = 10) {
  return await request(`/reports/?limit=${limit}`);
}

export async function getReportByDate(date) {
  return await request(`/reports/${date}`);
}

// ---- Trades ----
export async function getTrades(status = null) {
  const params = status ? `?status=${status}` : '';
  return await request(`/trades/${params}`);
}

export async function getTradeStats() {
  return await request('/trades/stats');
}

export async function createTrade(tradeData) {
  return await request('/trades/', { method: 'POST', body: JSON.stringify(tradeData) });
}

export async function updateTrade(id, tradeData) {
  return await request(`/trades/${id}`, { method: 'PATCH', body: JSON.stringify(tradeData) });
}

export async function deleteTrade(id) {
  return await request(`/trades/${id}`, { method: 'DELETE' });
}

// ---- System ----
export async function getHealth() {
  return await request('/health');
}

export async function runPipeline() {
  return await request('/pipeline/run', { method: 'POST' });
}

// ---- Mock Data ----
export const MOCK = {
  marketOverview: {
    market_status: 'bullish',
    market_detail: {
      status: 'bullish',
      confidence: 'medium',
      breakdown: { bullish: 8, bearish: 3, lateral: 5, total: 16 },
    },
    assets: [
      { symbol: 'BTC', current_price: 97234.56, trend: 'bullish', trend_score: 4, momentum: 'up', avg_recent_change: 3.24, indicators: { sma_7: 96100, sma_21: 94500, rsi: 62.5, rsi_signal: 'bullish_zone', ma_cross: { signal: 'bullish', spread_pct: 1.69 } }, support: 93200, resistance: 99500, volatility: 'medium', volatility_detail: { cv: 4.2, daily_range_pct: 2.8 } },
      { symbol: 'ETH', current_price: 3842.18, trend: 'bullish', trend_score: 3, momentum: 'up', avg_recent_change: 2.11, indicators: { sma_7: 3790, sma_21: 3680, rsi: 58.3, rsi_signal: 'neutral', ma_cross: { signal: 'bullish', spread_pct: 2.99 } }, support: 3550, resistance: 4100, volatility: 'medium', volatility_detail: { cv: 5.1, daily_range_pct: 3.2 } },
      { symbol: 'SOL', current_price: 185.42, trend: 'lateral', trend_score: 1, momentum: 'neutral', avg_recent_change: 0.54, indicators: { sma_7: 183, sma_21: 181, rsi: 51.2, rsi_signal: 'neutral', ma_cross: { signal: 'bullish', spread_pct: 1.1 } }, support: 172, resistance: 198, volatility: 'high', volatility_detail: { cv: 8.3, daily_range_pct: 5.1 } },
      { symbol: 'ADA', current_price: 0.6821, trend: 'bearish', trend_score: -3, momentum: 'down', avg_recent_change: -1.85, indicators: { sma_7: 0.695, sma_21: 0.712, rsi: 38.7, rsi_signal: 'bearish_zone', ma_cross: { signal: 'bearish', spread_pct: -2.39 } }, support: 0.62, resistance: 0.75, volatility: 'medium', volatility_detail: { cv: 4.8, daily_range_pct: 3.5 } },
      { symbol: 'LINK', current_price: 18.45, trend: 'bullish', trend_score: 3, momentum: 'up', avg_recent_change: 4.12, indicators: { sma_7: 17.8, sma_21: 16.9, rsi: 64.8, rsi_signal: 'bullish_zone', ma_cross: { signal: 'golden_cross', spread_pct: 5.33 } }, support: 16.2, resistance: 20.5, volatility: 'high', volatility_detail: { cv: 9.1, daily_range_pct: 5.8 } },
      { symbol: 'AAPL', current_price: 213.45, trend: 'lateral', trend_score: 1, momentum: 'neutral', avg_recent_change: 0.32, indicators: { sma_7: 212, sma_21: 210, rsi: 52.1, rsi_signal: 'neutral', ma_cross: { signal: 'bullish', spread_pct: 0.95 } }, support: 205, resistance: 220, volatility: 'low', volatility_detail: { cv: 2.1, daily_range_pct: 1.2 } },
      { symbol: 'NVDA', current_price: 142.87, trend: 'bullish', trend_score: 4, momentum: 'strong_up', avg_recent_change: 5.67, indicators: { sma_7: 138, sma_21: 132, rsi: 71.3, rsi_signal: 'overbought', ma_cross: { signal: 'bullish', spread_pct: 4.55 } }, support: 128, resistance: 155, volatility: 'high', volatility_detail: { cv: 7.8, daily_range_pct: 4.9 } },
      { symbol: 'TSLA', current_price: 278.34, trend: 'bearish', trend_score: -4, momentum: 'strong_down', avg_recent_change: -6.12, indicators: { sma_7: 290, sma_21: 305, rsi: 28.5, rsi_signal: 'oversold', ma_cross: { signal: 'death_cross', spread_pct: -4.92 } }, support: 255, resistance: 310, volatility: 'high', volatility_detail: { cv: 11.2, daily_range_pct: 6.3 } },
      { symbol: 'EUR/USD', current_price: 1.0842, trend: 'lateral', trend_score: 0, momentum: 'neutral', avg_recent_change: 0.05, indicators: { sma_7: 1.083, sma_21: 1.082, rsi: 49.8, rsi_signal: 'neutral', ma_cross: { signal: 'neutral', spread_pct: 0.09 } }, support: 1.075, resistance: 1.095, volatility: 'low', volatility_detail: { cv: 0.8, daily_range_pct: 0.4 } },
    ],
    total_analyzed: 16,
  },
  predictions: [
    { id: 1, symbol: 'BTC', prob_up: 58.24, prob_down: 15.32, prob_lateral: 26.44, direction: 'up', confidence: 'medium', confidence_score: 62, timeframe: 'short', current_price: 97234.56, support: 93200, resistance: 99500, justification: 'Tendencia alcista confirmada con RSI en zona bullish y MA cross positivo.', scenario_main: 'Escenario alcista (58.2% prob). BTC con presión compradora. Objetivo: resistencia en $99,500.', scenario_alt: 'Escenario alternativo bajista (15.3%): Si BTC pierde $93,200.', model_version: 'rules_v2', created_at: new Date().toISOString() },
    { id: 2, symbol: 'ETH', prob_up: 52.18, prob_down: 18.45, prob_lateral: 29.37, direction: 'up', confidence: 'low', confidence_score: 45, timeframe: 'short', current_price: 3842.18, support: 3550, resistance: 4100, justification: 'Sesgo alcista leve. MA cross bullish pero RSI neutral.', model_version: 'rules_v2', created_at: new Date().toISOString() },
    { id: 3, symbol: 'SOL', prob_up: 32.54, prob_down: 28.12, prob_lateral: 39.34, direction: 'lateral', confidence: 'low', confidence_score: 28, timeframe: 'short', current_price: 185.42, support: 172, resistance: 198, justification: 'Sin señal clara. Alta volatilidad.', model_version: 'rules_v2', created_at: new Date().toISOString() },
    { id: 4, symbol: 'NVDA', prob_up: 61.45, prob_down: 18.22, prob_lateral: 20.33, direction: 'up', confidence: 'high', confidence_score: 78, timeframe: 'short', current_price: 142.87, support: 128, resistance: 155, justification: 'Momentum fuerte alcista. RSI sobrecomprado pero en tendencia fuerte.', model_version: 'rules_v2', created_at: new Date().toISOString() },
    { id: 5, symbol: 'TSLA', prob_up: 12.88, prob_down: 62.34, prob_lateral: 24.78, direction: 'down', confidence: 'high', confidence_score: 75, timeframe: 'short', current_price: 278.34, support: 255, resistance: 310, justification: 'Death cross confirmado. RSI oversold pero momentum bajista fuerte.', model_version: 'rules_v2', created_at: new Date().toISOString() },
    { id: 6, symbol: 'LINK', prob_up: 55.32, prob_down: 20.18, prob_lateral: 24.50, direction: 'up', confidence: 'medium', confidence_score: 58, timeframe: 'short', current_price: 18.45, support: 16.2, resistance: 20.5, justification: 'Golden cross detectado. Alta volatilidad amplifica señal.', model_version: 'rules_v2', created_at: new Date().toISOString() },
  ],
  trades: [
    { id: 1, symbol: 'BTC', trade_type: 'long', entry_price: 94500, stop_loss: 92000, take_profit: 100000, exit_price: 97200, status: 'closed', pnl: 2700, pnl_percent: 2.857, notes: 'Buen entry en pullback', opened_at: '2026-04-05T10:30:00Z', closed_at: '2026-04-08T14:20:00Z' },
    { id: 2, symbol: 'ETH', trade_type: 'long', entry_price: 3680, stop_loss: 3550, take_profit: 4000, exit_price: null, status: 'open', pnl: null, pnl_percent: null, notes: 'Entry en soporte', opened_at: '2026-04-08T09:00:00Z', closed_at: null },
    { id: 3, symbol: 'TSLA', trade_type: 'short', entry_price: 305, stop_loss: 315, take_profit: 265, exit_price: 278, status: 'closed', pnl: 27, pnl_percent: 8.852, notes: 'Short en death cross', opened_at: '2026-04-03T15:00:00Z', closed_at: '2026-04-07T11:30:00Z' },
    { id: 4, symbol: 'NVDA', trade_type: 'long', entry_price: 135, stop_loss: 128, take_profit: 155, exit_price: null, status: 'open', pnl: null, pnl_percent: null, notes: 'Momentum play', opened_at: '2026-04-09T08:00:00Z', closed_at: null },
  ],
  tradeStats: { total_trades: 4, open_trades: 2, closed_trades: 2, win_rate: 100, total_pnl: 2727, avg_pnl_percent: 5.85, best_trade: 2700, worst_trade: 27 },
  report: {
    id: 1, date: new Date().toISOString().split('T')[0], market_status: 'bullish',
    summary: 'Estado general: ALCISTA (confianza: medium). De 16 activos analizados: 8 alcistas, 3 bajistas, 5 laterales. Cambio promedio reciente: +1.54%.',
    crypto_section: { assets: [
      { symbol: 'BTC', price: 97234.56, trend: 'bullish', rsi: 62.5, change: 3.24, support: 93200, resistance: 99500 },
      { symbol: 'ETH', price: 3842.18, trend: 'bullish', rsi: 58.3, change: 2.11, support: 3550, resistance: 4100 },
      { symbol: 'SOL', price: 185.42, trend: 'lateral', rsi: 51.2, change: 0.54, support: 172, resistance: 198 },
      { symbol: 'ADA', price: 0.6821, trend: 'bearish', rsi: 38.7, change: -1.85, support: 0.62, resistance: 0.75 },
      { symbol: 'LINK', price: 18.45, trend: 'bullish', rsi: 64.8, change: 4.12, support: 16.2, resistance: 20.5 },
    ], top_gainer: 'LINK', top_loser: 'ADA' },
    stocks_section: { assets: [
      { symbol: 'AAPL', price: 213.45, trend: 'lateral', change: 0.32 },
      { symbol: 'NVDA', price: 142.87, trend: 'bullish', change: 5.67 },
      { symbol: 'TSLA', price: 278.34, trend: 'bearish', change: -6.12 },
    ] },
    trading_section: { opportunities: [
      { symbol: 'NVDA', direction: 'LONG', confidence: 'high', reasons: ['Tendencia alcista (score: 4)', 'MA cross: bullish'], entry_zone: 142.87, stop_loss: 128, take_profit: 155, risk_reward: 1.82 },
      { symbol: 'LINK', direction: 'LONG', confidence: 'high', reasons: ['Golden cross detectado', 'RSI favorable'], entry_zone: 18.45, stop_loss: 16.2, take_profit: 20.5, risk_reward: 0.91 },
    ], forex: [
      { symbol: 'EUR/USD', price: 1.0842, trend: 'lateral', change: 0.05 },
    ] },
    risks: 'Alta volatilidad en: SOL, LINK, NVDA, TSLA. Momentum fuertemente bajista en: TSLA. RSI sobrecomprado (posible corrección): NVDA. Death cross detectado en: TSLA.',
    insight: 'Sesgo alcista moderado. Confirmar con volumen antes de tomar posiciones. Priorizar activos con RSI neutral y MA cross bullish. Golden cross en 1 activo(s) - señal alcista fuerte. Death cross en 1 activo(s) - señal bajista fuerte.',
    created_at: new Date().toISOString(),
  },
};
