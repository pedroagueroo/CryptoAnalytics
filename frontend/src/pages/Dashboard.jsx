import { useState, useEffect } from 'react';
import { getMarketOverview, getTodayPredictions, getTradeStats, MOCK } from '../api/client';
import { MarketStatusBadge, PredictionBar, StatCard, LoadingState } from '../components/Components';
import useLivePrices from '../hooks/useLivePrices';
import '../components/Components.css';
import './Dashboard.css';

// Live Price Card with real-time updates
function LivePriceCard({ symbol, dbPrice, dbChange, trend, type = 'crypto', liveData }) {
  const trendCls = trend === 'bullish' ? 'bullish' : trend === 'bearish' ? 'bearish' : 'lateral';

  // Use live data if available, otherwise DB data
  const price = liveData?.price || dbPrice;
  const change = liveData?.change24h ?? dbChange ?? 0;
  const isPositive = change >= 0;

  // Determine flash direction
  const flashClass = liveData?.price && liveData?.prevPrice
    ? liveData.price > liveData.prevPrice ? 'flash-up' : liveData.price < liveData.prevPrice ? 'flash-down' : ''
    : '';

  const formatPrice = (p) => {
    if (!p) return '---';
    if (p < 1) return `$${p.toFixed(4)}`;
    if (p < 100) return `$${p.toFixed(2)}`;
    return `$${p.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  return (
    <div className={`card price-card price-card-${trendCls} ${flashClass}`}>
      <div className="price-card-header">
        <div className="price-symbol-group">
          <span className="price-type-dot" data-type={type}></span>
          <span className="price-symbol">{symbol}</span>
          {liveData && <span className="live-dot pulse"></span>}
        </div>
        <span className={`badge badge-${trendCls}`} style={{ fontSize: '0.7rem', padding: '2px 8px' }}>
          {trend || 'live'}
        </span>
      </div>
      <div className={`price-value mono ${flashClass}`}>{formatPrice(price)}</div>
      <div className={`price-change ${isPositive ? 'positive' : 'negative'}`}>
        {isPositive ? '▲' : '▼'} {Math.abs(change).toFixed(2)}%
      </div>
      {liveData && (
        <div className="price-live-meta">
          <span className="mono" style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
            H: {formatPrice(liveData.high24h)} &middot; L: {formatPrice(liveData.low24h)}
          </span>
        </div>
      )}
    </div>
  );
}

export default function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [predictions, setPredictions] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const { prices: livePrices, connected: wsConnected } = useLivePrices();

  useEffect(() => {
    async function load() {
      const [ov, pred, st] = await Promise.all([
        getMarketOverview(),
        getTodayPredictions(),
        getTradeStats(),
      ]);
      setOverview(ov || MOCK.marketOverview);
      setPredictions(pred || MOCK.predictions);
      setStats(st || MOCK.tradeStats);
      setLoading(false);
    }
    load();
  }, []);

  if (loading) return <div className="page"><LoadingState /></div>;

  const { market_status, market_detail, assets } = overview;
  const breakdown = market_detail?.breakdown || {};

  // Separate assets by type
  const cryptos = assets?.filter(a => ['BTC','ETH','SOL','ADA','LINK'].includes(a.symbol)) || [];
  const stocks = assets?.filter(a => ['AAPL','MSFT','GOOGL','AMZN','TSLA','NVDA','META'].includes(a.symbol)) || [];
  const forex = assets?.filter(a => a.symbol.includes('/')) || [];

  // Top movers
  const sorted = [...(assets || [])].filter(a => a.avg_recent_change != null).sort((a, b) => b.avg_recent_change - a.avg_recent_change);
  const topGainer = sorted[0];
  const topLoser = sorted[sorted.length - 1];

  return (
    <div className="page fade-in">
      {/* Header */}
      <div className="dashboard-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Resumen general del mercado &bull; {new Date().toLocaleDateString('es-AR', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}</p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <MarketStatusBadge status={market_status} confidence={market_detail?.confidence} size="large" />
          <div className={`ws-status ${wsConnected ? 'ws-connected' : 'ws-disconnected'}`}>
            <span className={`status-dot ${wsConnected ? 'online pulse' : 'offline'}`}></span>
            <span className="ws-label">{wsConnected ? 'LIVE' : 'OFFLINE'}</span>
          </div>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid-4" style={{ marginBottom: 28 }}>
        <StatCard icon="📊" label="Activos Analizados" value={breakdown.total || overview.total_analyzed} color="blue" />
        <StatCard icon="🟢" label="Alcistas" value={breakdown.bullish} subtext={`${breakdown.total ? Math.round(breakdown.bullish / breakdown.total * 100) : 0}% del total`} color="green" />
        <StatCard icon="🔴" label="Bajistas" value={breakdown.bearish} subtext={`${breakdown.total ? Math.round(breakdown.bearish / breakdown.total * 100) : 0}% del total`} color="red" />
        <StatCard icon="🟡" label="Laterales" value={breakdown.lateral} subtext={`${breakdown.total ? Math.round(breakdown.lateral / breakdown.total * 100) : 0}% del total`} color="yellow" />
      </div>

      {/* Top Movers */}
      {topGainer && topLoser && (
        <div className="grid-2" style={{ marginBottom: 28 }}>
          <div className="card top-mover-card gainer">
            <div className="top-mover-label">🏆 Top Gainer</div>
            <div className="top-mover-symbol">{topGainer.symbol}</div>
            <div className="top-mover-change positive">+{topGainer.avg_recent_change?.toFixed(2)}%</div>
          </div>
          <div className="card top-mover-card loser">
            <div className="top-mover-label">📉 Top Loser</div>
            <div className="top-mover-symbol">{topLoser.symbol}</div>
            <div className="top-mover-change negative">{topLoser.avg_recent_change?.toFixed(2)}%</div>
          </div>
        </div>
      )}

      {/* Crypto Section - LIVE */}
      <section className="dashboard-section">
        <h2 className="section-title">
          <span>🚀</span> Criptomonedas
          {wsConnected && <span className="section-live-tag">EN VIVO</span>}
        </h2>
        <div className="grid-3">
          {(cryptos.length > 0 ? cryptos : Object.keys(livePrices).length > 0 ? Object.keys(livePrices).map(s => ({ symbol: s })) : []).map(a => (
            <LivePriceCard
              key={a.symbol}
              symbol={a.symbol}
              dbPrice={a.current_price}
              dbChange={a.avg_recent_change}
              trend={a.trend}
              type="crypto"
              liveData={livePrices[a.symbol]}
            />
          ))}
        </div>
      </section>

      {/* Stocks Section */}
      {stocks.length > 0 && (
        <section className="dashboard-section">
          <h2 className="section-title"><span>📈</span> Acciones</h2>
          <div className="grid-3">
            {stocks.map(a => (
              <LivePriceCard key={a.symbol} symbol={a.symbol} dbPrice={a.current_price} dbChange={a.avg_recent_change} trend={a.trend} type="stock" />
            ))}
          </div>
        </section>
      )}

      {/* Forex Section */}
      {forex.length > 0 && (
        <section className="dashboard-section">
          <h2 className="section-title"><span>💱</span> Forex</h2>
          <div className="grid-3">
            {forex.map(a => (
              <LivePriceCard key={a.symbol} symbol={a.symbol} dbPrice={a.current_price} dbChange={a.avg_recent_change} trend={a.trend} type="forex" />
            ))}
          </div>
        </section>
      )}

      {/* Predictions Preview */}
      {predictions && predictions.length > 0 && (
        <section className="dashboard-section">
          <h2 className="section-title"><span>🔮</span> Predicciones del Dia</h2>
          <div className="predictions-grid">
            {predictions.slice(0, 6).map(p => (
              <div key={p.id || p.symbol} className="card prediction-card">
                <div className="prediction-card-header">
                  <span className="price-symbol">{p.symbol}</span>
                  <span className={`badge badge-${p.direction === 'up' ? 'bullish' : p.direction === 'down' ? 'bearish' : 'lateral'}`}>
                    {p.direction === 'up' ? '↑' : p.direction === 'down' ? '↓' : '→'} {p.confidence}
                  </span>
                </div>
                {/* Show live price if available */}
                {livePrices[p.symbol] ? (
                  <div className="mono" style={{ fontSize: '0.85rem', color: 'var(--green)', marginBottom: 10 }}>
                    ${livePrices[p.symbol].price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} <span className="live-dot pulse" style={{ display: 'inline-block' }}></span>
                  </div>
                ) : p.current_price ? (
                  <div className="mono" style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 10 }}>${Number(p.current_price).toLocaleString()}</div>
                ) : null}
                <PredictionBar probUp={p.prob_up} probDown={p.prob_down} probLateral={p.prob_lateral} />
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Journal Stats */}
      {stats && (
        <section className="dashboard-section">
          <h2 className="section-title"><span>📓</span> Tu Trading Journal</h2>
          <div className="grid-4">
            <StatCard icon="📊" label="Total Trades" value={stats.total_trades} color="blue" />
            <StatCard icon="🟢" label="Win Rate" value={stats.win_rate != null ? `${stats.win_rate}%` : '---'} color="green" />
            <StatCard icon="💰" label="P&L Total" value={stats.total_pnl != null ? `$${stats.total_pnl.toLocaleString()}` : '---'} color={stats.total_pnl >= 0 ? 'green' : 'red'} />
            <StatCard icon="📈" label="ROI Promedio" value={stats.avg_pnl_percent != null ? `${stats.avg_pnl_percent}%` : '---'} color="purple" />
          </div>
        </section>
      )}
    </div>
  );
}
