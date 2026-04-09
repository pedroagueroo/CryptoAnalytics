"""
schemas/report.py - Schemas Pydantic para informes diarios.
"""

from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, Any


class ReportResponse(BaseModel):
    id: int
    date: date
    market_status: str
    summary: Optional[str] = None
    crypto_section: Optional[Any] = None
    stocks_section: Optional[Any] = None
    trading_section: Optional[Any] = None
    risks: Optional[str] = None
    insight: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
