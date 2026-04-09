"""
services/report_generator.py - Generador de informes diarios v2.

Genera el informe con el formato solicitado:
 Resumen del mercado
 Criptomonedas
 Acciones
 Trading (oportunidades)
WARN: Riesgos
 Insight del día

Guarda en DB como Report (secciones en JSONB).
También genera una versión texto legible.
"""

from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import Optional

from app.models.report import Report


# === SÍMBOLOS por categoría ===
CRYPTO_SYMBOLS = {"BTC", "ETH", "SOL", "ADA", "LINK"}


def _is_crypto(symbol: str) -> bool:
    return symbol.upper() in CRYPTO_SYMBOLS


def _is_forex(symbol: str) -> bool:
    return "/" in symbol


def _is_stock(symbol: str) -> bool:
    return not _is_crypto(symbol) and not _is_forex(symbol)


# === GENERADOR PRINCIPAL ===

def generate_daily_report(
    analysis_result: dict,
    prediction_result: dict,
    db: Session,
) -> Report:
    """
    Genera y guarda el informe diario.
    Si ya existe uno para hoy, lo actualiza (upsert).
    """
    print(f"\n[Report]  Generando informe v2 - {datetime.utcnow()}")

    today = date.today()
    assets = analysis_result.get("assets", [])
    market_detail = analysis_result.get("market_detail", {})
    market_status = analysis_result.get("market_status", "lateral")

    # Separar activos por tipo
    crypto_assets = [a for a in assets if _is_crypto(a["symbol"])]
    stock_assets = [a for a in assets if _is_stock(a["symbol"])]
    forex_assets = [a for a in assets if _is_forex(a["symbol"])]

    # Construir cada sección
    summary = _build_summary(market_status, market_detail, assets)
    crypto_section = _build_crypto_section(crypto_assets)
    stocks_section = _build_stocks_section(stock_assets)
    trading_section = _build_trading_section(assets, forex_assets)
    risks = _build_risks(assets)
    insight = _build_insight(market_status, market_detail, assets)

    # Upsert: actualizar si ya existe
    existing = db.query(Report).filter(Report.date == today).first()

    if existing:
        existing.market_status = market_status
        existing.summary = summary
        existing.crypto_section = crypto_section
        existing.stocks_section = stocks_section
        existing.trading_section = trading_section
        existing.risks = risks
        existing.insight = insight
        report = existing
        print("[Report]  Informe actualizado")
    else:
        report = Report(
            date=today,
            market_status=market_status,
            summary=summary,
            crypto_section=crypto_section,
            stocks_section=stocks_section,
            trading_section=trading_section,
            risks=risks,
            insight=insight,
        )
        db.add(report)
        print("[Report] OK: Nuevo informe creado")

    db.commit()
    db.refresh(report)

    # Imprimir versión texto
    text_report = format_report_text(report)
    print(text_report)

    return report


# === BUILDERS DE SECCIONES ===

def _build_summary(status: str, detail: dict, assets: list[dict]) -> str:
    """ RESUMEN DEL MERCADO"""
    status_text = {
        "bullish": "ALCISTA",
        "bearish": "BAJISTA",
        "lateral": "LATERAL / MIXTO",
    }

    breakdown = detail.get("breakdown", {})
    confidence = detail.get("confidence", "?")

    valid_assets = [a for a in assets if a.get("trend") != "insufficient_data"]
    avg_change = 0
    if valid_assets:
        changes = [a.get("avg_recent_change", 0) for a in valid_assets]
        avg_change = round(sum(changes) / len(changes), 2)

    return (
        f"Estado general: {status_text.get(status, status)} "
        f"(confianza: {confidence}). "
        f"De {breakdown.get('total', len(assets))} activos analizados: "
        f"{breakdown.get('bullish', 0)} alcistas, "
        f"{breakdown.get('bearish', 0)} bajistas, "
        f"{breakdown.get('lateral', 0)} laterales. "
        f"Cambio promedio reciente: {avg_change:+.2f}%."
    )


