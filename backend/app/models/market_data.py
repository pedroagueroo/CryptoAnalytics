"""
models/market_data.py - Modelo para datos de mercado.

Almacena precios, volúmenes y cambios de todos los activos
(crypto, acciones, forex). Un registro por activo por fetch.
"""

from sqlalchemy import Column, Integer, String, Numeric, DateTime, Index
from sqlalchemy.sql import func
from app.database import Base


class MarketData(Base):
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)       # BTC, ETH, AAPL, EUR/USD
    asset_type = Column(String(10), nullable=False)                # crypto, stock, forex
    price = Column(Numeric(18, 8), nullable=False)                 # Precio actual
    change_24h = Column(Numeric(10, 4), nullable=True)             # Cambio % 24h
    volume = Column(Numeric(20, 2), nullable=True)                 # Volumen de trading
    market_cap = Column(Numeric(20, 2), nullable=True)             # Market cap (nullable para forex)
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())

    # Índice compuesto para queries frecuentes: "dame el último precio de BTC"
    __table_args__ = (
        Index("ix_market_symbol_date", "symbol", "fetched_at"),
    )

    def __repr__(self):
        return f"<MarketData {self.symbol} ${self.price} @ {self.fetched_at}>"
