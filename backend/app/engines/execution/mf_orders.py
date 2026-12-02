from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.engines.execution.paper_broker import execute_approved_order, propose_paper_order
from app.integrations.market_data import MarketDataService, get_market_data_service
from app.models.entities import Portfolio, User


def propose_mf_order_by_inr(
    db: Session,
    user: User,
    portfolio: Portfolio,
    scheme_code: str,
    side: str,
    amount_inr: Decimal,
    idempotency_key: str | None = None,
    market_data: MarketDataService | None = None,
) -> dict:
    """Propose an Indian Mutual Fund order at latest NAV by INR amount."""
    mds = market_data or get_market_data_service()
    mf = mds.get_mf_nav(scheme_code)
    nav = Decimal(str(mf["nav"]))
    if nav <= 0:
        raise ValueError(f"Invalid NAV for scheme {scheme_code}")

    units = (amount_inr / nav).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return propose_paper_order(
        db=db,
        user=user,
        portfolio=portfolio,
        symbol=scheme_code,
        side=side,
        quantity=units,
        asset_type="MUTUAL_FUND",
        exchange_identifier="AMFI",
        idempotency_key=idempotency_key,
        notes=f"MF NAV Execution ({mf.get('scheme_name', scheme_code)})",
        market_data=mds,
    )


def execute_mf_order(db: Session, order_id: int, user_id: int):
    return execute_approved_order(db=db, order_id=order_id, user_id=user_id)
