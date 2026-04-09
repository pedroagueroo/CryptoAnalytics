"""
models/trade.py - Modelo para el Trading Journal.

Registra cada operación del usuario con entry, SL, TP,
resultado y notas personales.
"""

from sqlalchemy import Column, Integer, String, Numeric, Text, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)
    trade_type = Column(String(5), nullable=False)               # long, short
    entry_price = Column(Numeric(18, 8), nullable=False)
    stop_loss = Column(Numeric(18, 8), nullable=True)
    take_profit = Column(Numeric(18, 8), nullable=True)
    exit_price = Column(Numeric(18, 8), nullable=True)           # Null hasta cerrar
    status = Column(String(10), nullable=False, default="open")  # open, closed, cancelled
    pnl = Column(Numeric(18, 8), nullable=True)                  # Ganancia/pérdida
    pnl_percent = Column(Numeric(10, 4), nullable=True)          # ROI del trade
    notes = Column(Text, nullable=True)                          # Notas personales
    opened_at = Column(DateTime(timezone=True), server_default=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<Trade {self.symbol} {self.trade_type} status={self.status}>"
