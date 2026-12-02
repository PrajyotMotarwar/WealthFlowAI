from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any


def compute_rebalancing_plan(
    valuation: dict[str, Any],
    target_weights: dict[str, Decimal],
    drift_threshold_percent: Decimal = Decimal("3.00"),
) -> dict[str, Any]:
    """
    Compare current portfolio weights against target weights and propose
    rebalancing trades (BUY/SELL proposals only; never auto-executed).
    """
    total_val = Decimal(str(valuation["total_value_inr"]))
    if total_val <= 0:
        return {"total_value_inr": "0.00", "proposals": []}

    current_map: dict[str, Decimal] = {}
    for h in valuation.get("holdings", []):
        current_map[h["symbol"]] = Decimal(str(h["market_value_inr"]))

    all_symbols = sorted(set(current_map.keys()) | set(target_weights.keys()))
    proposals: list[dict[str, Any]] = []

    for sym in all_symbols:
        cur_val = current_map.get(sym, Decimal("0.00"))
        cur_w = ((cur_val / total_val) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tgt_w = (target_weights.get(sym, Decimal("0")) * Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        drift = tgt_w - cur_w
        if abs(drift) >= drift_threshold_percent:
            delta_inr = ((drift / Decimal("100")) * total_val).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            proposals.append(
                {
                    "symbol": sym,
                    "action": "BUY" if delta_inr > 0 else "SELL",
                    "current_weight_percent": str(cur_w),
                    "target_weight_percent": str(tgt_w),
                    "drift_percent": str(drift),
                    "suggested_amount_inr": str(abs(delta_inr)),
                    "requires_approval": True,
                }
            )

    return {
        "total_value_inr": str(total_val),
        "drift_threshold_percent": str(drift_threshold_percent),
        "proposals": proposals,
    }
