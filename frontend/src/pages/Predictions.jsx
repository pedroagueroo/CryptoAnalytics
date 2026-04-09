import { useState, useEffect } from 'react';
import { getTodayPredictions, MOCK } from '../api/client';
import { PredictionBar, LoadingState, EmptyState } from '../components/Components';
import '../components/Components.css';
import './Predictions.css';

export default function Predictions() {
  const [predictions, setPredictions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    async function load() {
      const data = await getTodayPredictions() || MOCK.predictions;
      setPredictions(data);
      setLoading(false);
    }
    load();
  }, []);

  if (loading) return <div className="page"><LoadingState /></div>;
  if (!predictions || predictions.length === 0) return <div className="page"><EmptyState icon="🔮" text="Sin predicciones" sub="Ejecuta el pipeline para generar predicciones" /></div>;

  const filtered = filter === 'all' ? predictions : predictions.filter(p => p.timeframe === filter);

  return (
    <div className="page fade-in">
      <h1 className="page-title">Predicciones</h1>
      <p className="page-subtitle">Probabilidades de movimiento generadas por el motor de análisis v2</p>

      {/* Filters */}
      <div className="prediction-filters">
        <button className={`btn btn-sm ${filter === 'all' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setFilter('all')}>Todas</button>
        <button className={`btn btn-sm ${filter === 'short' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setFilter('short')}>Corto Plazo</button>
        <button className={`btn btn-sm ${filter === 'medium' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setFilter('medium')}>Mediano Plazo</button>
      </div>

      {/* Predictions Table */}
      <div className="predictions-list">
        {filtered.map(p => (
          <div key={p.id || `${p.symbol}-${p.timeframe}`} className="card prediction-detail-card fade-in">
            <div className="pred-header">
              <div className="pred-info">
                <span className="pred-symbol">{p.symbol}</span>
                <span className={`badge badge-${p.direction === 'up' ? 'bullish' : p.direction === 'down' ? 'bearish' : 'lateral'}`}>
                  {p.direction === 'up' ? '↑ Alcista' : p.direction === 'down' ? '↓ Bajista' : '→ Lateral'}
                </span>
                <span className="badge badge-blue">{p.timeframe === 'short' ? 'Corto plazo' : 'Mediano plazo'}</span>
              </div>
              <div className="pred-confidence">
                <span className="pred-confidence-label">Confianza</span>
                <span className={`pred-confidence-value ${p.confidence === 'high' ? 'positive' : p.confidence === 'low' ? 'neutral-val' : ''}`}>
                  {p.confidence_score ? `${p.confidence_score}/100` : p.confidence}
                </span>
              </div>
            </div>

            <div className="pred-bar-row">
              <PredictionBar probUp={p.prob_up} probDown={p.prob_down} probLateral={p.prob_lateral} />
            </div>

            {p.current_price && (
              <div className="pred-levels">
                <div className="pred-level">
                  <span className="pred-level-label">Precio</span>
                  <span className="pred-level-value mono">${Number(p.current_price).toLocaleString()}</span>
                </div>
                {p.support && (
                  <div className="pred-level">
                    <span className="pred-level-label">Soporte</span>
                    <span className="pred-level-value mono positive">${Number(p.support).toLocaleString()}</span>
                  </div>
                )}
                {p.resistance && (
                  <div className="pred-level">
                    <span className="pred-level-label">Resistencia</span>
                    <span className="pred-level-value mono negative">${Number(p.resistance).toLocaleString()}</span>
                  </div>
                )}
              </div>
            )}

            {p.justification && (
              <div className="pred-justification">
                <p>{p.justification}</p>
              </div>
            )}

            {(p.scenario_main || p.scenario_alt) && (
              <div className="pred-scenarios">
                {p.scenario_main && (
                  <div className="pred-scenario main">
                    <span className="scenario-label">📌 Escenario principal</span>
                    <p>{p.scenario_main}</p>
                  </div>
                )}
                {p.scenario_alt && (
                  <div className="pred-scenario alt">
                    <span className="scenario-label">🔄 Alternativo</span>
                    <p>{p.scenario_alt}</p>
                  </div>
                )}
              </div>
            )}

            <div className="pred-footer">
              <span className="pred-model mono">Modelo: {p.model_version || 'rules_v2'}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
