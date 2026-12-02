from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.engines.execution.mf_orders import propose_mf_order_by_inr
from app.engines.execution.paper_broker import execute_approved_order, propose_paper_order
from app.engines.intelligence.monitor import detect_market_drop
from app.engines.strategy.allocation import compute_allocation
from app.engines.strategy.valuation import valuate_portfolio
from app.integrations.market_data import MarketDataService, get_market_data_service
from app.models.entities import Notification, Portfolio, SIPPlan, User

logger = logging.getLogger(__name__)


def _advance_date(current: date, frequency: str) -> date:
    if frequency == "DAILY":
        return current + timedelta(days=1)
    if frequency == "WEEKLY":
        return current + timedelta(days=7)
    # MONTHLY (~30 days preserving day_of_month safely)
    month = current.month + 1
    year = current.year
    if month > 12:
        month = 1
        year += 1
    day = min(current.day, 28)
    return date(year, month, day)


def run_due_sip_swp_plans(
    db: Session,
    today: date | None = None,
    market_data: MarketDataService | None = None,
) -> int:
    """Execute pre-authorized active SIP/SWP plans whose next_run_date <= today."""
    run_date = today or date.today()
    mds = market_data or get_market_data_service()
    due_plans = (
        db.query(SIPPlan)
        .filter(SIPPlan.is_active.is_(True), SIPPlan.next_run_date <= run_date)
        .all()
    )
    executed_count = 0

    for plan in due_plans:
        portfolio = db.query(Portfolio).filter(Portfolio.id == plan.portfolio_id).first()
        if portfolio is None:
            continue
        user = db.query(User).filter(User.id == portfolio.user_id).first()
        if user is None:
            continue

        side = "BUY" if plan.plan_type == "SIP" else "SELL"
        idem_key = f"sip-{plan.id}-{run_date.isoformat()}"
        try:
            if plan.asset_type == "MUTUAL_FUND":
                res = propose_mf_order_by_inr(
                    db=db,
                    user=user,
                    portfolio=portfolio,
                    scheme_code=plan.scheme_code or plan.symbol,
                    side=side,
                    amount_inr=Decimal(plan.amount_inr),
                    idempotency_key=idem_key,
                    market_data=mds,
                )
            else:
                quote = mds.get_quote(plan.symbol)
                price = Decimal(str(quote["price"]))
                fx = mds.get_fx_rate(quote.get("currency", "INR"), "INR")
                qty = (Decimal(plan.amount_inr) / (price * fx)).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                )
                res = propose_paper_order(
                    db=db,
                    user=user,
                    portfolio=portfolio,
                    symbol=plan.symbol,
                    side=side,
                    quantity=qty,
                    asset_type=plan.asset_type,
                    idempotency_key=idem_key,
                    notes=f"Scheduled {plan.plan_type} installment",
                    market_data=mds,
                )

            execute_approved_order(db=db, order_id=res["order"].id, user_id=user.id)
            plan.total_installments_executed += 1
            if (
                plan.frequency == "MONTHLY"
                and plan.total_installments_executed % 12 == 0
                and plan.step_up_percent > 0
            ):
                plan.amount_inr = (
                    Decimal(plan.amount_inr) * (Decimal("1") + Decimal(plan.step_up_percent) / Decimal("100"))
                ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            plan.next_run_date = _advance_date(plan.next_run_date, plan.frequency)
            db.commit()
            executed_count += 1
        except Exception as exc:
            logger.warning("Scheduled %s plan %s failed: %s", plan.plan_type, plan.id, exc)
            db.rollback()

    return executed_count


def run_market_monitor_job(
    db: Session,
    market_data: MarketDataService | None = None,
) -> int:
    """
    Proactive pipeline:
    Market Drop (>2%) -> Strategy Review -> Guidance Advisory -> Dashboard Notification.
    """
    mds = market_data or get_market_data_service()
    portfolios = db.query(Portfolio).all()
    alerts_created = 0

    for portfolio in portfolios:
        dropped_symbols: list[str] = []
        for h in portfolio.holdings:
            if h.asset_type == "MUTUAL_FUND" or h.quantity <= 0:
                continue
            try:
                q = mds.get_quote(h.symbol)
                if detect_market_drop(q):
                    dropped_symbols.append(f"{h.symbol} ({q['change_percent']}%)")
            except Exception:
                continue

        if dropped_symbols:
            valuation = valuate_portfolio(portfolio, market_data=mds)
            allocation = compute_allocation(valuation)
            msg = (
                f"Market drop detected in {', '.join(dropped_symbols)}. "
                f"Current paper portfolio total: ₹{valuation['total_value_inr']}. "
                "Review your sector/currency exposure in the Portfolio tab before making any changes. "
                "This is educational information, not investment advice."
            )
            db.add(
                Notification(
                    user_id=portfolio.user_id,
                    title="Market Drop & Strategy Review Advisory",
                    message=msg,
                    severity="WARNING",
                    category="MARKET_DROP",
                    metadata_json={
                        "dropped_symbols": dropped_symbols,
                        "allocation": allocation["by_asset_type"],
                    },
                )
            )
            alerts_created += 1

    if alerts_created:
        db.commit()
    return alerts_created
