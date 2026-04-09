import { useState, useEffect } from 'react';
import { getLatestReport, MOCK } from '../api/client';
import { MarketStatusBadge, LoadingState, EmptyState } from '../components/Components';
import '../components/Components.css';
import './Reports.css';

export default function Reports() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const data = await getLatestReport() || MOCK.report;
      setReport(data);
      setLoading(false);
    }
    load();
  }, []);

  if (loading) return <div className="page"><LoadingState /></div>;
  if (!report) return <div className="page"><EmptyState icon="📋" text="Sin reportes" sub="Ejecuta el pipeline para generar el primer informe diario" /></div>;

  const crypto = report.crypto_section || {};
  const stocks = report.stocks_section || {};
  const trading = report.trading_section || {};
  const opps = trading.opportunities || [];
  const forex = trading.forex || [];

  return (
    <div className="page fade-in">
      <div className="report-header">
        <div>
          <h1 className="page-title">Informe Diario</h1>
          <p className="page-subtitle">📅 {report.date}</p>
        </div>
        <MarketStatusBadge status={report.market_status} size="large" />
      </div>

      {/* Summary */}
      <div className="card report-section">
        <h2 className="report-section-title">📊 Resumen del Mercado</h2>
        <p className="report-text">{report.summary}</p>
      </div>

      {/* Crypto */}
      {crypto.assets && crypto.assets.length > 0 && (
        <div className="card report-section">
          <h2 className="report-section-title">🚀 Criptomonedas ({crypto.assets.length})</h2>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Símbolo</th>
                  <th>Precio</th>
                  <th>Tendencia</th>
                  <th>RSI</th>
                  <th>Cambio</th>
                  <th>Soporte</th>
                  <th>Resistencia</th>
                </tr>
              </thead>
              <tbody>
                {crypto.assets.map(c => (
                  <tr key={c.symbol}>
                    <td><strong>{c.symbol}</strong></td>
                    <td className="mono">${Number(c.price).toLocaleString()}</td>
                    <td><span className={`badge badge-${c.trend === 'bullish' ? 'bullish' : c.trend === 'bearish' ? 'bearish' : 'lateral'}`}>{c.trend}</span></td>
                    <td className="mono">{c.rsi ?? '—'}</td>
                    <td className={`mono ${c.change >= 0 ? 'positive' : 'negative'}`}>{c.change >= 0 ? '+' : ''}{c.change?.toFixed(2)}%</td>
                    <td className="mono">${Number(c.support).toLocaleString()}</td>
                    <td className="mono">${Number(c.resistance).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {crypto.top_gainer && <p className="report-highlight">🏆 Top gainer: <strong>{crypto.top_gainer}</strong> | 📉 Top loser: <strong>{crypto.top_loser}</strong></p>}
        </div>
      )}

      {/* Stocks */}
      {stocks.assets && stocks.assets.length > 0 && (
        <div className="card report-section">
          <h2 className="report-section-title">📈 Acciones ({stocks.assets.length})</h2>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr><th>Símbolo</th><th>Precio</th><th>Tendencia</th><th>Cambio</th></tr>
              </thead>
              <tbody>
                {stocks.assets.map(s => (
                  <tr key={s.symbol}>
                    <td><strong>{s.symbol}</strong></td>
                    <td className="mono">${Number(s.price).toLocaleString()}</td>
                    <td><span className={`badge badge-${s.trend === 'bullish' ? 'bullish' : s.trend === 'bearish' ? 'bearish' : 'lateral'}`}>{s.trend}</span></td>
                    <td className={`mono ${s.change >= 0 ? 'positive' : 'negative'}`}>{s.change >= 0 ? '+' : ''}{s.change?.toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Trading Opportunities */}
      <div className="card report-section">
        <h2 className="report-section-title">📉 Oportunidades de Trading ({opps.length})</h2>
        {opps.length > 0 ? (
          <div className="opportunities-grid">
            {opps.map((o, i) => (
              <div key={i} className={`opportunity-card ${o.direction === 'LONG' ? 'opp-long' : 'opp-short'}`}>
                <div className="opp-header">
                  <span className="opp-symbol">{o.symbol}</span>
                  <span className={`badge ${o.direction === 'LONG' ? 'badge-bullish' : 'badge-bearish'}`}>{o.direction}</span>
                </div>
                <div className="opp-details">
                  <div><span className="opp-label">Entry</span><span className="mono">${Number(o.entry_zone).toLocaleString()}</span></div>
                  <div><span className="opp-label">SL</span><span className="mono negative">${Number(o.stop_loss).toLocaleString()}</span></div>
                  <div><span className="opp-label">TP</span><span className="mono positive">${Number(o.take_profit).toLocaleString()}</span></div>
                  {o.risk_reward && <div><span className="opp-label">R:R</span><span className="mono">1:{o.risk_reward}</span></div>}
                </div>
                <div className="opp-reasons">
                  {o.reasons?.map((r, j) => <span key={j} className="opp-reason">• {r}</span>)}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="report-text" style={{ color: 'var(--text-muted)' }}>Sin oportunidades claras detectadas</p>
        )}
      </div>

      {/* Forex */}
      {forex.length > 0 && (
        <div className="card report-section">
          <h2 className="report-section-title">💱 Forex</h2>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>Par</th><th>Precio</th><th>Tendencia</th><th>Cambio</th></tr></thead>
              <tbody>
                {forex.map(f => (
                  <tr key={f.symbol}>
                    <td><strong>{f.symbol}</strong></td>
                    <td className="mono">{Number(f.price).toFixed(4)}</td>
                    <td><span className={`badge badge-${f.trend === 'bullish' ? 'bullish' : f.trend === 'bearish' ? 'bearish' : 'lateral'}`}>{f.trend}</span></td>
                    <td className={`mono ${f.change >= 0 ? 'positive' : 'negative'}`}>{f.change >= 0 ? '+' : ''}{f.change?.toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Risks */}
      <div className="card report-section report-risks">
        <h2 className="report-section-title">⚠️ Riesgos</h2>
        <p className="report-text">{report.risks}</p>
      </div>

      {/* Insight */}
      <div className="card report-section report-insight">
        <h2 className="report-section-title">📌 Insight del Día</h2>
        <p className="report-text">{report.insight}</p>
      </div>
    </div>
  );
}
