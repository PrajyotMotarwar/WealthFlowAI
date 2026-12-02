from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


MAX_POSITION_WEIGHT_PERCENT = Decimal("35.00")


@dataclass
class TradeValidationResult:
    is_valid: bool
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def validate_trade_proposal(
    side: str,
    symbol: str,
    quantity: Decimal,
    inr_equivalent: Decimal,
    virtual_cash_inr: Decimal,
    total_portfolio_value_inr: Decimal,
    existing_symbol_value_inr: Decimal = Decimal("0"),
    existing_quantity: Decimal = Decimal("0"),
    risk_profile: str = "moderate",
) -> TradeValidationResult:
    """
    Deterministic pre-trade risk validator for paper-trading proposals.
    Checks cash sufficiency, short-selling prevention, and 35% concentration limit.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if quantity <= 0:
        errors.append("Order quantity must be greater than zero.")
    if inr_equivalent <= 0:
        errors.append("Order INR equivalent must be greater than zero.")

    side_u = side.upper()
    if side_u == "BUY":
        if inr_equivalent > virtual_cash_inr:
            errors.append(
                f"Insufficient virtual cash: required ₹{inr_equivalent}, available ₹{virtual_cash_inr}."
            )
        if total_portfolio_value_inr > 0:
            projected_val = existing_symbol_value_inr + inr_equivalent
            projected_weight = (projected_val / total_portfolio_value_inr) * Decimal("100")
            if projected_weight > MAX_POSITION_WEIGHT_PERCENT:
                warnings.append(
                    f"Concentration alert: {symbol} would become {projected_weight:.2f}% of portfolio "
                    f"(above {MAX_POSITION_WEIGHT_PERCENT}% guideline)."
                )
        if risk_profile == "conservative" and total_portfolio_value_inr > 0:
            if (inr_equivalent / total_portfolio_value_inr) > Decimal("0.20"):
                warnings.append(
                    "Single trade exceeds 20% of portfolio for a conservative risk profile."
                )
    elif side_u == "SELL":
        if quantity > existing_quantity:
            errors.append(
                f"Insufficient holdings for {symbol}: trying to sell {quantity}, hold {existing_quantity}."
            )
    else:
        errors.append(f"Unsupported order side: {side}")

    return TradeValidationResult(is_valid=len(errors) == 0, warnings=warnings, errors=errors)
