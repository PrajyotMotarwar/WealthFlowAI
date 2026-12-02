from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


def _pct(part: Decimal, total: Decimal) -> Decimal:
    if total <= 0:
        return Decimal("0.00")
    return ((part / total) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_allocation(valuation: dict[str, Any]) -> dict[str, Any]:
    """Compute deterministic exposure by asset type, sector, and currency."""
    total_val = Decimal(str(valuation["total_value_inr"]))
    cash_val = Decimal(str(valuation["virtual_cash_inr"]))

    by_asset: dict[str, Decimal] = defaultdict(Decimal)
    by_sector: dict[str, Decimal] = defaultdict(Decimal)
    by_currency: dict[str, Decimal] = defaultdict(Decimal)

    by_asset["CASH"] = cash_val
    by_sector["Cash & Equivalents"] = cash_val
    by_currency[valuation.get("base_currency", "INR")] = cash_val

    for h in valuation.get("holdings", []):
        mv = Decimal(str(h["market_value_inr"]))
        by_asset[h["asset_type"]] += mv
        by_sector[h.get("sector", "Diversified")] += mv
        by_currency[h["currency"]] += mv

    return {
        "total_value_inr": str(total_val),
        "by_asset_type": [
            {"name": k, "value_inr": str(v), "weight_percent": str(_pct(v, total_val))}
            for k, v in sorted(by_asset.items())
        ],
        "by_sector": [
            {"name": k, "value_inr": str(v), "weight_percent": str(_pct(v, total_val))}
            for k, v in sorted(by_sector.items())
        ],
        "by_currency": [
            {"name": k, "value_inr": str(v), "weight_percent": str(_pct(v, total_val))}
            for k, v in sorted(by_currency.items())
        ],
    }
