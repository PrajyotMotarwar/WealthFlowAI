from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.engines.guidance.coach import MANDATORY_DISCLAIMER, generate_coaching_response
from app.orchestrator.state import WealthFlowState
from app.orchestrator.supervisor import classify_intent, extract_symbols
from app.orchestrator.tools import compare_stocks, generate_stock_analysis


def router_node(state: WealthFlowState) -> dict[str, Any]:
    intent, symbol = classify_intent(state.get("message", ""))
    updates: dict[str, Any] = {"intent": intent}
    if symbol and not state.get("symbol"):
        updates["symbol"] = symbol
    return updates


def route_by_intent(state: WealthFlowState) -> str:
    intent = state.get("intent", "coaching")
    if intent == "safety_block":
        return "safety_block_node"
    if intent == "trade_proposal":
        return "prepare_trade_proposal"
    if intent == "compare_stocks":
        return "compare_stocks_node"
    if intent == "market_analysis":
        return "market_analysis_node"
    if intent == "portfolio_review":
        return "portfolio_review_node"
    return "coaching_node"


def safety_block_node(state: WealthFlowState) -> dict[str, Any]:
    return {
        "response": (
            "I cannot bypass safety guardrails, guarantee investment returns, or execute real brokerage trades. "
            "WealthFlow AI is an educational research and paper-trading platform.\n\n"
            f"{MANDATORY_DISCLAIMER}"
        )
    }


def market_analysis_node(state: WealthFlowState) -> dict[str, Any]:
    symbol = state.get("symbol") or "RELIANCE.NS"
    try:
        report = generate_stock_analysis(symbol)
        q = report.get("price_overview", {})
        tech = report.get("technical_analysis", {})
        fund = report.get("fundamental_score", {})
        msg = (
            f"### {report['company_overview']['name']} ({report['symbol']})\n"
            f"- **Price**: {q.get('currency', '')} {q.get('price', 'Unavailable')} ({q.get('change_percent', '0')}%)\n"
            f"- **Technical Bias**: {tech.get('technical_bias', 'N/A')} | RSI(14): {tech.get('rsi_14', 'N/A')}\n"
            f"- **Fundamental Score**: {fund.get('fundamental_score', 'N/A')}/100 ({fund.get('rating', 'N/A')})\n"
            f"- **Source**: {', '.join(report.get('sources', ['yfinance']))} (Timestamp: {report['generated_at']})\n\n"
            f"{MANDATORY_DISCLAIMER}"
        )
        return {"response": msg, "execution_result": {"report": report}}
    except Exception as exc:
        return {
            "response": f"Could not retrieve market data for `{symbol}`: {exc}.\n\n{MANDATORY_DISCLAIMER}"
        }


def compare_stocks_node(state: WealthFlowState) -> dict[str, Any]:
    symbols = extract_symbols(state.get("message", ""))
    if len(symbols) < 2:
        symbols = ["TCS.NS", "INFY.NS"]
    comp = compare_stocks(symbols)
    lines = ["### Stock Comparison"]
    for item in comp["items"]:
        q = item.get("quote", {})
        f = item.get("fundamentals", {})
        lines.append(
            f"- **{item['symbol']}**: Price {q.get('currency', '')} {q.get('price', 'N/A')} "
            f"({q.get('change_percent', 'N/A')}%) | P/E: {f.get('pe_ratio', 'N/A')} | Sector: {f.get('sector', 'N/A')}"
        )
    lines.append(f"\n{MANDATORY_DISCLAIMER}")
    return {"response": "\n".join(lines), "execution_result": {"comparison": comp}}


def portfolio_review_node(state: WealthFlowState) -> dict[str, Any]:
    msg = (
        "Portfolio review ready: check your multi-currency INR valuation, sector/currency exposure, "
        "and PyPortfolioOpt (<=35% cap) weights in the Portfolio tab.\n\n"
        f"{MANDATORY_DISCLAIMER}"
    )
    return {"response": msg}


def coaching_node(state: WealthFlowState) -> dict[str, Any]:
    reply = generate_coaching_response(state.get("message", ""))
    return {"response": reply}


def prepare_trade_proposal(state: WealthFlowState) -> dict[str, Any]:
    proposal = state.get("trade_proposal") or {
        "symbol": state.get("symbol") or "AAPL",
        "side": "BUY",
        "quantity": "1",
        "is_paper": True,
        "note": "Paper Trading — Virtual Funds",
    }
    return {"trade_proposal": proposal}


