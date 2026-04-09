"""
services/prediction_engine.py - Motor de predicciones v2.

ARQUITECTURA: Sistema de señales ponderadas.

Cada "señal" analiza un aspecto del mercado y emite un voto:
  - Valor entre -1.0 (muy bajista) y +1.0 (muy alcista)
  - Peso que indica su importancia relativa

Las señales se combinan en un score final que se convierte
en probabilidades (up / down / lateral).

SEÑALES IMPLEMENTADAS:
1. Tendencia (trend_score del analysis_engine)  → peso 0.30
2. RSI                                          → peso 0.20
3. Cruce de medias (MA cross)                   → peso 0.25
4. Volumen/Momentum reciente                    → peso 0.15
5. Volatilidad (ajusta confianza)               → peso 0.10

PREPARADO PARA ML:
- Todas las features se guardan en features_json
- El campo model_version identifica qué modelo generó la predicción
- Cuando tengamos ML, solo cambiamos cómo se calcula el score final
  sin tocar el resto del pipeline

PRINCIPIO CLAVE: Nunca afirmar certezas. Todo es probabilidad.
"""

from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

from app.models.prediction import Prediction


# ============================================================
# SEÑALES INDIVIDUALES
# Cada función recibe el análisis de un activo y retorna:
#   {"value": float entre -1 y 1, "weight": float, "detail": str}
# ============================================================

def signal_trend(analysis: dict) -> dict:
    """
    SEÑAL 1: Tendencia general.
    Usa el trend_score del analysis_engine (ya combina SMA + RSI + precio vs SMA).

    Mapeo:
      score >= 4  → +0.9  (tendencia fuerte confirmada)
      score  3    → +0.6
      score  2    → +0.3
      score  1    → +0.1
      score  0    → 0.0
      Negativos: espejo inverso
    """
    score = analysis.get("trend_score", 0)

    score_map = {
        4: 0.9, 3: 0.6, 2: 0.3, 1: 0.1, 0: 0.0,
        -1: -0.1, -2: -0.3, -3: -0.6, -4: -0.9,
    }

    # Clamp entre -4 y 4
    clamped = max(-4, min(4, score))
    value = score_map.get(clamped, 0.0)

    # Si el score es más extremo, saturar
    if score >= 5:
        value = 1.0
    elif score <= -5:
        value = -1.0

    trend = analysis.get("trend", "?")
    return {
        "name": "trend",
        "value": value,
        "weight": 0.30,
        "detail": f"Tendencia: {trend} (score: {score})",
    }


def signal_rsi(analysis: dict) -> dict:
    """
    SEÑAL 2: RSI (Relative Strength Index).

    Lógica contrarian + confirmación:
    - RSI < 25  → +0.8  (muy sobrevendido, probable rebote fuerte)
    - RSI < 30  → +0.5  (sobrevendido)
    - RSI 30-40 → +0.2  (zona baja, sesgo alcista leve)
    - RSI 40-60 → 0.0   (neutral, sin señal)
    - RSI 60-70 → -0.2  (zona alta, sesgo bajista leve)
    - RSI > 70  → -0.5  (sobrecomprado)
    - RSI > 80  → -0.8  (muy sobrecomprado, probable corrección fuerte)

    PERO: si la tendencia es fuerte en la misma dirección del RSI,
    el RSI extremo puede ser señal de continuación, no de reversión.
    Se ajusta con el trend.
    """
    indicators = analysis.get("indicators", {})
    rsi_value = indicators.get("rsi")

    if rsi_value is None:
        return {
            "name": "rsi",
            "value": 0.0,
            "weight": 0.20,
            "detail": "RSI: sin datos",
        }

    trend = analysis.get("trend", "lateral")

    # Base contrarian
    if rsi_value > 80:
        value = -0.8
    elif rsi_value > 70:
        value = -0.5
    elif rsi_value > 60:
        value = -0.2
    elif rsi_value < 20:
        value = 0.8
    elif rsi_value < 30:
        value = 0.5
    elif rsi_value < 40:
        value = 0.2
    else:
        value = 0.0

    # Ajuste: si tendencia fuerte confirma RSI extremo,
    # reducir señal contrarian (podría ser tendencia sostenida)
    if trend == "bullish" and rsi_value > 70:
        value = value * 0.5  # Reducir señal bajista en tendencia alcista fuerte
    elif trend == "bearish" and rsi_value < 30:
        value = value * 0.5  # Reducir señal alcista en tendencia bajista fuerte

    rsi_sig = indicators.get("rsi_signal", "?")
    return {
        "name": "rsi",
        "value": round(value, 2),
        "weight": 0.20,
        "detail": f"RSI: {rsi_value} ({rsi_sig})",
    }


