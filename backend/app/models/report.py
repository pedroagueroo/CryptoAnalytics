"""
models/report.py - Modelo para informes diarios.

Un registro por día. Las secciones de cripto/acciones/trading
se guardan como JSONB para flexibilidad.
"""

from sqlalchemy import Column, Integer, String, Date, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, index=True)   # Un reporte por día
    market_status = Column(String(10), nullable=False)              # bullish, bearish, lateral
    summary = Column(Text, nullable=True)                          # Resumen general
    crypto_section = Column(JSONB, nullable=True)                  # Datos de cripto
    stocks_section = Column(JSONB, nullable=True)                  # Datos de acciones
    trading_section = Column(JSONB, nullable=True)                 # Oportunidades
    risks = Column(Text, nullable=True)                            # Factores de riesgo
    insight = Column(Text, nullable=True)                          # Insight del día
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Report {self.date} status={self.market_status}>"
