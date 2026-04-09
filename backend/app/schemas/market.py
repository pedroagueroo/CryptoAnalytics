"""
schemas/market.py - Schemas Pydantic para market data.

Validan lo que entra y sale de la API.
FastAPI los usa automáticamente para documentación y validación.
"""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class MarketDataResponse(BaseModel):
    """Lo que devuelve GET /market-data"""
    id: int
    symbol: str
    asset_type: str
    price: float
    change_24h: Optional[float] = None
    volume: Optional[float] = None
    market_cap: Optional[float] = None
    fetched_at: datetime

    class Config:
        from_attributes = True  # Permite convertir desde SQLAlchemy model


class MarketDataCreate(BaseModel):
    """Para insertar datos manualmente (testing)"""
    symbol: str
    asset_type: str
    price: float
    change_24h: Optional[float] = None
    volume: Optional[float] = None
    market_cap: Optional[float] = None