def signal_ma_cross(analysis: dict) -> dict:
    """
    SEÑAL 3: Cruce de medias móviles (SMA 7 vs SMA 21).

    - Golden cross → +0.9  (SMA rápida cruza arriba de lenta)
    - Bullish      → +0.5  (rápida ya está arriba)
    - Neutral      → 0.0
    - Bearish      → -0.5  (rápida abajo de lenta)
    - Death cross  → -0.9  (rápida cruza abajo)

    El spread entre las dos SMAs modula la intensidad:
    mayor spread = señal más fuerte.
    """
    indicators = analysis.get("indicators", {})
    ma_cross = indicators.get("ma_cross", {})
    signal = ma_cross.get("signal", "no_data")
    spread = ma_cross.get("spread_pct", 0)

    signal_values = {
        "golden_cross": 0.9,
        "bullish": 0.5,
        "neutral": 0.0,
        "bearish": -0.5,
        "death_cross": -0.9,
        "no_data": 0.0,
    }

    value = signal_values.get(signal, 0.0)

    # Modular por spread: si las medias están muy separadas, señal más fuerte
    if abs(spread) > 5 and value != 0:
        value = value * 1.2  # Amplificar 20%
        value = max(-1.0, min(1.0, value))  # Clamp

    return {
        "name": "ma_cross",
        "value": round(value, 2),
        "weight": 0.25,
        "detail": f"MA Cross: {signal} (spread: {spread:+.2f}%)",
    }


def signal_momentum(analysis: dict) -> dict:
    """
    SEÑAL 4: Momentum reciente (cambios de precio últimos días).

    Basado en avg_recent_change del analysis_engine:
    - > +5%   → +0.8  (momentum fuerte alcista)
    - > +2%   → +0.4
    - > +0.5% → +0.1
    - ±0.5%   → 0.0   (sin momentum claro)
    - < -0.5% → -0.1
    - < -2%   → -0.4
    - < -5%   → -0.8  (momentum fuerte bajista)
    """
    avg_change = analysis.get("avg_recent_change", 0)

    if avg_change > 5:
        value = 0.8
    elif avg_change > 2:
        value = 0.4
    elif avg_change > 0.5:
        value = 0.1
    elif avg_change < -5:
        value = -0.8
    elif avg_change < -2:
        value = -0.4
    elif avg_change < -0.5:
        value = -0.1
    else:
        value = 0.0

    momentum = analysis.get("momentum", "?")
    return {
        "name": "momentum",
        "value": value,
        "weight": 0.15,
        "detail": f"Momentum: {momentum} (cambio: {avg_change:+.2f}%)",
    }


def signal_volatility(analysis: dict) -> dict:
    """
    SEÑAL 5: Volatilidad.

    NO predice dirección. Ajusta la distribución de probabilidades:
    - Alta volatilidad  → Reduce prob lateral, amplifica extremos
    - Baja volatilidad  → Aumenta prob lateral, reduce extremos

    Retorna value=0 siempre (no tiene sesgo direccional),
    pero su efecto se aplica en combine_signals().
    """
    vol = analysis.get("volatility", "medium")
    vol_detail = analysis.get("volatility_detail", {})
    cv = vol_detail.get("cv", 0)

    return {
        "name": "volatility",
        "value": 0.0,  # Sin sesgo direccional
        "weight": 0.10,
        "level": vol,
        "cv": cv,
        "detail": f"Volatilidad: {vol} (CV: {cv:.2f}%)",
    }


# ============================================================
# COMBINACIÓN DE SEÑALES → PROBABILIDADES
# ============================================================

