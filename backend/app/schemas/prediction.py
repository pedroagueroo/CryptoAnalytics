"""
schemas/prediction.py - Schemas Pydantic para predicciones v2.
"""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Any


class PredictionResponse(BaseModel):
    id: int
    symbol: str
    prob_up: float
    prob_down: float
    prob_lateral: float
    direction: str
    confidence: str
    confidence_score: Optional[float] = None
    timeframe: str
    support: Optional[float] = None
    resistance: Optional[float] = None
    current_price: Optional[float] = None
    justification: Optional[str] = None
    scenario_main: Optional[str] = None
    scenario_alt: Optional[str] = None
    signals_breakdown: Optional[Any] = None
    model_version: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PredictionSummary(BaseModel):
    """Resumen compacto para el dashboard"""
    symbol: str
    direction: str
    prob_up: float
    prob_down: float
    prob_lateral: float
    confidence: str
    timeframe: str
    current_price: Optional[float] = None
