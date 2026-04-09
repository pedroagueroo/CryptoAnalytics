"""
routes/predictions.py - Endpoints de predicciones.

GET /predictions/today    → Predicciones del día
GET /predictions/{symbol} → Predicciones de un activo
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timedelta

from app.database import get_db
from app.models.prediction import Prediction
from app.schemas.prediction import PredictionResponse

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("/today", response_model=list[PredictionResponse])
def get_today_predictions(
    db: Session = Depends(get_db),
):
    """Predicciones generadas hoy."""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0)

    return (
        db.query(Prediction)
        .filter(Prediction.created_at >= today_start)
        .order_by(desc(Prediction.created_at))
        .all()
    )


@router.get("/{symbol}", response_model=list[PredictionResponse])
def get_predictions_by_symbol(
    symbol: str,
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
):
    """Historial de predicciones de un activo."""
    since = datetime.utcnow() - timedelta(days=days)

    return (
        db.query(Prediction)
        .filter(Prediction.symbol == symbol.upper())
        .filter(Prediction.created_at >= since)
        .order_by(desc(Prediction.created_at))
        .all()
    )
