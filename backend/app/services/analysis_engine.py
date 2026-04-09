"""
services/analysis_engine.py - Motor de análisis de mercado v2.

Usa indicadores técnicos reales (SMA, RSI, pivotes) en vez de
solo comparaciones básicas.

Flujo por activo:
1. Obtener historial de precios de la DB
2. Calcular indicadores: SMA(7), SMA(21), RSI(14)
3. Encontrar soporte/resistencia por pivotes
4. Clasificar tendencia combinando todo
5. Determinar momentum y volatilidad

Flujo general:
- Analizar cada activo individual
- Clasificar mercado general (bullish/bearish/lateral)
- Retornar todo para que prediction_engine y report_generator lo usen
"""

import numpy as np
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models.market_data import MarketData
from app.analysis.indicators import (
    sma,
    rsi,
    rsi_signal,
    find_support_resistance,
    ma_cross_signal,
    calculate_volatility,
)


def analyze_asset(symbol: str, db: Session, days: int = 30) -> dict:
    """
    Análisis completo de un activo usando indicadores técnicos.

    Requiere al menos 21 data points (para SMA 21).
    Con menos datos, usa análisis simplificado.
    """
    since = datetime.utcnow() - timedelta(days=days)

    records = (
        db.query(MarketData)
        .filter(MarketData.symbol == symbol)
        .filter(MarketData.fetched_at >= since)
        .order_by(MarketData.fetched_at)
        .all()
    )

    if len(records) < 3:
        return {
            "symbol": symbol,
            "trend": "insufficient_data",
            "error": f"Solo {len(records)} registros (mínimo 3)",
        }

    prices = [float(r.price) for r in records]
    changes = [float(r.change_24h) for r in records if r.change_24h is not None]
    current_price = prices[-1]

    # === INDICADORES TÉCNICOS ===

    # 1. Cruce de medias móviles (SMA 7 vs SMA 21)
    ma_signal = ma_cross_signal(prices, fast=7, slow=21)

    # 2. RSI (14 períodos)
    rsi_value = rsi(prices, period=14)
    rsi_sig = rsi_signal(rsi_value)

    # 3. Soporte y resistencia por pivotes
    sr_levels = find_support_resistance(prices, window=3)

    # 4. Volatilidad
    vol = calculate_volatility(prices)

    # 5. SMA actual vs precio (posición relativa)
    sma_7 = sma(prices, 7)
    sma_21 = sma(prices, 21)
    sma_7_current = sma_7[-1] if not np.isnan(sma_7[-1]) else None
    sma_21_current = sma_21[-1] if len(sma_21) > 0 and not np.isnan(sma_21[-1]) else None

    # === CLASIFICACIÓN DE TENDENCIA ===
    # Sistema de puntos: cada señal suma/resta
    trend_score = 0

    # Señal de cruce de medias (peso alto)
    ma_scores = {
        "golden_cross": 3,
        "bullish": 2,
        "neutral": 0,
        "bearish": -2,
        "death_cross": -3,
        "no_data": 0,
    }
    trend_score += ma_scores.get(ma_signal["signal"], 0)

    # RSI (peso medio)
    rsi_scores = {
        "overbought": -1,
        "bullish_zone": 1,
        "neutral": 0,
        "bearish_zone": -1,
        "oversold": 1,
        "no_data": 0,
    }
    trend_score += rsi_scores.get(rsi_sig, 0)

    # Precio vs SMA 21 (peso medio)
    if sma_21_current and current_price > sma_21_current:
        trend_score += 1
    elif sma_21_current and current_price < sma_21_current:
        trend_score -= 1

    # Cambios recientes (peso bajo)
    avg_change = 0
    if changes:
        recent = changes[-3:] if len(changes) >= 3 else changes
        avg_change = np.mean(recent)
        if avg_change > 2:
            trend_score += 1
        elif avg_change < -2:
            trend_score -= 1

    # Clasificar tendencia
    if trend_score >= 3:
        trend = "bullish"
    elif trend_score <= -3:
        trend = "bearish"
    else:
        trend = "lateral"

    # === MOMENTUM ===
    if avg_change > 5 or rsi_sig == "overbought":
        momentum = "strong_up"
    elif avg_change > 1 or rsi_sig == "bullish_zone":
        momentum = "up"
    elif avg_change < -5 or rsi_sig == "oversold":
        momentum = "strong_down"
    elif avg_change < -1 or rsi_sig == "bearish_zone":
        momentum = "down"
    else:
        momentum = "neutral"

    return {
        "symbol": symbol,
        "current_price": current_price,
        "trend": trend,
        "trend_score": trend_score,
        "momentum": momentum,
        "avg_recent_change": round(avg_change, 2),
        "indicators": {
            "sma_7": sma_7_current,
            "sma_21": sma_21_current,
            "rsi": rsi_value,
            "rsi_signal": rsi_sig,
            "ma_cross": ma_signal,
        },
        "support": sr_levels["support"],
        "resistance": sr_levels["resistance"],
        "sr_method": sr_levels["method"],
        "volatility": vol["level"],
        "volatility_detail": vol,
        "price_vs_support_pct": round(
            ((current_price - sr_levels["support"]) / sr_levels["support"]) * 100, 2
        ) if sr_levels["support"] > 0 else 0,
        "price_vs_resistance_pct": round(
            ((sr_levels["resistance"] - current_price) / current_price) * 100, 2
        ) if current_price > 0 else 0,
        "data_points": len(records),
    }


