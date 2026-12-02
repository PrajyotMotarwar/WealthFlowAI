from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.integrations.market_data import MarketDataService, get_market_data_service
from app.models.entities import Holding, Portfolio


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def valuate_portfolio(
    portfolio: Portfolio,
    market_data: MarketDataService | None = None,
) -> dict[str, Any]:
    """Compute deterministic multi-currency portfolio valuation in INR."""
    mds = market_data or get_market_data_service()
    holdings_val: list[dict[str, Any]] = []
    total_holdings_inr = Decimal("0.00")
    total_cost_inr = Decimal("0.00")

    for h in portfolio.holdings:
        if h.quantity <= 0:
            continue

        unit_price_orig = h.avg_cost_original
        try:
            if h.asset_type == "MUTUAL_FUND":
                mf = mds.get_mf_nav(h.symbol)
                unit_price_orig = Decimal(str(mf["nav"]))
            else:
                q = mds.get_quote(h.symbol)
                unit_price_orig = Decimal(str(q["price"]))
        except Exception:
            pass

        try:
            fx_rate = mds.get_fx_rate(h.currency, "INR")
        except Exception:
            fx_rate = Decimal("1.0")

        market_value_orig = h.quantity * unit_price_orig
        market_value_inr = _q2(market_value_orig * fx_rate)
        cost_basis_inr = _q2(h.quantity * h.avg_cost_inr)
        pnl_inr = _q2(market_value_inr - cost_basis_inr)
        pnl_pct = (
            _q2((pnl_inr / cost_basis_inr) * Decimal("100"))
            if cost_basis_inr > 0
            else Decimal("0.00")
        )

        total_holdings_inr += market_value_inr
        total_cost_inr += cost_basis_inr

        holdings_val.append(
            {
                "symbol": h.symbol,
                "asset_type": h.asset_type,
                "exchange": h.exchange,
                "currency": h.currency,
                "sector": h.sector,
                "quantity": str(h.quantity),
                "current_price_original": str(unit_price_orig),
                "fx_rate_to_inr": str(fx_rate),
                "market_value_inr": str(market_value_inr),
                "cost_basis_inr": str(cost_basis_inr),
                "unrealized_pnl_inr": str(pnl_inr),
                "unrealized_pnl_percent": str(pnl_pct),
            }
        )

    cash_inr = _q2(Decimal(portfolio.virtual_cash_inr))
    total_value_inr = _q2(total_holdings_inr + cash_inr)
    total_pnl_inr = _q2(total_holdings_inr - total_cost_inr)

    return {
        "portfolio_id": portfolio.id,
        "portfolio_name": portfolio.name,
        "base_currency": portfolio.base_currency,
        "is_paper": True,
        "virtual_cash_inr": str(cash_inr),
        "holdings_value_inr": str(_q2(total_holdings_inr)),
        "total_value_inr": str(total_value_inr),
        "total_cost_inr": str(_q2(total_cost_inr)),
        "total_unrealized_pnl_inr": str(total_pnl_inr),
        "holdings": holdings_val,
    }