def combine_signals(signals: list[dict]) -> dict:
    """
    Combina todas las señales en un score final
    y lo convierte en probabilidades.

    Score final = suma ponderada de (value * weight) / suma de weights
    Rango: -1.0 a +1.0

    Conversión a probabilidades:
    - score > 0 → más prob_up, menos prob_down
    - score < 0 → más prob_down, menos prob_up
    - score ~ 0 → más prob_lateral

    La volatilidad ajusta la distribución:
    alta vol → más dispersión (menos lateral)
    baja vol → menos dispersión (más lateral)
    """
    # Calcular score ponderado
    total_weight = sum(s["weight"] for s in signals)
    if total_weight == 0:
        return {"prob_up": 33.33, "prob_down": 33.33, "prob_lateral": 33.34}

    weighted_sum = sum(s["value"] * s["weight"] for s in signals)
    score = weighted_sum / total_weight  # Rango -1 a +1

    # === CONVERTIR SCORE A PROBABILIDADES ===
    # Fórmula: mapear score a distribución triangular
    #
    # score = +1.0 → UP:80%, DOWN:5%, LATERAL:15%
    # score = +0.5 → UP:55%, DOWN:15%, LATERAL:30%
    # score =  0.0 → UP:25%, DOWN:25%, LATERAL:50%
    # score = -0.5 → UP:15%, DOWN:55%, LATERAL:30%
    # score = -1.0 → UP:5%, DOWN:80%, LATERAL:15%

    abs_score = abs(score)

    if score > 0:
        # Sesgo alcista
        prob_up = 25 + (abs_score * 55)       # 25→80
        prob_down = 25 - (abs_score * 20)     # 25→5
        prob_lateral = 50 - (abs_score * 35)  # 50→15
    elif score < 0:
        # Sesgo bajista
        prob_up = 25 - (abs_score * 20)       # 25→5
        prob_down = 25 + (abs_score * 55)     # 25→80
        prob_lateral = 50 - (abs_score * 35)  # 50→15
    else:
        prob_up = 25.0
        prob_down = 25.0
        prob_lateral = 50.0

    # === AJUSTE POR VOLATILIDAD ===
    vol_signal = next((s for s in signals if s["name"] == "volatility"), None)
    if vol_signal:
        vol_level = vol_signal.get("level", "medium")
        if vol_level == "high":
            # Alta vol: reducir lateral, amplificar dirección dominante
            lateral_reduction = min(prob_lateral * 0.3, 15)
            prob_lateral -= lateral_reduction
            if prob_up > prob_down:
                prob_up += lateral_reduction * 0.7
                prob_down += lateral_reduction * 0.3
            else:
                prob_down += lateral_reduction * 0.7
                prob_up += lateral_reduction * 0.3
        elif vol_level == "low":
            # Baja vol: aumentar lateral
            lateral_boost = 8
            prob_lateral += lateral_boost
            prob_up -= lateral_boost * 0.5
            prob_down -= lateral_boost * 0.5

    # === NORMALIZAR A 100% ===
    # Asegurar que ninguna probabilidad sea negativa
    prob_up = max(2, prob_up)
    prob_down = max(2, prob_down)
    prob_lateral = max(2, prob_lateral)

    total = prob_up + prob_down + prob_lateral
    prob_up = round((prob_up / total) * 100, 2)
    prob_down = round((prob_down / total) * 100, 2)
    prob_lateral = round(100 - prob_up - prob_down, 2)

    # === DIRECCIÓN Y CONFIANZA ===
    if prob_up > prob_down and prob_up > prob_lateral:
        direction = "up"
    elif prob_down > prob_up and prob_down > prob_lateral:
        direction = "down"
    else:
        direction = "lateral"

    # Confianza basada en la diferencia entre la prob más alta y las demás
    max_prob = max(prob_up, prob_down, prob_lateral)
    second_prob = sorted([prob_up, prob_down, prob_lateral])[-2]
    gap = max_prob - second_prob

    if gap > 25:
        confidence = "high"
        confidence_score = min(90, 60 + gap)
    elif gap > 10:
        confidence = "medium"
        confidence_score = 40 + gap
    else:
        confidence = "low"
        confidence_score = max(15, 20 + gap)

    return {
        "prob_up": prob_up,
        "prob_down": prob_down,
        "prob_lateral": prob_lateral,
        "direction": direction,
        "confidence": confidence,
        "confidence_score": round(confidence_score, 2),
        "raw_score": round(score, 4),
    }