def _build_crypto_section(assets: list[dict]) -> dict:
    """ CRIPTOMONEDAS"""
    entries = []
    for a in assets:
        ind = a.get("indicators", {})
        entry = {
            "symbol": a["symbol"],
            "price": a.get("current_price"),
            "trend": a.get("trend"),
            "momentum": a.get("momentum"),
            "rsi": ind.get("rsi"),
            "rsi_signal": ind.get("rsi_signal"),
            "ma_signal": ind.get("ma_cross", {}).get("signal"),
            "support": a.get("support"),
            "resistance": a.get("resistance"),
            "volatility": a.get("volatility"),
            "change": a.get("avg_recent_change"),
        }
        entries.append(entry)

    # Top ganadores / perdedores
    sorted_by_change = sorted(
        [a for a in assets if a.get("avg_recent_change") is not None],
        key=lambda x: x["avg_recent_change"],
        reverse=True,
    )

    top_gainer = sorted_by_change[0]["symbol"] if sorted_by_change else None
    top_loser = sorted_by_change[-1]["symbol"] if sorted_by_change else None

    return {
        "assets": entries,
        "count": len(entries),
        "top_gainer": top_gainer,
        "top_loser": top_loser,
    }


def _build_stocks_section(assets: list[dict]) -> dict:
    """ ACCIONES"""
    entries = []
    for a in assets:
        ind = a.get("indicators", {})
        entries.append({
            "symbol": a["symbol"],
            "price": a.get("current_price"),
            "trend": a.get("trend"),
            "momentum": a.get("momentum"),
            "rsi": ind.get("rsi"),
            "ma_signal": ind.get("ma_cross", {}).get("signal"),
            "change": a.get("avg_recent_change"),
        })

    return {
        "assets": entries,
        "count": len(entries),
    }


def _build_trading_section(all_assets: list[dict], forex_assets: list[dict]) -> dict:
    """ TRADING - Oportunidades detectadas"""
    opportunities = []

    for a in all_assets:
        if a.get("trend") == "insufficient_data":
            continue

        ind = a.get("indicators", {})
        ma_sig = ind.get("ma_cross", {}).get("signal", "")
        rsi_sig = ind.get("rsi_signal", "")

        # === SEÑALES LONG ===
        if a["trend"] == "bullish" and a["momentum"] in ("strong_up", "up"):
            # Confirmar con indicadores
            confidence = "medium"
            reasons = [f"Tendencia alcista (score: {a.get('trend_score', '?')})"]

            if ma_sig in ("golden_cross", "bullish"):
                confidence = "high"
                reasons.append(f"MA cross: {ma_sig}")
            if rsi_sig in ("oversold", "neutral"):
                reasons.append(f"RSI favorable: {ind.get('rsi', '?')}")

            opportunities.append({
                "symbol": a["symbol"],
                "direction": "LONG",
                "confidence": confidence,
                "reasons": reasons,
                "entry_zone": a.get("current_price"),
                "stop_loss": a.get("support"),
                "take_profit": a.get("resistance"),
                "risk_reward": _calc_rr(
                    a.get("current_price"),
                    a.get("support"),
                    a.get("resistance"),
                ),
            })

        # === SEÑALES SHORT ===
        elif a["trend"] == "bearish" and a["momentum"] in ("strong_down", "down"):
            confidence = "medium"
            reasons = [f"Tendencia bajista (score: {a.get('trend_score', '?')})"]

            if ma_sig in ("death_cross", "bearish"):
                confidence = "high"
                reasons.append(f"MA cross: {ma_sig}")
            if rsi_sig in ("overbought", "neutral"):
                reasons.append(f"RSI favorable: {ind.get('rsi', '?')}")

            opportunities.append({
                "symbol": a["symbol"],
                "direction": "SHORT",
                "confidence": confidence,
                "reasons": reasons,
                "entry_zone": a.get("current_price"),
                "stop_loss": a.get("resistance"),
                "take_profit": a.get("support"),
                "risk_reward": _calc_rr(
                    a.get("current_price"),
                    a.get("resistance"),
                    a.get("support"),
                ),
            })

    # Forex info
    forex_data = []
    for f in forex_assets:
        forex_data.append({
            "symbol": f["symbol"],
            "price": f.get("current_price"),
            "trend": f.get("trend"),
            "change": f.get("avg_recent_change"),
        })

    return {
        "opportunities": opportunities,
        "count": len(opportunities),
        "forex": forex_data,
    }


