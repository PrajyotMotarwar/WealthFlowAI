from __future__ import annotations

from typing import Any, Optional, TypedDict


class WealthFlowState(TypedDict, total=False):
    user_id: int
    portfolio_id: int
    thread_id: str
    message: str
    intent: str  # "market_analysis" | "portfolio_review" | "trade_proposal" | "coaching"
    symbol: Optional[str]
    trade_proposal: Optional[dict[str, Any]]
    validation_result: Optional[dict[str, Any]]
    approval_decision: Optional[dict[str, Any]]
    execution_result: Optional[dict[str, Any]]
    response: str