def classify_market(analyses: list[dict]) -> dict:
    """
    Clasifica el estado general del mercado con nivel de confianza.
    """
    valid = [a for a in analyses if a.get("trend") != "insufficient_data"]

    if not valid:
        return {
            "status": "lateral",
            "confidence": "low",
            "breakdown": {"bullish": 0, "bearish": 0, "lateral": 0, "total": 0},
        }

    bullish = sum(1 for a in valid if a["trend"] == "bullish")
    bearish = sum(1 for a in valid if a["trend"] == "bearish")
    lateral = sum(1 for a in valid if a["trend"] == "lateral")
    total = len(valid)

    bull_pct = bullish / total
    bear_pct = bearish / total

    if bull_pct >= 0.6:
        status = "bullish"
        confidence = "high" if bull_pct >= 0.75 else "medium"
    elif bear_pct >= 0.6:
        status = "bearish"
        confidence = "high" if bear_pct >= 0.75 else "medium"
    else:
        status = "lateral"
        confidence = "low"

    return {
        "status": status,
        "confidence": confidence,
        "breakdown": {
            "bullish": bullish,
            "bearish": bearish,
            "lateral": lateral,
            "total": total,
        },
    }


def run_full_analysis(db: Session) -> dict:
    """
    Ejecuta análisis completo de todos los activos recientes.
    """
    print(f"\n[Analysis]  Iniciando análisis v2 - {datetime.utcnow()}")

    since = datetime.utcnow() - timedelta(hours=48)
    recent_symbols = (
        db.query(MarketData.symbol)
        .filter(MarketData.fetched_at >= since)
        .distinct()
        .all()
    )

    symbols = [s[0] for s in recent_symbols]
    analyses = []

    for symbol in symbols:
        analysis = analyze_asset(symbol, db)
        analyses.append(analysis)

        if analysis.get("trend") != "insufficient_data":
            ind = analysis.get("indicators", {})
            print(
                f"[Analysis]  {symbol}: {analysis['trend']} "
                f"(score:{analysis.get('trend_score', '?')}) "
                f"RSI:{ind.get('rsi', '?')} "
                f"MA:{ind.get('ma_cross', {}).get('signal', '?')}"
            )
        else:
            print(f"[Analysis] WARN: {symbol}: datos insuficientes")

    market = classify_market(analyses)
    print(
        f"[Analysis]  Mercado: {market['status']} "
        f"(confianza: {market['confidence']})"
    )

    return {
        "market_status": market["status"],
        "market_detail": market,
        "assets": analyses,
        "total_analyzed": len(analyses),
        "timestamp": datetime.utcnow().isoformat(),
    }
