"""
routes/market.py - Endpoints de datos de mercado.

GET /market-data          → Últimos datos de todos los activos
GET /market-data/{symbol} → Historial de un activo específico
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.market_data import MarketData
from app.schemas.market import MarketDataResponse

router = APIRouter(prefix="/market-data", tags=["Market Data"])


@router.get("/", response_model=list[MarketDataResponse])
def get_latest_market_data(
    asset_type: Optional[str] = Query(None, description="Filtrar por tipo: crypto, stock, forex"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Devuelve los datos de mercado más recientes.
    Opcional: filtrar por asset_type (crypto, stock, forex).
    """
    query = db.query(MarketData).order_by(desc(MarketData.fetched_at))

    if asset_type:
        query = query.filter(MarketData.asset_type == asset_type)

    return query.limit(limit).all()


@router.get("/{symbol}", response_model=list[MarketDataResponse])
def get_market_data_by_symbol(
    symbol: str,
    days: int = Query(7, ge=1, le=90, description="Días de historial"),
    db: Session = Depends(get_db),
):
    """
    Devuelve el historial de precios de un activo específico.
    Por defecto últimos 7 días.
    """
    since = datetime.utcnow() - timedelta(days=days)

    return (
        db.query(MarketData)
        .filter(MarketData.symbol == symbol.upper())
        .filter(MarketData.fetched_at >= since)
        .order_by(desc(MarketData.fetched_at))
        .all()
    )
