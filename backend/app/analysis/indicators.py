"""
analysis/indicators.py - Indicadores técnicos.

Funciones puras que reciben listas de precios y devuelven valores.
No tocan la DB. Fáciles de testear.

Indicadores implementados:
- SMA (Simple Moving Average)
- EMA (Exponential Moving Average)
- RSI (Relative Strength Index)
- Soporte/Resistencia por pivotes
- Señal de cruce de medias (Golden/Death Cross simplificado)
"""

import numpy as np
from typing import Optional


def sma(prices: list[float], period: int) -> list[float]:
    """
    Media Móvil Simple.

    Promedio de los últimos N precios. El indicador más básico
    pero potente: si el precio está arriba de la SMA, tendencia alcista.

    Retorna lista del mismo largo que prices (los primeros period-1 son NaN).
    """
    if len(prices) < period:
        return [float("nan")] * len(prices)

    result = [float("nan")] * (period - 1)
    for i in range(period - 1, len(prices)):
        window = prices[i - period + 1 : i + 1]
        result.append(round(np.mean(window), 8))

    return result


def ema(prices: list[float], period: int) -> list[float]:
    """
    Media Móvil Exponencial.

    Da más peso a los precios recientes. Reacciona más rápido
    que la SMA a cambios de precio.

    Multiplier = 2 / (period + 1)
    EMA = (precio - EMA_anterior) * multiplier + EMA_anterior
    """
    if len(prices) < period:
        return [float("nan")] * len(prices)

    multiplier = 2 / (period + 1)

    # Primera EMA = SMA del primer período
    result = [float("nan")] * (period - 1)
    first_ema = np.mean(prices[:period])
    result.append(round(first_ema, 8))

    for i in range(period, len(prices)):
        new_ema = (prices[i] - result[-1]) * multiplier + result[-1]
        result.append(round(new_ema, 8))

    return result


def rsi(prices: list[float], period: int = 14) -> Optional[float]:
    """
    Relative Strength Index (RSI).

    Mide la velocidad y magnitud de los cambios de precio.
    - RSI > 70 → Sobrecomprado (posible baja)
    - RSI < 30 → Sobrevendido (posible suba)
    - RSI 30-70 → Zona neutral

    Retorna un solo valor (el RSI actual).
    """
    if len(prices) < period + 1:
        return None

    # Calcular cambios
    deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]

    # Separar ganancias y pérdidas
    gains = [d if d > 0 else 0 for d in deltas]
    losses = [abs(d) if d < 0 else 0 for d in deltas]

    # Promedios iniciales (SMA de los primeros N períodos)
    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])

    # Suavizar con método Wilder (EMA)
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0  # Sin pérdidas = RSI máximo

    rs = avg_gain / avg_loss
    rsi_value = 100 - (100 / (1 + rs))

    return round(rsi_value, 2)


def rsi_signal(rsi_value: Optional[float]) -> str:
    """
    Interpreta el valor de RSI.

    Retorna: overbought / oversold / neutral / bullish_zone / bearish_zone
    """
    if rsi_value is None:
        return "no_data"
    if rsi_value >= 70:
        return "overbought"
    elif rsi_value >= 60:
        return "bullish_zone"
    elif rsi_value <= 30:
        return "oversold"
    elif rsi_value <= 40:
        return "bearish_zone"
    else:
        return "neutral"


