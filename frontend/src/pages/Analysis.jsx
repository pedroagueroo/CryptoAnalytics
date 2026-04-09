import { useState, useEffect } from 'react';
import { getMarketOverview, getAssetAnalysis, MOCK } from '../api/client';
import { MarketStatusBadge, LoadingState, EmptyState } from '../components/Components';
import '../components/Components.css';
import './Analysis.css';

export default function Analysis() {
  const [overview, setOverview] = useState(null);
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const ov = await getMarketOverview() || MOCK.marketOverview;
      setOverview(ov);
      setLoading(false);
    }
    load();
  }, []);

  const selectAsset = async (symbol) => {
    setSelected(symbol);
    const data = await getAssetAnalysis(symbol);
    if (data) {
      setDetail(data);
    } else {
      const mock = overview?.assets?.find(a => a.symbol === symbol);
      setDetail(mock || null);
    }
  };

  if (loading) return <div className="page"><LoadingState /></div>;

  const assets = overview?.assets || [];

  return (
    <div className="page fade-in">
      <h1 className="page-title">Análisis de Mercado</h1>
      <p className="page-subtitle">Indicadores técnicos y clasificación por activo</p>

      {/* Market Summary */}
      <div className="card analysis-summary">
        <div className="card-header">
          <span className="card-title">Estado General</span>
          <MarketStatusBadge status={overview?.market_status} confidence={overview?.market_detail?.confidence} />
        </div>
        <div className="summary-stats">
          <div className="summary-stat">
            <span className="summary-stat-value positive">{overview?.market_detail?.breakdown?.bullish || 0}</span>
            <span className="summary-stat-label">Alcistas</span>
          </div>
          <div className="summary-stat">
            <span className="summary-stat-value negative">{overview?.market_detail?.breakdown?.bearish || 0}</span>
            <span className="summary-stat-label">Bajistas</span>
          </div>
          <div className="summary-stat">
            <span className="summary-stat-value neutral-val">{overview?.market_detail?.breakdown?.lateral || 0}</span>
            <span className="summary-stat-label">Laterales</span>
          </div>
        </div>
      </div>

      <div className="analysis-layout">
        {/* Asset List */}
        <div className="analysis-list">
          <h3 className="section-subtitle">Activos</h3>
          {assets.map(a => (
            <button key={a.symbol} className={`analysis-item ${selected === a.symbol ? 'active' : ''}`} onClick={() => selectAsset(a.symbol)}>
              <div className="analysis-item-main">
                <span className={`trend-dot trend-${a.trend}`}></span>
                <span className="analysis-item-symbol">{a.symbol}</span>
              </div>
              <div className="analysis-item-meta">
                <span className={`badge badge-${a.trend === 'bullish' ? 'bullish' : a.trend === 'bearish' ? 'bearish' : 'lateral'}`} style={{ fontSize: '0.7rem' }}>
                  {a.trend}
                </span>
                <span className={`analysis-item-change ${a.avg_recent_change >= 0 ? 'positive' : 'negative'}`}>
                  {a.avg_recent_change >= 0 ? '+' : ''}{a.avg_recent_change?.toFixed(2)}%
                </span>
              </div>
            </button>
          ))}
        </div>

        {/* Detail Panel */}
        <div className="analysis-detail">
          {!detail ? (
            <EmptyState icon="👈" text="Seleccioná un activo" sub="Click en la lista para ver el análisis detallado" />
          ) : (
            <div className="fade-in">
              <div className="detail-header">
                <h2 className="detail-symbol">{detail.symbol}</h2>
                <span className={`badge badge-${detail.trend === 'bullish' ? 'bullish' : detail.trend === 'bearish' ? 'bearish' : 'lateral'}`}>
                  {detail.trend} (score: {detail.trend_score})
                </span>
              </div>

              <div className="detail-price mono">${Number(detail.current_price).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>

              {/* Indicators */}
              <div className="card detail-section">
                <h3 className="card-title">📊 Indicadores Técnicos</h3>
                <div className="indicator-grid">
                  <div className="indicator-item">
                    <span className="indicator-label">SMA 7</span>
                    <span className="indicator-value mono">{detail.indicators?.sma_7 ? `$${Number(detail.indicators.sma_7).toLocaleString()}` : '—'}</span>
                  </div>
                  <div className="indicator-item">
                    <span className="indicator-label">SMA 21</span>
                    <span className="indicator-value mono">{detail.indicators?.sma_21 ? `$${Number(detail.indicators.sma_21).toLocaleString()}` : '—'}</span>
                  </div>
                  <div className="indicator-item">
                    <span className="indicator-label">RSI (14)</span>
                    <span className={`indicator-value mono ${detail.indicators?.rsi > 70 ? 'negative' : detail.indicators?.rsi < 30 ? 'positive' : ''}`}>
                      {detail.indicators?.rsi ?? '—'}
                    </span>
                  </div>
                  <div className="indicator-item">
                    <span className="indicator-label">RSI Signal</span>
                    <span className="indicator-value">{detail.indicators?.rsi_signal || '—'}</span>
                  </div>
                  <div className="indicator-item">
                    <span className="indicator-label">MA Cross</span>
                    <span className={`indicator-value ${detail.indicators?.ma_cross?.signal?.includes('bull') || detail.indicators?.ma_cross?.signal === 'golden_cross' ? 'positive' : detail.indicators?.ma_cross?.signal?.includes('bear') || detail.indicators?.ma_cross?.signal === 'death_cross' ? 'negative' : ''}`}>
                      {detail.indicators?.ma_cross?.signal || '—'}
                    </span>
                  </div>
                  <div className="indicator-item">
                    <span className="indicator-label">Volatilidad</span>
                    <span className="indicator-value">{detail.volatility || '—'}</span>
                  </div>
                </div>
              </div>

              {/* Levels */}
              <div className="card detail-section">
                <h3 className="card-title">📐 Niveles Clave</h3>
                <div className="levels-bar">
                  <div className="level-marker support">
                    <span className="level-label">Soporte</span>
                    <span className="level-value mono positive">${Number(detail.support).toLocaleString()}</span>
                  </div>
                  <div className="level-marker current">
                    <span className="level-label">Precio</span>
                    <span className="level-value mono">${Number(detail.current_price).toLocaleString()}</span>
                  </div>
                  <div className="level-marker resistance">
                    <span className="level-label">Resistencia</span>
                    <span className="level-value mono negative">${Number(detail.resistance).toLocaleString()}</span>
                  </div>
                </div>
              </div>

              {/* Momentum */}
              <div className="card detail-section">
                <h3 className="card-title">⚡ Momentum</h3>
                <p style={{ color: 'var(--text-secondary)' }}>
                  Momentum: <strong>{detail.momentum}</strong> • Cambio reciente: <strong className={detail.avg_recent_change >= 0 ? 'positive' : 'negative'}>{detail.avg_recent_change >= 0 ? '+' : ''}{detail.avg_recent_change?.toFixed(2)}%</strong>
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
