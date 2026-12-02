from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.integrations.market_data import get_market_data_service
from app.models.entities import Notification, PriceAlert, User
from app.schemas.research import AlertCreate, AlertRead, AlertUpdate

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRead])
def list_alerts(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(PriceAlert)
        .filter(PriceAlert.user_id == user.id)
        .order_by(PriceAlert.created_at.desc())
        .all()
    )


@router.post("", response_model=AlertRead)
def create_alert(
    payload: AlertCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mds = get_market_data_service()
    norm_sym = mds.normalize_symbol(payload.symbol) if payload.alert_type != "PORTFOLIO_LOSS_PCT" else "PORTFOLIO"
    alert = PriceAlert(
        user_id=user.id,
        symbol=norm_sym,
        alert_type=payload.alert_type,
        threshold=payload.threshold,
        is_active=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.patch("/{alert_id}", response_model=AlertRead)
def update_alert(
    alert_id: int,
    payload: AlertUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    if payload.threshold is not None:
        alert.threshold = payload.threshold
    if payload.is_active is not None:
        alert.is_active = payload.is_active
    db.commit()
    db.refresh(alert)
    return alert


@router.delete("/{alert_id}")
def delete_alert(
    alert_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
    return {"status": "deleted"}


@router.post("/evaluate")
def evaluate_alerts(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alerts = db.query(PriceAlert).filter(PriceAlert.user_id == user.id, PriceAlert.is_active.is_(True)).all()
    mds = get_market_data_service()
    triggered = 0

    for alert in alerts:
        if alert.alert_type == "PORTFOLIO_LOSS_PCT":
            continue
        try:
            q = mds.get_quote(alert.symbol)
            price = Decimal(str(q["price"]))
            chg_pct = Decimal(str(q.get("change_percent", "0")))
        except Exception:
            continue

        hit = False
        val = price
        if alert.alert_type == "PRICE_ABOVE" and price >= Decimal(alert.threshold):
            hit = True
        elif alert.alert_type == "PRICE_BELOW" and price <= Decimal(alert.threshold):
            hit = True
        elif alert.alert_type == "CHANGE_PCT_ABOVE" and chg_pct >= Decimal(alert.threshold):
            hit = True
            val = chg_pct
        elif alert.alert_type == "CHANGE_PCT_BELOW" and chg_pct <= Decimal(alert.threshold):
            hit = True
            val = chg_pct

        if hit:
            alert.triggered_at = datetime.now(timezone.utc)
            alert.last_triggered_value = val
            alert.is_active = False
            db.add(
                Notification(
                    user_id=user.id,
                    title=f"Alert Triggered: {alert.symbol}",
                    message=f"{alert.symbol} met {alert.alert_type} threshold {alert.threshold} (Observed: {val}).",
                    severity="WARNING",
                    category="PRICE_ALERT",
                )
            )
            triggered += 1

    if triggered:
        db.commit()
    return {"evaluated": len(alerts), "triggered": triggered}