# ============================================================
# GENERADOR DE PREDICCIÓN COMPLETA
# ============================================================

def generate_prediction(
    analysis: dict,
    db: Session,
    timeframe: str = "short",
) -> Optional[Prediction]:
    """
    Genera una predicción completa para un activo.

    Flujo:
    1. Calcular cada señal individual
    2. Combinar señales en probabilidades
    3. Generar justificación y escenarios
    4. Extraer features para futuro ML
    5. Guardar en DB
    """
    if analysis.get("trend") == "insufficient_data":
        return None

    symbol = analysis["symbol"]

    # === PASO 1: Calcular señales ===
    signals = [
        signal_trend(analysis),
        signal_rsi(analysis),
        signal_ma_cross(analysis),
        signal_momentum(analysis),
        signal_volatility(analysis),
    ]

    # === PASO 2: Combinar ===
    result = combine_signals(signals)

    # === PASO 3: Justificación ===
    justification = _build_justification(signals, result)
    scenario_main = _build_main_scenario(symbol, result, analysis)
    scenario_alt = _build_alt_scenario(symbol, result, analysis)

    # === PASO 4: Signals breakdown (para debugging y tracking) ===
    signals_breakdown = {
        s["name"]: {
            "value": s["value"],
            "weight": s["weight"],
            "contribution": round(s["value"] * s["weight"], 4),
            "detail": s["detail"],
        }
        for s in signals
    }

    # === PASO 5: Features para futuro ML ===
    indicators = analysis.get("indicators", {})
    vol_detail = analysis.get("volatility_detail", {})
    features = {
        "trend_score": analysis.get("trend_score", 0),
        "sma_7": indicators.get("sma_7"),
        "sma_21": indicators.get("sma_21"),
        "rsi": indicators.get("rsi"),
        "ma_cross_signal": indicators.get("ma_cross", {}).get("signal"),
        "ma_spread_pct": indicators.get("ma_cross", {}).get("spread_pct"),
        "avg_recent_change": analysis.get("avg_recent_change", 0),
        "volatility_cv": vol_detail.get("cv", 0),
        "volatility_daily_range": vol_detail.get("daily_range_pct", 0),
        "price_vs_support_pct": analysis.get("price_vs_support_pct", 0),
        "price_vs_resistance_pct": analysis.get("price_vs_resistance_pct", 0),
        "data_points": analysis.get("data_points", 0),
    }

    # === PASO 6: Guardar ===
    prediction = Prediction(
        symbol=symbol,
        prob_up=result["prob_up"],
        prob_down=result["prob_down"],
        prob_lateral=result["prob_lateral"],
        direction=result["direction"],
        confidence=result["confidence"],
        confidence_score=result["confidence_score"],
        timeframe=timeframe,
        support=analysis.get("support"),
        resistance=analysis.get("resistance"),
        current_price=analysis.get("current_price"),
        justification=justification,
        scenario_main=scenario_main,
        scenario_alt=scenario_alt,
        signals_breakdown=signals_breakdown,
        features_json=features,
        model_version="rules_v2",
    )

    db.add(prediction)
    return prediction


# ============================================================
# MEDIANO PLAZO
# ============================================================

