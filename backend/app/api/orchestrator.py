from __future__ import annotations

from typing import Any, Optional
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_current_user, get_user_portfolio
from app.engines.guidance.coach import generate_coaching_response
from app.engines.strategy.valuation import valuate_portfolio
from app.models.entities import Portfolio, User
from app.orchestrator.workflows import resume_orchestrator_turn, run_orchestrator_turn

router = APIRouter(prefix="/api/orchestrator", tags=["orchestrator"])


class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None
    trade_proposal: Optional[dict[str, Any]] = None


class ResumeRequest(BaseModel):
    thread_id: str
    approved: bool
    reason: str = ""


@router.post("/chat")
def chat_with_orchestrator(
    req: ChatRequest,
    user: User = Depends(get_current_user),
    portfolio: Portfolio = Depends(get_user_portfolio),
):
    thread_id = req.thread_id or f"user-{user.id}-{uuid.uuid4().hex[:8]}"
    res = run_orchestrator_turn(
        thread_id=thread_id,
        message=req.message,
        user_id=user.id,
        portfolio_id=portfolio.id,
        trade_proposal=req.trade_proposal,
    )
    if res.get("intent") == "coaching" and res.get("status") == "COMPLETED":
        val = valuate_portfolio(portfolio)
        res["response"] = generate_coaching_response(
            req.message,
            context={
                "risk_profile": user.risk_profile,
                "total_value_inr": val["total_value_inr"],
                "virtual_cash_inr": val["virtual_cash_inr"],
            },
        )
    return res


@router.post("/resume")
def resume_orchestrator(
    req: ResumeRequest,
    user: User = Depends(get_current_user),
):
    return resume_orchestrator_turn(
        thread_id=req.thread_id,
        approved=req.approved,
        reason=req.reason,
    )
