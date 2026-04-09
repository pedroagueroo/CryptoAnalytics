export function MarketStatusBadge({ status, confidence, size = 'normal' }) {
  const statusMap = {
    bullish: { label: '🟢 ALCISTA', cls: 'badge-bullish' },
    bearish: { label: '🔴 BAJISTA', cls: 'badge-bearish' },
    lateral: { label: '🟡 LATERAL', cls: 'badge-lateral' },
  };
  const info = statusMap[status] || statusMap.lateral;

  return (
    <div className={`market-status-badge ${size}`}>
      <span className={`badge ${info.cls}`}>{info.label}</span>
      {confidence && (
        <span className="confidence-label">
          Confianza: <strong>{confidence}</strong>
        </span>
      )}
    </div>
  );
}

export function PriceCard({ symbol, price, change, trend, type = 'crypto' }) {
  const trendCls = trend === 'bullish' ? 'bullish' : trend === 'bearish' ? 'bearish' : 'lateral';
  const changeVal = change || 0;
  const isPositive = changeVal >= 0;

  const formatPrice = (p) => {
    if (!p) return '—';
    if (p < 1) return `$${p.toFixed(4)}`;
    if (p < 100) return `$${p.toFixed(2)}`;
    return `$${p.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  return (
    <div className={`card price-card price-card-${trendCls}`}>
      <div className="price-card-header">
        <div className="price-symbol-group">
          <span className="price-type-dot" data-type={type}></span>
          <span className="price-symbol">{symbol}</span>
        </div>
        <span className={`badge badge-${trendCls}`} style={{ fontSize: '0.7rem', padding: '2px 8px' }}>
          {trend}
        </span>
      </div>
      <div className="price-value mono">{formatPrice(price)}</div>
      <div className={`price-change ${isPositive ? 'positive' : 'negative'}`}>
        {isPositive ? '▲' : '▼'} {Math.abs(changeVal).toFixed(2)}%
      </div>
    </div>
  );
}

export function PredictionBar({ probUp, probDown, probLateral }) {
  return (
    <div className="prediction-bar-container">
      <div className="prediction-bar">
        <div className="prediction-segment up" style={{ width: `${probUp}%` }}></div>
        <div className="prediction-segment lateral" style={{ width: `${probLateral}%` }}></div>
        <div className="prediction-segment down" style={{ width: `${probDown}%` }}></div>
      </div>
      <div className="prediction-labels">
        <span className="positive">↑ {probUp}%</span>
        <span className="neutral-val">→ {probLateral}%</span>
        <span className="negative">↓ {probDown}%</span>
      </div>
    </div>
  );
}

export function StatCard({ icon, label, value, subtext, color = 'blue' }) {
  return (
    <div className={`card stat-card stat-card-${color}`}>
      <div className="stat-icon">{icon}</div>
      <div className="stat-info">
        <div className="stat-value">{value ?? '—'}</div>
        <div className="stat-label">{label}</div>
        {subtext && <div className="stat-subtext">{subtext}</div>}
      </div>
    </div>
  );
}

export function LoadingState() {
  return (
    <div className="empty-state fade-in">
      <div className="empty-state-icon">⏳</div>
      <div className="empty-state-text">Cargando datos...</div>
    </div>
  );
}

export function EmptyState({ icon = '📭', text = 'No hay datos disponibles', sub = '' }) {
  return (
    <div className="empty-state fade-in">
      <div className="empty-state-icon">{icon}</div>
      <div className="empty-state-text">{text}</div>
      {sub && <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{sub}</p>}
    </div>
  );
}