def generate_medium_term_prediction(
    analysis: dict,
    db: Session,
) -> Optional[Prediction]:
    """
    Predicción a mediano plazo.

    Diferencias con corto plazo:
    - Más peso a tendencia y MA cross (señales lentas)
    - Menos peso a momentum (señal rápida)
    - RSI extremos tienen más probabilidad de revertir
    - Probabilidades más conservadoras (más lateralidad)
    """
    if analysis.get("trend") == "insufficient_data":
        return None

    symbol = analysis["symbol"]

    # Señales con pesos ajustados para mediano plazo
    signals = [
        signal_trend(analysis),
        signal_rsi(analysis),
        signal_ma_cross(analysis),
        signal_momentum(analysis),
        signal_volatility(analysis),
    ]

    # Ajustar pesos para mediano plazo
    weight_overrides = {
        "trend": 0.35,      # Más peso (tendencias persisten)
        "rsi": 0.20,        # Igual
        "ma_cross": 0.30,   # Más peso (señal lenta, más confiable a mediano plazo)
        "momentum": 0.05,   # Menos peso (momentum es corto plazo)
        "volatility": 0.10, # Igual
    }

    for s in signals:
        if s["name"] in weight_overrides:
            s["weight"] = weight_overrides[s["name"]]

    # Para mediano plazo, RSI extremo es MÁS contrarian
    rsi_signal_obj = next((s for s in signals if s["name"] == "rsi"), None)
    if rsi_signal_obj and abs(rsi_signal_obj["value"]) > 0.3:
        rsi_signal_obj["value"] = rsi_signal_obj["value"] * 1.3
        rsi_signal_obj["value"] = max(-1.0, min(1.0, rsi_signal_obj["value"]))

    result = combine_signals(signals)

    # Mediano plazo es más conservador: empujar hacia lateral
    result["prob_lateral"] += 5
    result["prob_up"] -= 2.5
    result["prob_down"] -= 2.5

    # Re-normalizar
    total = result["prob_up"] + result["prob_down"] + result["prob_lateral"]
    result["prob_up"] = round((result["prob_up"] / total) * 100, 2)
    result["prob_down"] = round((result["prob_down"] / total) * 100, 2)
    result["prob_lateral"] = round(100 - result["prob_up"] - result["prob_down"], 2)

    justification = _build_justification(signals, result, timeframe="mediano plazo")
    scenario_main = _build_main_scenario(symbol, result, analysis)
    scenario_alt = _build_alt_scenario(symbol, result, analysis)

    signals_breakdown = {
        s["name"]: {
            "value": s["value"],
            "weight": s["weight"],
            "contribution": round(s["value"] * s["weight"], 4),
            "detail": s["detail"],
        }
        for s in signals
    }

    indicators = analysis.get("indicators", {})
    vol_detail = analysis.get("volatility_detail", {})
    features = {
        "trend_score": analysis.get("trend_score", 0),
        "sma_7": indicators.get("sma_7"),
        "sma_21": indicators.get("sma_21"),
        "rsi": indicators.get("rsi"),
        "ma_cross_signal": indicators.get("ma_cross", {}).get("signal"),
        "ma_spread_pct": indicators.get("ma_cross", {}).get("spread_pct"),
        "avg_recent_change": analysis.get("avg_recent_change", 0),
        "volatility_cv": vol_detail.get("cv", 0),
        "price_vs_support_pct": analysis.get("price_vs_support_pct", 0),
        "price_vs_resistance_pct": analysis.get("price_vs_resistance_pct", 0),
    }

    prediction = Prediction(
        symbol=symbol,
        prob_up=result["prob_up"],
        prob_down=result["prob_down"],
        prob_lateral=result["prob_lateral"],
        direction=result["direction"],
        confidence=result["confidence"],
        confidence_score=result["confidence_score"],
        timeframe="medium",
        support=analysis.get("support"),
        resistance=analysis.get("resistance"),
        current_price=analysis.get("current_price"),
        justification=justification,
        scenario_main=scenario_main,
        scenario_alt=scenario_alt,
        signals_breakdown=signals_breakdown,
        features_json=features,
        model_version="rules_v2",
    )

    db.add(prediction)
    return prediction


# ============================================================
# JUSTIFICACIÓN Y ESCENARIOS
# ============================================================

def _build_justification(
    signals: list[dict],
    result: dict,
    timeframe: str = "corto plazo",
) -> str:
    """
    Genera justificación legible combinando las señales.
    """
    parts = [f"Predicción a {timeframe}."]

    # Ordenar señales por contribución absoluta (las más influyentes primero)
    ranked = sorted(
        signals,
        key=lambda s: abs(s["value"] * s["weight"]),
        reverse=True,
    )

    for s in ranked:
        if s["name"] == "volatility":
            parts.append(s["detail"])
            continue

        contribution = s["value"] * s["weight"]
        if abs(contribution) < 0.01:
            continue

        direction = "alcista" if contribution > 0 else "bajista"
        strength = "fuerte" if abs(contribution) > 0.15 else "moderada" if abs(contribution) > 0.05 else "leve"
        parts.append(f"{s['detail']} → señal {direction} {strength}.")

    parts.append(
        f"Score combinado: {result['raw_score']:+.3f}. "
        f"Confianza: {result['confidence']} ({result['confidence_score']:.0f}/100)."
    )

    return " ".join(parts)


