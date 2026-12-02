from __future__ import annotations

from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
import pandas as pd
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_portfolio
from app.core.db import get_db
from app.engines.strategy.allocation import compute_allocation
from app.engines.strategy.optimizer import run_portfolio_optimization
from app.engines.strategy.rebalancing import compute_rebalancing_plan
from app.engines.strategy.risk_metrics import (
    compute_correlation_matrix,
    compute_risk_metrics,
    run_scenario_simulation,
)
from app.engines.strategy.valuation import valuate_portfolio
from app.integrations.market_data import get_market_data_service
from app.models.entities import Holding, Notification, Portfolio, PortfolioTransaction, User
from app.orchestrator.tools import analyze_portfolio_tool
from app.schemas.research import PortfolioCreate, PortfolioRename, TransactionCreate, TransactionRead

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class ScenarioRequest(BaseModel):
    scenario_type: str = "MARKET_SHOCK"
    shock_percent: Decimal = Decimal("-10.0")
    target: Optional[str] = None


@router.get("/list")
def list_portfolios(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(Portfolio).filter(Portfolio.user_id == user.id).order_by(Portfolio.id.asc()).all()
    return [
        {"id": p.id, "name": p.name, "base_currency": p.base_currency, "virtual_cash_inr": str(p.virtual_cash_inr)}
        for p in items
    ]


@router.post("/create")
def create_portfolio(
    payload: PortfolioCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = Portfolio(user_id=user.id, name=payload.name.strip(), base_currency=payload.base_currency.upper())
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"id": p.id, "name": p.name, "base_currency": p.base_currency, "virtual_cash_inr": str(p.virtual_cash_inr)}


@router.patch("/{portfolio_id}")
def rename_portfolio(
    portfolio_id: int,
    payload: PortfolioRename,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = db.query(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == user.id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    p.name = payload.name.strip()
    db.commit()
    return {"id": p.id, "name": p.name}


@router.delete("/{portfolio_id}")
def delete_portfolio(
    portfolio_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = db.query(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == user.id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    db.delete(p)
    db.commit()
    return {"status": "deleted"}


@router.get("/summary")
def portfolio_summary(portfolio: Portfolio = Depends(get_user_portfolio)):
    valuation = valuate_portfolio(portfolio)
    allocation = compute_allocation(valuation)
    return {"valuation": valuation, "allocation": allocation}


@router.get("/transactions", response_model=list[TransactionRead])
def list_transactions(
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    return (
        db.query(PortfolioTransaction)
        .filter(PortfolioTransaction.portfolio_id == portfolio.id)
        .order_by(PortfolioTransaction.transaction_date.desc(), PortfolioTransaction.id.desc())
        .all()
    )


@router.post("/transactions", response_model=TransactionRead)
def add_manual_transaction(
    payload: TransactionCreate,
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    mds = get_market_data_service()
    sym = mds.normalize_symbol(payload.symbol, default_exchange=payload.exchange) if payload.asset_type != "MUTUAL_FUND" else payload.symbol
    fx = mds.get_fx_rate(payload.currency, "INR")

    holding = (
        db.query(Holding)
        .filter(
            Holding.portfolio_id == portfolio.id,
            Holding.symbol == sym,
            Holding.exchange == payload.exchange.upper(),
        )
        .first()
    )

    if payload.side == "SELL":
        if holding is None or Decimal(holding.quantity) < payload.quantity:
            raise HTTPException(status_code=400, detail="Insufficient holding quantity for SELL transaction")
        holding.quantity = Decimal(holding.quantity) - payload.quantity
    else:
        if holding is None:
            holding = Holding(
                portfolio_id=portfolio.id,
                symbol=sym,
                asset_type=payload.asset_type,
                exchange=payload.exchange.upper(),
                currency=payload.currency.upper(),
                sector=payload.sector,
                quantity=payload.quantity,
                avg_cost_original=payload.price_per_unit,
                avg_cost_inr=(payload.price_per_unit * fx).quantize(Decimal("0.0001")),
            )
            db.add(holding)
        else:
            old_qty = Decimal(holding.quantity)
            new_qty = old_qty + payload.quantity
            total_orig = (old_qty * Decimal(holding.avg_cost_original)) + (payload.quantity * payload.price_per_unit)
            holding.quantity = new_qty
            holding.avg_cost_original = (total_orig / new_qty).quantize(Decimal("0.00000001"))
            holding.avg_cost_inr = (holding.avg_cost_original * fx).quantize(Decimal("0.0001"))

    txn = PortfolioTransaction(
        portfolio_id=portfolio.id,
        symbol=sym,
        asset_type=payload.asset_type,
        exchange=payload.exchange.upper(),
        currency=payload.currency.upper(),
        sector=payload.sector,
        side=payload.side,
        quantity=payload.quantity,
        price_per_unit=payload.price_per_unit,
        fees=payload.fees,
        transaction_date=payload.transaction_date,
        notes=payload.notes,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.get("/risk")
def portfolio_risk(portfolio: Portfolio = Depends(get_user_portfolio)):
    mds = get_market_data_service()
    returns_frames: list[pd.Series] = []
    for h in portfolio.holdings:
        if h.asset_type == "MUTUAL_FUND" or h.quantity <= 0:
            continue
        try:
            hist = mds.get_history(h.symbol, period="1y", interval="1d")
            bars = hist.get("bars", [])
            if bars:
                df = pd.DataFrame(bars)
                df["date"] = pd.to_datetime(df["date"])
                returns_frames.append(df.set_index("date")["close"].pct_change().rename(h.symbol))
        except Exception:
            continue

    if not returns_frames:
        return compute_risk_metrics(pd.Series(dtype=float))

    df_all = pd.concat(returns_frames, axis=1)
    combined = df_all.mean(axis=1)
    bench = None
    try:
        b_hist = mds.get_history("^NSEI", period="1y", interval="1d")
        bdf = pd.DataFrame(b_hist.get("bars", []))
        if not bdf.empty:
            bdf["date"] = pd.to_datetime(bdf["date"])
            bench = bdf.set_index("date")["close"].pct_change()
    except Exception:
        pass

    metrics = compute_risk_metrics(combined, benchmark_returns=bench)
    metrics["correlation"] = compute_correlation_matrix(df_all)
    return metrics


@router.post("/scenario")
def portfolio_scenario(
    req: ScenarioRequest,
    portfolio: Portfolio = Depends(get_user_portfolio),
):
    valuation = valuate_portfolio(portfolio)
    return run_scenario_simulation(
        valuation=valuation,
        scenario_type=req.scenario_type,
        shock_percent=req.shock_percent,
        target=req.target,
    )


@router.get("/report")
def portfolio_report(
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    return analyze_portfolio_tool(db, portfolio)


@router.post("/optimize")
def optimize_portfolio(
    symbols: Optional[list[str]] = None,
    portfolio: Portfolio = Depends(get_user_portfolio),
):
    target_symbols = symbols or [
        h.symbol for h in portfolio.holdings if h.asset_type != "MUTUAL_FUND" and h.quantity > 0
    ]
    if len(target_symbols) < 2:
        raise HTTPException(
            status_code=400, detail="At least 2 equity/ETF symbols are required for optimization"
        )
    try:
        opt = run_portfolio_optimization(target_symbols)
        valuation = valuate_portfolio(portfolio)
        target_weights = {k: Decimal(v) for k, v in opt["weights"].items()}
        rebalance = compute_rebalancing_plan(valuation, target_weights)
        return {"optimization": opt, "rebalancing": rebalance}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/notifications")
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "category": n.category,
            "is_read": n.is_read,
            "metadata": n.metadata_json,
            "created_at": n.created_at,
        }
        for n in items
    ]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == user.id)
        .first()
    )
    if notif is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"status": "ok"}
