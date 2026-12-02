from __future__ import annotations

import logging
from typing import Any

from app.orchestrator.llm import get_llm

logger = logging.getLogger(__name__)

MANDATORY_DISCLAIMER = "This is educational information, not investment advice."


def _ensure_disclaimer(text: str) -> str:
    cleaned = text.strip()
    if not cleaned.endswith(MANDATORY_DISCLAIMER):
        cleaned = f"{cleaned}\n\n{MANDATORY_DISCLAIMER}"
    return cleaned


def generate_coaching_response(
    user_message: str,
    context: dict[str, Any] | None = None,
) -> str:
    """
    Generate an educational financial coaching response using the configured LLM
    (Gemini or local Ollama). Never invents financial numbers; always appends the
    mandatory educational disclaimer.
    """
    ctx_summary = ""
    if context:
        ctx_summary = (
            f"User Risk Profile: {context.get('risk_profile', 'moderate')}\n"
            f"Paper Portfolio Total (INR): {context.get('total_value_inr', 'N/A')}\n"
            f"Virtual Cash (INR): {context.get('virtual_cash_inr', 'N/A')}\n"
        )

    system_prompt = (
        "You are WealthFlow AI, a calm, objective financial educator. "
        "Explain concepts clearly, reference only numbers explicitly provided in the context, "
        "never fabricate returns or prices, and remind users that all trading here is paper trading with virtual funds."
    )
    full_prompt = f"{system_prompt}\n\n{ctx_summary}\nUser Question: {user_message}"

    try:
        llm = get_llm(temperature=0.3)
        resp = llm.invoke(full_prompt)
        content = getattr(resp, "content", str(resp))
        return _ensure_disclaimer(str(content))
    except Exception as exc:
        logger.warning("LLM coach unavailable (%s); returning deterministic educational guidance", exc)
        fallback = (
            "Here is an educational overview based on your query:\n"
            "- Diversification across asset classes (domestic equities, international equities, and mutual funds) "
            "helps manage single-market concentration risk.\n"
            "- Systematic Investment Plans (SIPs) automate rupee-cost averaging over market cycles.\n"
            "- All orders in WealthFlow AI execute in a Paper Trading sandbox with virtual funds."
        )
        if context and context.get("total_value_inr"):
            fallback += f"\n- Your current paper portfolio value is ₹{context['total_value_inr']}."
        return _ensure_disclaimer(fallback)