def _build_main_scenario(symbol: str, result: dict, analysis: dict) -> str:
    """Escenario principal basado en la dirección dominante."""
    price = analysis.get("current_price", "?")
    support = analysis.get("support", "?")
    resistance = analysis.get("resistance", "?")
    direction = result["direction"]
    confidence = result["confidence"]

    if direction == "up":
        return (
            f"Escenario alcista ({result['prob_up']:.1f}% prob). "
            f"{symbol} a ${price:,.2f} con presión compradora. "
            f"Objetivo: resistencia en ${resistance:,.2f}. "
            f"Mantener si no pierde soporte ${support:,.2f}. "
            f"Confianza: {confidence}."
        )
    elif direction == "down":
        return (
            f"Escenario bajista ({result['prob_down']:.1f}% prob). "
            f"{symbol} a ${price:,.2f} con presión vendedora. "
            f"Riesgo hacia soporte ${support:,.2f}. "
            f"Precaución con longs mientras no supere ${resistance:,.2f}. "
            f"Confianza: {confidence}."
        )
    else:
        return (
            f"Escenario lateral ({result['prob_lateral']:.1f}% prob). "
            f"{symbol} a ${price:,.2f} sin dirección clara. "
            f"Rango esperado: ${support:,.2f} - ${resistance:,.2f}. "
            f"Esperar ruptura para definir dirección. "
            f"Confianza: {confidence}."
        )


def _build_alt_scenario(symbol: str, result: dict, analysis: dict) -> str:
    """Escenario alternativo (el opuesto al principal)."""
    support = analysis.get("support", "?")
    resistance = analysis.get("resistance", "?")
    direction = result["direction"]

    if direction == "up":
        alt_prob = result["prob_down"]
        return (
            f"Escenario alternativo bajista ({alt_prob:.1f}% prob): "
            f"Si {symbol} pierde ${support:,.2f}, invalidaría el escenario alcista. "
            f"Buscar señales de debilidad en RSI y volumen."
        )
    elif direction == "down":
        alt_prob = result["prob_up"]
        return (
            f"Escenario alternativo alcista ({alt_prob:.1f}% prob): "
            f"Si {symbol} supera ${resistance:,.2f}, posible reversión. "
            f"Buscar confirmación con volumen y cruce de medias."
        )
    else:
        return (
            f"Ruptura inminente: el rango lateral suele resolverse con movimiento fuerte. "
            f"Arriba de ${resistance:,.2f} → alcista. "
            f"Debajo de ${support:,.2f} → bajista. "
            f"Monitorear volumen para anticipar dirección."
        )


# ============================================================
# EJECUCIÓN COMPLETA
# ============================================================

def run_full_predictions(analyses: list[dict], db: Session) -> dict:
    """
    Genera predicciones (corto + mediano plazo) para todos los activos.
    """
    print(f"\n[Prediction]  Generando predicciones v2 - {datetime.utcnow()}")

    predictions_short = []
    predictions_medium = []

    for analysis in analyses:
        # Corto plazo
        pred_short = generate_prediction(analysis, db, timeframe="short")
        if pred_short:
            predictions_short.append(pred_short)
            print(
                f"[Prediction] {analysis['symbol']} SHORT: "
                f"↑{pred_short.prob_up}% ↓{pred_short.prob_down}% "
                f"→{pred_short.prob_lateral}% "
                f"[{pred_short.direction} / {pred_short.confidence}]"
            )

        # Mediano plazo
        pred_medium = generate_medium_term_prediction(analysis, db)
        if pred_medium:
            predictions_medium.append(pred_medium)
            print(
                f"[Prediction] {analysis['symbol']} MEDIUM: "
                f"↑{pred_medium.prob_up}% ↓{pred_medium.prob_down}% "
                f"→{pred_medium.prob_lateral}% "
                f"[{pred_medium.direction} / {pred_medium.confidence}]"
            )

    db.commit()

    total = len(predictions_short) + len(predictions_medium)
    print(
        f"[Prediction] OK: {total} predicciones generadas "
        f"({len(predictions_short)} short + {len(predictions_medium)} medium)"
    )

    return {
        "predictions_short": len(predictions_short),
        "predictions_medium": len(predictions_medium),
        "predictions_total": total,
        "timestamp": datetime.utcnow().isoformat(),
    }