def find_support_resistance(prices: list[float], window: int = 5) -> dict:
    """
    Encuentra niveles de soporte y resistencia usando pivotes locales.

    Un pivote alto = precio mayor que los 'window' vecinos de cada lado.
    Un pivote bajo = precio menor que los 'window' vecinos de cada lado.

    Más robusto que simplemente tomar min/max del rango.
    """
    if len(prices) < window * 2 + 1:
        # Fallback a min/max simple
        return {
            "support": round(min(prices), 8),
            "resistance": round(max(prices), 8),
            "method": "min_max",
        }

    pivot_highs = []
    pivot_lows = []

    for i in range(window, len(prices) - window):
        # ¿Es un máximo local?
        if all(prices[i] >= prices[i - j] for j in range(1, window + 1)) and \
           all(prices[i] >= prices[i + j] for j in range(1, window + 1)):
            pivot_highs.append(prices[i])

        # ¿Es un mínimo local?
        if all(prices[i] <= prices[i - j] for j in range(1, window + 1)) and \
           all(prices[i] <= prices[i + j] for j in range(1, window + 1)):
            pivot_lows.append(prices[i])

    # Si no encontró pivotes, usar min/max
    support = round(np.mean(pivot_lows), 8) if pivot_lows else round(min(prices), 8)
    resistance = round(np.mean(pivot_highs), 8) if pivot_highs else round(max(prices), 8)

    return {
        "support": support,
        "resistance": resistance,
        "pivot_highs": len(pivot_highs),
        "pivot_lows": len(pivot_lows),
        "method": "pivot" if (pivot_highs or pivot_lows) else "min_max",
    }


def ma_cross_signal(prices: list[float], fast: int = 7, slow: int = 21) -> dict:
    """
    Señal de cruce de medias móviles.

    - SMA rápida cruza arriba de SMA lenta → Señal alcista (golden cross)
    - SMA rápida cruza abajo de SMA lenta → Señal bajista (death cross)
    - Sin cruce → Neutral

    Versión simplificada: compara solo las posiciones actuales,
    no busca el punto exacto de cruce.
    """
    sma_fast = sma(prices, fast)
    sma_slow = sma(prices, slow)

    # Necesitamos al menos los últimos 2 valores válidos de ambas
    valid_fast = [v for v in sma_fast if not np.isnan(v)]
    valid_slow = [v for v in sma_slow if not np.isnan(v)]

    if len(valid_fast) < 2 or len(valid_slow) < 2:
        return {
            "signal": "no_data",
            "sma_fast": None,
            "sma_slow": None,
        }

    current_fast = valid_fast[-1]
    current_slow = valid_slow[-1]
    prev_fast = valid_fast[-2]
    prev_slow = valid_slow[-2]

    # Detectar cruce
    if prev_fast <= prev_slow and current_fast > current_slow:
        signal = "golden_cross"  # Alcista
    elif prev_fast >= prev_slow and current_fast < current_slow:
        signal = "death_cross"   # Bajista
    elif current_fast > current_slow:
        signal = "bullish"       # Fast arriba de slow (tendencia alcista)
    elif current_fast < current_slow:
        signal = "bearish"       # Fast abajo de slow (tendencia bajista)
    else:
        signal = "neutral"

    return {
        "signal": signal,
        "sma_fast": round(current_fast, 8),
        "sma_slow": round(current_slow, 8),
        "spread_pct": round(((current_fast - current_slow) / current_slow) * 100, 4),
    }


def calculate_volatility(prices: list[float]) -> dict:
    """
    Calcula métricas de volatilidad.

    - Desviación estándar relativa (coeficiente de variación)
    - Rango verdadero promedio simplificado (ATR-like)
    - Clasificación: high / medium / low
    """
    if len(prices) < 2:
        return {"level": "no_data", "cv": 0, "daily_range_pct": 0}

    price_mean = np.mean(prices)
    price_std = np.std(prices)

    # Coeficiente de variación (CV) = std / mean * 100
    cv = (price_std / price_mean) * 100 if price_mean > 0 else 0

    # Rango diario promedio
    daily_changes = [abs(prices[i] - prices[i - 1]) / prices[i - 1] * 100
                     for i in range(1, len(prices))]
    avg_daily_range = np.mean(daily_changes) if daily_changes else 0

    # Clasificar
    if cv > 10 or avg_daily_range > 5:
        level = "high"
    elif cv > 3 or avg_daily_range > 2:
        level = "medium"
    else:
        level = "low"

    return {
        "level": level,
        "cv": round(cv, 4),
        "daily_range_pct": round(avg_daily_range, 4),
        "std": round(price_std, 8),
    }
