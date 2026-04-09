"""
schemas/trade.py - Schemas Pydantic para el Trading Journal.

Incluye schemas para crear, actualizar y responder trades.
"""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TradeCreate(BaseModel):
    """Para registrar una nueva operación"""
    symbol: str
    trade_type: str          # long o short
    entry_price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    notes: Optional[str] = None


class TradeUpdate(BaseModel):
    """Para cerrar o actualizar una operación"""
    exit_price: Optional[float] = None
    status: Optional[str] = None       # closed, cancelled
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    notes: Optional[str] = None


class TradeResponse(BaseModel):
    id: int
    symbol: str
    trade_type: str
    entry_price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    exit_price: Optional[float] = None
    status: str
    pnl: Optional[float] = None
    pnl_percent: Optional[float] = None
    notes: Optional[str] = None
    opened_at: datetime
    closed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TradeStats(BaseModel):
    """Métricas del journal"""
    total_trades: int
    open_trades: int
    closed_trades: int
    win_rate: Optional[float] = None       # % de trades ganadores
    total_pnl: Optional[float] = None      # Ganancia/pérdida total
    avg_pnl_percent: Optional[float] = None  # ROI promedio
    best_trade: Optional[float] = None
    worst_trade: Optional[float] = None
