"""
routes/trades.py - Endpoints del Trading Journal.

POST   /trades          → Registrar operación
GET    /trades          → Listar operaciones
GET    /trades/stats    → Métricas del journal
GET    /trades/{id}     → Detalle de una operación
PATCH  /trades/{id}     → Actualizar/cerrar operación
DELETE /trades/{id}     → Eliminar operación
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime
from typing import Optional

from app.database import get_db
from app.models.trade import Trade
from app.schemas.trade import TradeCreate, TradeUpdate, TradeResponse, TradeStats

router = APIRouter(prefix="/trades", tags=["Trading Journal"])


@router.post("/", response_model=TradeResponse, status_code=201)
def create_trade(
    trade_data: TradeCreate,
    db: Session = Depends(get_db),
):
    """Registrar una nueva operación."""
    trade = Trade(
        symbol=trade_data.symbol.upper(),
        trade_type=trade_data.trade_type.lower(),
        entry_price=trade_data.entry_price,
        stop_loss=trade_data.stop_loss,
        take_profit=trade_data.take_profit,
        notes=trade_data.notes,
        status="open",
    )
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return trade


@router.get("/", response_model=list[TradeResponse])
def get_trades(
    status: Optional[str] = Query(None, description="Filtrar: open, closed, cancelled"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Listar operaciones del journal."""
    query = db.query(Trade).order_by(desc(Trade.opened_at))

    if status:
        query = query.filter(Trade.status == status)

    return query.limit(limit).all()


@router.get("/stats", response_model=TradeStats)
def get_trade_stats(
    db: Session = Depends(get_db),
):
    """Métricas generales del trading journal."""
    all_trades = db.query(Trade).all()
    closed_trades = [t for t in all_trades if t.status == "closed"]
    open_trades = [t for t in all_trades if t.status == "open"]

    # Calcular win rate
    winning = [t for t in closed_trades if t.pnl and float(t.pnl) > 0]
    win_rate = (len(winning) / len(closed_trades) * 100) if closed_trades else None

    # PnL stats
    pnls = [float(t.pnl) for t in closed_trades if t.pnl is not None]
    pnl_percents = [float(t.pnl_percent) for t in closed_trades if t.pnl_percent is not None]

    return TradeStats(
        total_trades=len(all_trades),
        open_trades=len(open_trades),
        closed_trades=len(closed_trades),
        win_rate=round(win_rate, 2) if win_rate else None,
        total_pnl=round(sum(pnls), 2) if pnls else None,
        avg_pnl_percent=round(sum(pnl_percents) / len(pnl_percents), 2) if pnl_percents else None,
        best_trade=max(pnls) if pnls else None,
        worst_trade=min(pnls) if pnls else None,
    )


@router.get("/{trade_id}", response_model=TradeResponse)
def get_trade(
    trade_id: int,
    db: Session = Depends(get_db),
):
    """Detalle de una operación específica."""
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade no encontrado")
    return trade


@router.patch("/{trade_id}", response_model=TradeResponse)
def update_trade(
    trade_id: int,
    trade_data: TradeUpdate,
    db: Session = Depends(get_db),
):
    """
    Actualizar o cerrar una operación.
    Si se pasa exit_price, calcula PnL automáticamente.
    """
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade no encontrado")

    # Actualizar campos que vengan
    update_dict = trade_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(trade, key, value)

    # Si se cierra el trade, calcular PnL
    if trade_data.exit_price and trade.entry_price:
        entry = float(trade.entry_price)
        exit_p = float(trade_data.exit_price)

        if trade.trade_type == "long":
            trade.pnl = round(exit_p - entry, 8)
            trade.pnl_percent = round(((exit_p - entry) / entry) * 100, 4)
        else:  # short
            trade.pnl = round(entry - exit_p, 8)
            trade.pnl_percent = round(((entry - exit_p) / entry) * 100, 4)

        trade.status = "closed"
        trade.closed_at = datetime.utcnow()

    db.commit()
    db.refresh(trade)
    return trade


@router.delete("/{trade_id}", status_code=204)
def delete_trade(
    trade_id: int,
    db: Session = Depends(get_db),
):
    """Eliminar una operación del journal."""
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade no encontrado")

    db.delete(trade)
    db.commit()
