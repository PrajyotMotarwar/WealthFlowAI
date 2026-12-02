from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_portfolio
from app.core.db import get_db
from app.engines.execution.mf_orders import propose_mf_order_by_inr
from app.engines.execution.paper_broker import (
    execute_approved_order,
    propose_paper_order,
    reject_order,
)
from app.engines.execution.sip_scheduler import run_due_sip_swp_plans
from app.models.entities import Order, Portfolio, SIPPlan, User
from app.schemas.portfolio import OrderCreateProposal, OrderRead, SIPPlanCreate, SIPPlanRead

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("", response_model=list[OrderRead])
def list_orders(
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    return (
        db.query(Order)
        .filter(Order.portfolio_id == portfolio.id)
        .order_by(Order.created_at.desc())
        .all()
    )


@router.post("/propose")
def propose_order(
    payload: OrderCreateProposal,
    user: User = Depends(get_current_user),
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    try:
        res = propose_paper_order(
            db=db,
            user=user,
            portfolio=portfolio,
            symbol=payload.symbol,
            side=payload.side,
            quantity=payload.quantity,
            asset_type=payload.asset_type,
            exchange_identifier=payload.exchange_identifier,
            idempotency_key=payload.idempotency_key,
            notes=payload.notes,
        )
        return {
            "order": OrderRead.model_validate(res["order"]),
            "warnings": res["warnings"],
            "idempotent_replay": res["idempotent_replay"],
            "label": "Paper Trading — Virtual Funds",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/propose-mf")
def propose_mf_order(
    scheme_code: str,
    side: str,
    amount_inr: Decimal,
    user: User = Depends(get_current_user),
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    try:
        res = propose_mf_order_by_inr(
            db=db,
            user=user,
            portfolio=portfolio,
            scheme_code=scheme_code,
            side=side,
            amount_inr=amount_inr,
        )
        return {
            "order": OrderRead.model_validate(res["order"]),
            "warnings": res["warnings"],
            "label": "Paper Trading — Virtual Funds",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{order_id}/approve", response_model=OrderRead)
def approve_and_execute(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return execute_approved_order(db=db, order_id=order_id, user_id=user.id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{order_id}/reject", response_model=OrderRead)
def reject_proposed_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return reject_order(db=db, order_id=order_id, user_id=user.id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/sip-plans", response_model=list[SIPPlanRead])
def list_sip_plans(
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    return (
        db.query(SIPPlan)
        .filter(SIPPlan.portfolio_id == portfolio.id)
        .order_by(SIPPlan.created_at.desc())
        .all()
    )


@router.post("/sip-plans", response_model=SIPPlanRead)
def create_sip_plan(
    payload: SIPPlanCreate,
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    plan = SIPPlan(
        portfolio_id=portfolio.id,
        plan_type=payload.plan_type,
        symbol=payload.symbol.upper(),
        asset_type=payload.asset_type,
        scheme_code=payload.scheme_code,
        amount_inr=payload.amount_inr,
        step_up_percent=payload.step_up_percent,
        frequency=payload.frequency,
        day_of_month=payload.day_of_month,
        next_run_date=payload.next_run_date or date.today(),
        is_active=True,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.post("/sip-plans/{plan_id}/toggle", response_model=SIPPlanRead)
def toggle_sip_plan(
    plan_id: int,
    portfolio: Portfolio = Depends(get_user_portfolio),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(SIPPlan)
        .filter(SIPPlan.id == plan_id, SIPPlan.portfolio_id == portfolio.id)
        .first()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="SIP/SWP plan not found")
    plan.is_active = not plan.is_active
    db.commit()
    db.refresh(plan)
    return plan


@router.post("/sip-plans/run-due")
def trigger_due_sips(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    count = run_due_sip_swp_plans(db=db)
    return {"executed_installments": count}
