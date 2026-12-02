from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import uuid

from sqlalchemy.orm import Session

from app.engines.guidance.validator import validate_trade_proposal
from app.engines.strategy.valuation import valuate_portfolio
from app.integrations.market_data import MarketDataService, get_market_data_service
from app.models.entities import AuditLog, Holding, Order, Portfolio, User


def _q4(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def propose_paper_order(
    db: Session,
    user: User,
    portfolio: Portfolio,
    symbol: str,
    side: str,
    quantity: Decimal,
    asset_type: str = "EQUITY",
    exchange_identifier: str = "NSE",
    idempotency_key: str | None = None,
    notes: str | None = None,
    market_data: MarketDataService | None = None,
) -> dict:
    """
    Create a PENDING_APPROVAL paper order proposal.
    Never executes immediately; requires explicit human approval.
    """
    idem_key = idempotency_key or str(uuid.uuid4())
    existing = db.query(Order).filter(Order.idempotency_key == idem_key).first()
    if existing is not None:
        return {"order": existing, "warnings": [], "idempotent_replay": True}

    mds = market_data or get_market_data_service()
    if asset_type == "MUTUAL_FUND":
        mf = mds.get_mf_nav(symbol)
        unit_price = Decimal(str(mf["nav"]))
        currency = "INR"
        exchange_id = "AMFI"
    else:
        quote = mds.get_quote(symbol)
        unit_price = Decimal(str(quote["price"]))
        currency = quote.get("currency", "INR" if symbol.endswith((".NS", ".BO")) else "USD")
        exchange_id = quote.get("exchange", exchange_identifier)

    fx_rate = mds.get_fx_rate(currency, "INR")
    original_amount = _q4(unit_price * quantity)
    inr_equivalent = _q4(original_amount * fx_rate)

    valuation = valuate_portfolio(portfolio, market_data=mds)
    total_val_inr = Decimal(str(valuation["total_value_inr"]))
    existing_holding = next(
        (h for h in portfolio.holdings if h.symbol.upper() == symbol.upper()),
        None,
    )
    existing_qty = Decimal(existing_holding.quantity) if existing_holding else Decimal("0")
    existing_val_inr = Decimal("0")
    for hv in valuation.get("holdings", []):
        if hv["symbol"].upper() == symbol.upper():
            existing_val_inr = Decimal(str(hv["market_value_inr"]))
            break

    validation = validate_trade_proposal(
        side=side,
        symbol=symbol,
        quantity=quantity,
        inr_equivalent=inr_equivalent,
        virtual_cash_inr=Decimal(portfolio.virtual_cash_inr),
        total_portfolio_value_inr=total_val_inr,
        existing_symbol_value_inr=existing_val_inr,
        existing_quantity=existing_qty,
        risk_profile=user.risk_profile,
    )
    if not validation.is_valid:
        raise ValueError("; ".join(validation.errors))

    order = Order(
        portfolio_id=portfolio.id,
        idempotency_key=idem_key,
        symbol=symbol.upper(),
        asset_type=asset_type,
        side=side.upper(),
        quantity=quantity,
        unit_price_original=unit_price,
        original_currency=currency,
        original_amount=original_amount,
        exchange_rate_used=fx_rate,
        inr_equivalent=inr_equivalent,
        exchange_identifier=exchange_id,
        status="PENDING_APPROVAL",
        is_paper=True,
        notes=notes,
    )
    db.add(order)
    db.flush()

    db.add(
        AuditLog(
            user_id=user.id,
            action="ORDER_PROPOSED",
            entity_type="Order",
            entity_id=str(order.id),
            details={"symbol": order.symbol, "side": order.side, "inr_equivalent": str(inr_equivalent)},
        )
    )
    db.commit()
    db.refresh(order)
    return {"order": order, "warnings": validation.warnings, "idempotent_replay": False}


def execute_approved_order(db: Session, order_id: int, user_id: int) -> Order:
    """
    Idempotent paper-trading execution.
    Only executes orders in PENDING_APPROVAL or APPROVED state.
    """
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    if order.status == "EXECUTED":
        return order  # Idempotent replay
    if order.status == "REJECTED":
        raise ValueError(f"Order {order_id} was already rejected")

    portfolio = db.query(Portfolio).filter(Portfolio.id == order.portfolio_id).first()
    if portfolio is None or portfolio.user_id != user_id:
        raise PermissionError("Unauthorized portfolio access")

    holding = (
        db.query(Holding)
        .filter(
            Holding.portfolio_id == portfolio.id,
            Holding.symbol == order.symbol,
            Holding.exchange == order.exchange_identifier,
        )
        .first()
    )

    if order.side == "BUY":
        if Decimal(portfolio.virtual_cash_inr) < Decimal(order.inr_equivalent):
            order.status = "FAILED"
            db.commit()
            raise ValueError("Insufficient virtual cash at execution time")

        portfolio.virtual_cash_inr = _q4(
            Decimal(portfolio.virtual_cash_inr) - Decimal(order.inr_equivalent)
        )
        if holding is None:
            holding = Holding(
                portfolio_id=portfolio.id,
                symbol=order.symbol,
                asset_type=order.asset_type,
                exchange=order.exchange_identifier,
                currency=order.original_currency,
                sector="Diversified",
                quantity=Decimal(order.quantity),
                avg_cost_original=Decimal(order.unit_price_original),
                avg_cost_inr=_q4(Decimal(order.inr_equivalent) / Decimal(order.quantity)),
            )
            db.add(holding)
        else:
            old_qty = Decimal(holding.quantity)
            new_qty = old_qty + Decimal(order.quantity)
            total_orig = (old_qty * Decimal(holding.avg_cost_original)) + Decimal(order.original_amount)
            total_inr = (old_qty * Decimal(holding.avg_cost_inr)) + Decimal(order.inr_equivalent)
            holding.quantity = new_qty
            holding.avg_cost_original = (total_orig / new_qty).quantize(Decimal("0.00000001"))
            holding.avg_cost_inr = _q4(total_inr / new_qty)

    elif order.side == "SELL":
        if holding is None or Decimal(holding.quantity) < Decimal(order.quantity):
            order.status = "FAILED"
            db.commit()
            raise ValueError("Insufficient holdings at execution time")

        portfolio.virtual_cash_inr = _q4(
            Decimal(portfolio.virtual_cash_inr) + Decimal(order.inr_equivalent)
        )
        holding.quantity = Decimal(holding.quantity) - Decimal(order.quantity)

    order.status = "EXECUTED"
    order.executed_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            user_id=user_id,
            action="ORDER_EXECUTED",
            entity_type="Order",
            entity_id=str(order.id),
            details={
                "symbol": order.symbol,
                "side": order.side,
                "inr_equivalent": str(order.inr_equivalent),
                "is_paper": True,
            },
        )
    )
    db.commit()
    db.refresh(order)
    return order


def reject_order(db: Session, order_id: int, user_id: int) -> Order:
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise ValueError(f"Order {order_id} not found")
    portfolio = db.query(Portfolio).filter(Portfolio.id == order.portfolio_id).first()
    if portfolio is None or portfolio.user_id != user_id:
        raise PermissionError("Unauthorized portfolio access")
    if order.status == "EXECUTED":
        raise ValueError("Cannot reject an already executed order")

    order.status = "REJECTED"
    db.add(
        AuditLog(
            user_id=user_id,
            action="ORDER_REJECTED",
            entity_type="Order",
            entity_id=str(order.id),
            details={"symbol": order.symbol, "side": order.side},
        )
    )
    db.commit()
    db.refresh(order)
    return order