def _calc_rr(entry, sl, tp) -> Optional[float]:
    """Calcula ratio riesgo/beneficio."""
    try:
        if entry and sl and tp:
            risk = abs(float(entry) - float(sl))
            reward = abs(float(tp) - float(entry))
            if risk > 0:
                return round(reward / risk, 2)
    except (TypeError, ValueError, ZeroDivisionError):
        pass
    return None


def _build_risks(assets: list[dict]) -> str:
    """WARN: RIESGOS"""
    risks = []

    # Alta volatilidad
    high_vol = [a for a in assets if a.get("volatility") == "high"]
    if high_vol:
        symbols = ", ".join(a["symbol"] for a in high_vol)
        risks.append(f"Alta volatilidad en: {symbols}.")

    # Momentum fuertemente bajista
    strong_down = [a for a in assets if a.get("momentum") == "strong_down"]
    if strong_down:
        symbols = ", ".join(a["symbol"] for a in strong_down)
        risks.append(f"Momentum fuertemente bajista en: {symbols}.")

    # RSI sobrecomprado (posible corrección)
    overbought = [
        a for a in assets
        if a.get("indicators", {}).get("rsi_signal") == "overbought"
    ]
    if overbought:
        symbols = ", ".join(a["symbol"] for a in overbought)
        risks.append(f"RSI sobrecomprado (posible corrección): {symbols}.")

    # Death cross
    death_cross = [
        a for a in assets
        if a.get("indicators", {}).get("ma_cross", {}).get("signal") == "death_cross"
    ]
    if death_cross:
        symbols = ", ".join(a["symbol"] for a in death_cross)
        risks.append(f"Death cross detectado en: {symbols}.")

    if not risks:
        risks.append("Sin señales de riesgo elevado detectadas.")

    return " ".join(risks)


def _build_insight(status: str, detail: dict, assets: list[dict]) -> str:
    """ INSIGHT DEL DÍA"""
    confidence = detail.get("confidence", "low")

    # Contar señales especiales
    golden = sum(
        1 for a in assets
        if a.get("indicators", {}).get("ma_cross", {}).get("signal") == "golden_cross"
    )
    death = sum(
        1 for a in assets
        if a.get("indicators", {}).get("ma_cross", {}).get("signal") == "death_cross"
    )
    oversold = sum(
        1 for a in assets
        if a.get("indicators", {}).get("rsi_signal") == "oversold"
    )

    if status == "bullish" and confidence == "high":
        base = (
            "Sesgo alcista fuerte y confirmado. "
            "Buscar entries en pullbacks de activos con tendencia confirmada. "
            "Stops ajustados debajo de soportes."
        )
    elif status == "bullish":
        base = (
            "Sesgo alcista moderado. "
            "Confirmar con volumen antes de tomar posiciones. "
            "Priorizar activos con RSI neutral y MA cross bullish."
        )
    elif status == "bearish" and confidence == "high":
        base = (
            "Precaución: sesgo bajista fuerte. "
            "Reducir exposición, priorizar preservación de capital. "
            "Solo trades con alta convicción y RR > 2:1."
        )
    elif status == "bearish":
        base = (
            "Sesgo bajista moderado. Cautela. "
            "Reducir tamaño de posiciones. "
            "Monitorear si se confirma con más señales."
        )
    else:
        base = (
            "Mercado lateral / mixto. Evitar sobreoperar. "
            "Esperar rupturas claras de rangos para tomar posiciones direccionales. "
            "Buenos activos para range trading."
        )

    # Agregar señales especiales
    extras = []
    if golden > 0:
        extras.append(f"Golden cross en {golden} activo(s) - señal alcista fuerte.")
    if death > 0:
        extras.append(f"Death cross en {death} activo(s) - señal bajista fuerte.")
    if oversold > 0:
        extras.append(f"{oversold} activo(s) en zona de sobreventa - posible rebote.")

    if extras:
        base += " " + " ".join(extras)

    return base


