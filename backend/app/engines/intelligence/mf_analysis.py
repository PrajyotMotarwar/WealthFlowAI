from __future__ import annotations

from decimal import Decimal
from typing import Any

import numpy as np


def analyze_mutual_fund(mf_data: dict[str, Any]) -> dict[str, Any]:
    """Deterministic Indian Mutual Fund return & annualized volatility analysis from NAV history."""
    history = mf_data.get("history", [])
    if len(history) < 2:
        return {
            "scheme_code": mf_data.get("scheme_code"),
            "scheme_name": mf_data.get("scheme_name"),
            "latest_nav": mf_data.get("nav"),
            "return_1y_percent": "0.00",
            "annualized_volatility_percent": "0.00",
        }

    # mfapi.in returns newest first
    navs = np.array([float(item["nav"]) for item in reversed(history) if float(item["nav"]) > 0])
    latest_nav = Decimal(str(round(float(navs[-1]), 4)))
    idx_1y = max(0, len(navs) - 252)
    ret_1y = ((navs[-1] / navs[idx_1y]) - 1.0) * 100.0 if navs[idx_1y] > 0 else 0.0

    daily_returns = np.diff(navs) / navs[:-1]
    ann_vol = float(np.std(daily_returns) * np.sqrt(252) * 100.0) if len(daily_returns) > 1 else 0.0

    return {
        "scheme_code": mf_data.get("scheme_code"),
        "scheme_name": mf_data.get("scheme_name"),
        "fund_house": mf_data.get("fund_house"),
        "latest_nav": str(latest_nav),
        "return_1y_percent": str(Decimal(str(round(ret_1y, 2)))),
        "annualized_volatility_percent": str(Decimal(str(round(ann_vol, 2)))),
    }
