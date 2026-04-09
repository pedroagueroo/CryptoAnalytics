"""
routes/reports.py - Endpoints de informes diarios.

GET /reports/latest  → Último informe
GET /reports/        → Lista de informes
GET /reports/{date}  → Informe de una fecha específica
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date

from app.database import get_db
from app.models.report import Report
from app.schemas.report import ReportResponse

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/latest", response_model=ReportResponse)
def get_latest_report(
    db: Session = Depends(get_db),
):
    """Devuelve el informe más reciente."""
    report = db.query(Report).order_by(desc(Report.date)).first()

    if not report:
        raise HTTPException(status_code=404, detail="No hay informes disponibles")

    return report


@router.get("/", response_model=list[ReportResponse])
def get_reports(
    limit: int = Query(10, ge=1, le=30),
    db: Session = Depends(get_db),
):
    """Lista de informes ordenados por fecha."""
    return db.query(Report).order_by(desc(Report.date)).limit(limit).all()


@router.get("/{report_date}", response_model=ReportResponse)
def get_report_by_date(
    report_date: date,
    db: Session = Depends(get_db),
):
    """Informe de una fecha específica (formato: YYYY-MM-DD)."""
    report = db.query(Report).filter(Report.date == report_date).first()

    if not report:
        raise HTTPException(status_code=404, detail=f"No hay informe para {report_date}")

    return report
