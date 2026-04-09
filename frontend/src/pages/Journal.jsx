import { useState, useEffect } from 'react';
import { getTrades, getTradeStats, createTrade, updateTrade, deleteTrade, MOCK } from '../api/client';
import { StatCard, LoadingState, EmptyState } from '../components/Components';
import '../components/Components.css';
import './Journal.css';

export default function Journal() {
  const [trades, setTrades] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [closingId, setClosingId] = useState(null);
  const [closePrice, setClosePrice] = useState('');
  const [form, setForm] = useState({ symbol: '', trade_type: 'long', entry_price: '', stop_loss: '', take_profit: '', notes: '' });

  const loadData = async () => {
    const [t, s] = await Promise.all([getTrades(), getTradeStats()]);
    setTrades(t || MOCK.trades);
    setStats(s || MOCK.tradeStats);
    setLoading(false);
  };

  useEffect(() => { loadData(); }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const data = {
      symbol: form.symbol,
      trade_type: form.trade_type,
      entry_price: parseFloat(form.entry_price),
      stop_loss: form.stop_loss ? parseFloat(form.stop_loss) : null,
      take_profit: form.take_profit ? parseFloat(form.take_profit) : null,
      notes: form.notes || null,
    };
    const result = await createTrade(data);
    if (result) {
      setShowForm(false);
      setForm({ symbol: '', trade_type: 'long', entry_price: '', stop_loss: '', take_profit: '', notes: '' });
      loadData();
    }
  };

  const handleClose = async (id) => {
    if (!closePrice) return;
    const result = await updateTrade(id, { exit_price: parseFloat(closePrice) });
    if (result) {
      setClosingId(null);
      setClosePrice('');
      loadData();
    }
  };

  const handleDelete = async (id) => {
    if (confirm('¿Eliminar esta operación?')) {
      await deleteTrade(id);
      loadData();
    }
  };

  if (loading) return <div className="page"><LoadingState /></div>;

  const openTrades = (trades || []).filter(t => t.status === 'open');
  const closedTrades = (trades || []).filter(t => t.status === 'closed');

  return (
    <div className="page fade-in">
      <div className="journal-header">
        <div>
          <h1 className="page-title">Trading Journal</h1>
          <p className="page-subtitle">Registro y seguimiento de tus operaciones</p>
        </div>
        <button className="btn btn-success" onClick={() => setShowForm(!showForm)}>
          {showForm ? '✕ Cancelar' : '+ Nueva Operación'}
        </button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid-4" style={{ marginBottom: 28 }}>
          <StatCard icon="📊" label="Total Trades" value={stats.total_trades} color="blue" />
          <StatCard icon="🎯" label="Win Rate" value={stats.win_rate != null ? `${stats.win_rate}%` : '—'} color="green" />
          <StatCard icon="💰" label="P&L Total" value={stats.total_pnl != null ? `$${stats.total_pnl.toLocaleString()}` : '—'} color={stats.total_pnl >= 0 ? 'green' : 'red'} />
          <StatCard icon="📈" label="ROI Promedio" value={stats.avg_pnl_percent != null ? `${stats.avg_pnl_percent}%` : '—'} color="purple" />
        </div>
      )}

      {/* New Trade Form */}
      {showForm && (
        <div className="card journal-form fade-in" style={{ marginBottom: 28 }}>
          <h3 className="card-title" style={{ marginBottom: 16 }}>📝 Nueva Operación</h3>
          <form onSubmit={handleSubmit}>
            <div className="form-row">
              <div className="form-group">
                <label>Símbolo</label>
                <input type="text" placeholder="BTC, ETH, AAPL..." value={form.symbol} onChange={e => setForm({ ...form, symbol: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Tipo</label>
                <select value={form.trade_type} onChange={e => setForm({ ...form, trade_type: e.target.value })}>
                  <option value="long">🟢 Long</option>
                  <option value="short">🔴 Short</option>
                </select>
              </div>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label>Precio de Entrada</label>
                <input type="number" step="any" placeholder="0.00" value={form.entry_price} onChange={e => setForm({ ...form, entry_price: e.target.value })} required />
              </div>
              <div className="form-group">
                <label>Stop Loss</label>
                <input type="number" step="any" placeholder="0.00" value={form.stop_loss} onChange={e => setForm({ ...form, stop_loss: e.target.value })} />
              </div>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label>Take Profit</label>
                <input type="number" step="any" placeholder="0.00" value={form.take_profit} onChange={e => setForm({ ...form, take_profit: e.target.value })} />
              </div>
              <div className="form-group">
                <label>Notas</label>
                <input type="text" placeholder="Razón del trade..." value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} />
              </div>
            </div>
            <button type="submit" className="btn btn-primary" style={{ marginTop: 8 }}>Registrar Operación</button>
          </form>
        </div>
      )}

      {/* Open Trades */}
      <section className="journal-section">
        <h2 className="section-title"><span>🟢</span> Operaciones Abiertas ({openTrades.length})</h2>
        {openTrades.length > 0 ? (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr><th>Símbolo</th><th>Tipo</th><th>Entry</th><th>SL</th><th>TP</th><th>Notas</th><th>Fecha</th><th>Acciones</th></tr>
              </thead>
              <tbody>
                {openTrades.map(t => (
                  <tr key={t.id}>
                    <td><strong>{t.symbol}</strong></td>
                    <td><span className={`badge ${t.trade_type === 'long' ? 'badge-bullish' : 'badge-bearish'}`}>{t.trade_type}</span></td>
                    <td className="mono">${Number(t.entry_price).toLocaleString()}</td>
                    <td className="mono">{t.stop_loss ? `$${Number(t.stop_loss).toLocaleString()}` : '—'}</td>
                    <td className="mono">{t.take_profit ? `$${Number(t.take_profit).toLocaleString()}` : '—'}</td>
                    <td style={{ maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis' }}>{t.notes || '—'}</td>
                    <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{new Date(t.opened_at).toLocaleDateString()}</td>
                    <td>
                      {closingId === t.id ? (
                        <div style={{ display: 'flex', gap: 4, alignItems: 'center' }}>
                          <input type="number" step="any" placeholder="Exit price" value={closePrice} onChange={e => setClosePrice(e.target.value)} style={{ width: 100, padding: '4px 8px', fontSize: '0.82rem' }} />
                          <button className="btn btn-sm btn-success" onClick={() => handleClose(t.id)}>✓</button>
                          <button className="btn btn-sm btn-ghost" onClick={() => { setClosingId(null); setClosePrice(''); }}>✕</button>
                        </div>
                      ) : (
                        <div style={{ display: 'flex', gap: 4 }}>
                          <button className="btn btn-sm btn-primary" onClick={() => setClosingId(t.id)}>Cerrar</button>
                          <button className="btn btn-sm btn-danger" onClick={() => handleDelete(t.id)}>🗑</button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState icon="📭" text="Sin operaciones abiertas" />}
      </section>

      {/* Closed Trades */}
      <section className="journal-section">
        <h2 className="section-title"><span>📊</span> Historial ({closedTrades.length})</h2>
        {closedTrades.length > 0 ? (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr><th>Símbolo</th><th>Tipo</th><th>Entry</th><th>Exit</th><th>P&L</th><th>ROI</th><th>Notas</th><th>Fecha</th></tr>
              </thead>
              <tbody>
                {closedTrades.map(t => (
                  <tr key={t.id}>
                    <td><strong>{t.symbol}</strong></td>
                    <td><span className={`badge ${t.trade_type === 'long' ? 'badge-bullish' : 'badge-bearish'}`}>{t.trade_type}</span></td>
                    <td className="mono">${Number(t.entry_price).toLocaleString()}</td>
                    <td className="mono">${Number(t.exit_price).toLocaleString()}</td>
                    <td className={`mono ${t.pnl >= 0 ? 'positive' : 'negative'}`}>
                      {t.pnl >= 0 ? '+' : ''}${Number(t.pnl).toLocaleString()}
                    </td>
                    <td className={`mono ${t.pnl_percent >= 0 ? 'positive' : 'negative'}`}>
                      {t.pnl_percent >= 0 ? '+' : ''}{Number(t.pnl_percent).toFixed(2)}%
                    </td>
                    <td style={{ maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis' }}>{t.notes || '—'}</td>
                    <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{new Date(t.opened_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState icon="📊" text="Sin operaciones cerradas" />}
      </section>
    </div>
  );
}
