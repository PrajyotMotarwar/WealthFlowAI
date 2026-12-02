from __future__ import annotations

from typing import Any

RISK_QUIZ_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "horizon",
        "question": "What is your primary investment time horizon?",
        "options": [
            {"label": "Less than 2 years", "score": 5},
            {"label": "2 to 5 years", "score": 12},
            {"label": "5 to 10 years", "score": 20},
            {"label": "More than 10 years", "score": 25},
        ],
    },
    {
        "id": "drawdown",
        "question": "If your portfolio drops 20% in a market downturn, what would you do?",
        "options": [
            {"label": "Sell everything to prevent further loss", "score": 5},
            {"label": "Sell some risky assets", "score": 10},
            {"label": "Hold steady and wait for recovery", "score": 18},
            {"label": "Invest more at lower prices", "score": 25},
        ],
    },
    {
        "id": "income_stability",
        "question": "How stable is your current income and emergency fund?",
        "options": [
            {"label": "Unstable, less than 3 months emergency fund", "score": 5},
            {"label": "Moderate, 3-6 months emergency fund", "score": 15},
            {"label": "Very stable, 6+ months emergency fund", "score": 25},
        ],
    },
    {
        "id": "objective",
        "question": "Which best describes your primary goal?",
        "options": [
            {"label": "Capital preservation", "score": 5},
            {"label": "Balanced growth and income", "score": 15},
            {"label": "Maximum long-term wealth creation", "score": 25},
        ],
    },
]


def evaluate_risk_quiz(answers: dict[str, int]) -> dict[str, Any]:
    """Deterministically score quiz answers into conservative / moderate / aggressive."""
    total_score = sum(max(0, min(25, int(v))) for v in answers.values())
    bounded_score = max(0, min(100, total_score))

    if bounded_score < 40:
        profile = "conservative"
        equity_range = "20% - 40%"
    elif bounded_score < 70:
        profile = "moderate"
        equity_range = "50% - 70%"
    else:
        profile = "aggressive"
        equity_range = "75% - 90%"

    return {
        "risk_score": bounded_score,
        "risk_profile": profile,
        "suggested_equity_allocation": equity_range,
    }
