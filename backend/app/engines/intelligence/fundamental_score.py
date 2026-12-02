from __future__ import annotations

from decimal import Decimal
from typing import Any


def score_fundamentals(data: dict[str, Any]) -> dict[str, Any]:
    """Deterministic fundamental quality score (0-100) from financial statement ratios."""
    score = 50
    reasons: list[str] = []

    pe = data.get("pe_ratio")
    if pe is not None:
        if 0 < pe <= 20:
            score += 12
            reasons.append(f"Attractive P/E ({pe:.2f})")
        elif pe > 45:
            score -= 10
            reasons.append(f"Elevated P/E ({pe:.2f})")

    roe = data.get("roe")
    if roe is not None:
        if roe >= 0.15:
            score += 15
            reasons.append(f"Strong ROE ({roe * 100:.1f}%)")
        elif roe < 0.05:
            score -= 10
            reasons.append(f"Weak ROE ({roe * 100:.1f}%)")

    margin = data.get("profit_margin")
    if margin is not None:
        if margin >= 0.12:
            score += 10
            reasons.append(f"Healthy profit margin ({margin * 100:.1f}%)")
        elif margin < 0:
            score -= 15
            reasons.append("Negative profit margin")

    rev_growth = data.get("revenue_growth")
    if rev_growth is not None:
        if rev_growth >= 0.10:
            score += 10
            reasons.append(f"Solid revenue growth ({rev_growth * 100:.1f}%)")
        elif rev_growth < 0:
            score -= 8
            reasons.append("Contracting revenue")

    dte = data.get("debt_to_equity")
    if dte is not None and dte > 150:
        score -= 10
        reasons.append(f"High Debt-to-Equity ({dte:.1f})")

    bounded = max(0, min(100, score))
    rating = "STRONG" if bounded >= 70 else ("MODERATE" if bounded >= 45 else "WEAK")
    return {
        "symbol": data.get("symbol"),
        "fundamental_score": bounded,
        "rating": rating,
        "sector": data.get("sector", "Diversified"),
        "reasons": reasons,
        "score_decimal": str(Decimal(bounded)),
    }
