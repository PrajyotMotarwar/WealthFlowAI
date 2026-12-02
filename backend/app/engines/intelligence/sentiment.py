from __future__ import annotations

import logging
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.orchestrator.llm import get_llm

logger = logging.getLogger(__name__)


class SentimentResult(BaseModel):
    sentiment: Literal["POSITIVE", "NEUTRAL", "NEGATIVE"]
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    key_drivers: list[str]


def analyze_news_sentiment(symbol: str, articles: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze news sentiment using structured LLM output, with safe offline fallback."""
    if not articles:
        return {
            "symbol": symbol,
            "sentiment": "NEUTRAL",
            "confidence": 0.5,
            "summary": f"No recent news articles found for {symbol}.",
            "key_drivers": [],
        }

    headlines = "\n".join(f"- {a.get('title', '')}" for a in articles[:8] if a.get("title"))
    prompt = (
        f"Analyze the market sentiment for ticker {symbol} based strictly on these headlines:\n"
        f"{headlines}\n"
        "Return sentiment (POSITIVE, NEUTRAL, or NEGATIVE), confidence (0-1), a concise 2-sentence summary, and up to 3 key drivers."
    )

    try:
        llm = get_llm(temperature=0.1).with_structured_output(SentimentResult)
        res: SentimentResult = llm.invoke(prompt)
        return {"symbol": symbol, **res.model_dump()}
    except Exception as exc:
        logger.warning("LLM sentiment failed (%s); using deterministic keyword fallback", exc)
        text = headlines.lower()
        pos_words = sum(text.count(w) for w in ("beat", "surge", "growth", "profit", "upgrade", "rally"))
        neg_words = sum(text.count(w) for w in ("miss", "drop", "loss", "downgrade", "lawsuit", "fall"))
        if pos_words > neg_words:
            sentiment = "POSITIVE"
        elif neg_words > pos_words:
            sentiment = "NEGATIVE"
        else:
            sentiment = "NEUTRAL"
        return {
            "symbol": symbol,
            "sentiment": sentiment,
            "confidence": 0.6,
            "summary": f"Keyword-based sentiment for {symbol} across {len(articles)} recent articles.",
            "key_drivers": [a.get("title", "")[:100] for a in articles[:3]],
        }