# === FORMATEADOR DE TEXTO ===

def format_report_text(report: Report) -> str:
    """
    Genera la versión texto legible del informe.
    Esto se usa para logging y para mostrar en consola.
    """
    lines = []
    lines.append(f"\n{'='*60}")
    lines.append(f" INFORME DIARIO - {report.date}")
    lines.append(f"{'='*60}")

    # Resumen
    lines.append(f"\n RESUMEN DEL MERCADO")
    lines.append(f"   {report.summary}")

    # Cripto
    crypto = report.crypto_section or {}
    if crypto.get("assets"):
        lines.append(f"\n CRIPTOMONEDAS ({crypto.get('count', 0)} activos)")
        for c in crypto["assets"]:
            trend_icon = {"bullish": "", "bearish": "", "lateral": ""}.get(
                c.get("trend"), "[O]"
            )
            lines.append(
                f"   {trend_icon} {c['symbol']}: ${c.get('price', '?'):,.2f} "
                f"| {c.get('trend', '?')} | RSI: {c.get('rsi', '?')} "
                f"| Cambio: {c.get('change', 0):+.2f}%"
            )
        if crypto.get("top_gainer"):
            lines.append(f"    Top gainer: {crypto['top_gainer']}")
        if crypto.get("top_loser"):
            lines.append(f"    Top loser: {crypto['top_loser']}")

    # Acciones
    stocks = report.stocks_section or {}
    if stocks.get("assets"):
        lines.append(f"\n ACCIONES ({stocks.get('count', 0)} activos)")
        for s in stocks["assets"]:
            trend_icon = {"bullish": "", "bearish": "", "lateral": ""}.get(
                s.get("trend"), "[O]"
            )
            lines.append(
                f"   {trend_icon} {s['symbol']}: ${s.get('price', '?'):,.2f} "
                f"| {s.get('trend', '?')} | Cambio: {s.get('change', 0):+.2f}%"
            )

    # Trading
    trading = report.trading_section or {}
    opps = trading.get("opportunities", [])
    if opps:
        lines.append(f"\n OPORTUNIDADES DE TRADING ({len(opps)})")
        for o in opps:
            lines.append(
                f"   {'' if o['direction'] == 'LONG' else ''} "
                f"{o['symbol']} {o['direction']} "
                f"(confianza: {o.get('confidence', '?')})"
            )
            lines.append(f"      Entry: ${o.get('entry_zone', '?'):,.2f}")
            lines.append(f"      SL: ${o.get('stop_loss', '?'):,.2f}")
            lines.append(f"      TP: ${o.get('take_profit', '?'):,.2f}")
            if o.get("risk_reward"):
                lines.append(f"      R:R = 1:{o['risk_reward']}")
            lines.append(f"      Razones: {', '.join(o.get('reasons', []))}")
    else:
        lines.append(f"\n TRADING: Sin oportunidades claras detectadas")

    # Forex
    forex = trading.get("forex", [])
    if forex:
        lines.append(f"\n    FOREX")
        for f in forex:
            lines.append(
                f"      {f['symbol']}: {f.get('price', '?'):.4f} "
                f"| {f.get('trend', '?')} | {f.get('change', 0):+.2f}%"
            )

    # Riesgos
    lines.append(f"\nWARN: RIESGOS")
    lines.append(f"   {report.risks}")

    # Insight
    lines.append(f"\n INSIGHT DEL DÍA")
    lines.append(f"   {report.insight}")

    lines.append(f"\n{'='*60}\n")

    return "\n".join(lines)
