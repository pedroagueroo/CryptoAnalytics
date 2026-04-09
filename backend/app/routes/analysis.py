"""
routes/analysis.py - Endpoints de análisis.

GET  /analysis/{symbol}  → Análisis individual de un activo
GET  /analysis/overview   → Análisis general del mercado
POST /analysis/run        → Ejecutar análisis manualmente
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.services.analysis_engine import analyze_asset, run_full_analysis

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.get("/overview")
def get_market_overview(
    db: Session = Depends(get_db),
):
    """
    Ejecuta el análisis completo y devuelve el overview del mercado.
    Incluye clasificación general + análisis de cada activo.
    """
    result = run_full_analysis(db)
    return result


@router.get("/{symbol}")
def get_asset_analysis(
    symbol: str,
    days: int = 30,
    db: Session = Depends(get_db),
):
    """
    Análisis detallado de un activo específico.
    Incluye indicadores técnicos, tendencia, niveles.
    """
    analysis = analyze_asset(symbol.upper(), db, days=days)

    if analysis.get("trend") == "insufficient_data":
        raise HTTPException(
            status_code=404,
            detail=f"Datos insuficientes para {symbol}: {analysis.get('error', '')}",
        )

    return analysis


@router.post("/run")
def trigger_analysis(
    db: Session = Depends(get_db),
):
    """
    Ejecuta el análisis completo manualmente.
    Útil para testing sin esperar al scheduler.
    """
    try:
        result = run_full_analysis(db)
        return {
            "status": "ok",
            "market_status": result["market_status"],
            "total_analyzed": result["total_analyzed"],
            "timestamp": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
