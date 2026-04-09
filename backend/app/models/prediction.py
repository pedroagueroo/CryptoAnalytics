"""
models/prediction.py - Modelo para predicciones v2.

Campos expandidos para soportar:
- Predicciones corto y mediano plazo
- Nivel de confianza
- Señales individuales que componen la predicción
- Campo features_json para futuro ML (guardar el input del modelo)
"""

from sqlalchemy import Column, Integer, String, Numeric, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)

    # Probabilidades (siempre suman 100)
    prob_up = Column(Numeric(5, 2), nullable=False)
    prob_down = Column(Numeric(5, 2), nullable=False)
    prob_lateral = Column(Numeric(5, 2), nullable=False)

    # Dirección dominante y confianza
    direction = Column(String(10), nullable=False)          # up, down, lateral
    confidence = Column(String(10), nullable=False)         # high, medium, low
    confidence_score = Column(Numeric(5, 2), nullable=True) # 0-100 numérico

    # Timeframe
    timeframe = Column(String(10), nullable=False)          # short, medium

    # Niveles clave
    support = Column(Numeric(18, 8), nullable=True)
    resistance = Column(Numeric(18, 8), nullable=True)
    current_price = Column(Numeric(18, 8), nullable=True)

    # Justificación
    justification = Column(Text, nullable=True)
    scenario_main = Column(Text, nullable=True)
    scenario_alt = Column(Text, nullable=True)

    # Señales individuales que formaron esta predicción
    # Ejemplo: {"trend": 2, "rsi": 1, "ma_cross": 3, "volume": 0, "volatility": -1}
    signals_breakdown = Column(JSONB, nullable=True)

    # Features usadas (para futuro ML - guardar el input del modelo)
    # Ejemplo: {"sma_7": 65000, "sma_21": 63000, "rsi": 55.3, "volatility_cv": 4.2, ...}
    features_json = Column(JSONB, nullable=True)

    # Metadata
    model_version = Column(String(20), default="rules_v2")  # Para trackear qué modelo generó esto
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return (
            f"<Prediction {self.symbol} {self.direction} "
            f"({self.confidence}) UP:{self.prob_up}% DOWN:{self.prob_down}%>"
        )