def human_approval_gate(state: WealthFlowState) -> dict[str, Any]:
    """Mandatory Human-in-the-Loop approval gate using LangGraph interrupt()."""
    proposal = state.get("trade_proposal") or {}
    decision = interrupt(
        {
            "type": "TRADE_APPROVAL_REQUIRED",
            "message": "Paper Trading — Virtual Funds: Approve or reject this proposed order.",
            "proposal": proposal,
        }
    )
    return {"approval_decision": decision}


def finalize_trade_node(state: WealthFlowState) -> dict[str, Any]:
    decision = state.get("approval_decision") or {}
    approved = bool(decision.get("approved", False))
    proposal = state.get("trade_proposal") or {}
    if approved:
        return {
            "execution_result": {"status": "APPROVED_FOR_EXECUTION", "proposal": proposal},
            "response": (
                f"Trade proposal for {proposal.get('symbol')} approved. "
                f"Paper order routed to Execution Engine.\n\n{MANDATORY_DISCLAIMER}"
            ),
        }
    return {
        "execution_result": {"status": "REJECTED", "proposal": proposal},
        "response": f"Trade proposal for {proposal.get('symbol')} was rejected by user.\n\n{MANDATORY_DISCLAIMER}",
    }


def build_orchestrator_graph():
    builder = StateGraph(WealthFlowState)
    builder.add_node("router", router_node)
    builder.add_node("safety_block_node", safety_block_node)
    builder.add_node("market_analysis_node", market_analysis_node)
    builder.add_node("compare_stocks_node", compare_stocks_node)
    builder.add_node("portfolio_review_node", portfolio_review_node)
    builder.add_node("coaching_node", coaching_node)
    builder.add_node("prepare_trade_proposal", prepare_trade_proposal)
    builder.add_node("human_approval_gate", human_approval_gate)
    builder.add_node("finalize_trade_node", finalize_trade_node)

    builder.add_edge(START, "router")
    builder.add_conditional_edges(
        "router",
        route_by_intent,
        {
            "safety_block_node": "safety_block_node",
            "prepare_trade_proposal": "prepare_trade_proposal",
            "compare_stocks_node": "compare_stocks_node",
            "market_analysis_node": "market_analysis_node",
            "portfolio_review_node": "portfolio_review_node",
            "coaching_node": "coaching_node",
        },
    )
    builder.add_edge("prepare_trade_proposal", "human_approval_gate")
    builder.add_edge("human_approval_gate", "finalize_trade_node")
    builder.add_edge("finalize_trade_node", END)
    builder.add_edge("safety_block_node", END)
    builder.add_edge("compare_stocks_node", END)
    builder.add_edge("market_analysis_node", END)
    builder.add_edge("portfolio_review_node", END)
    builder.add_edge("coaching_node", END)

    return builder.compile(checkpointer=MemorySaver())


orchestrator_graph = build_orchestrator_graph()


def run_orchestrator_turn(
    thread_id: str,
    message: str,
    user_id: int,
    portfolio_id: int,
    trade_proposal: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config = {"configurable": {"thread_id": thread_id}}
    initial_state: WealthFlowState = {
        "thread_id": thread_id,
        "user_id": user_id,
        "portfolio_id": portfolio_id,
        "message": message,
    }
    if trade_proposal is not None:
        initial_state["trade_proposal"] = trade_proposal

    result = orchestrator_graph.invoke(initial_state, config=config)
    interrupts = result.get("__interrupt__", [])
    if interrupts:
        payload = interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
        return {
            "status": "INTERRUPTED",
            "thread_id": thread_id,
            "interrupt": payload,
            "response": (
                "Trade proposal created and paused for your explicit approval "
                "(Paper Trading — Virtual Funds)."
            ),
        }
    return {
        "status": "COMPLETED",
        "thread_id": thread_id,
        "intent": result.get("intent"),
        "execution_result": result.get("execution_result"),
        "response": result.get("response", ""),
    }


def resume_orchestrator_turn(thread_id: str, approved: bool, reason: str = "") -> dict[str, Any]:
    config = {"configurable": {"thread_id": thread_id}}
    result = orchestrator_graph.invoke(
        Command(resume={"approved": approved, "reason": reason}),
        config=config,
    )
    return {
        "status": "COMPLETED",
        "thread_id": thread_id,
        "execution_result": result.get("execution_result"),
        "response": result.get("response", ""),
    }
