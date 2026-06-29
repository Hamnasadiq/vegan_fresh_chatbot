"""
Sentiment Router — /api/ai/sentiment
"""

import logging
from agents.exceptions import AgentsException

from fastapi import APIRouter
from app.models.schemas import SentimentRequest, SentimentResponse, SentimentResult, SentimentLabel
from app.services.agents import run_sentiment
from app.services.fallback import get_fallback_sentiment

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/ai", tags=["AI — Sentiment"])


@router.post("/sentiment", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """
    Analyze sentiment for a list of customer reviews.
    Returns label (positive/negative/neutral), confidence score, and reason per review.
    Falls back to neutral classification if the AI is unavailable.
    """
    fallback_used = False
    results = []

    try:
        results = await run_sentiment(request.reviews)

    except (AgentsException, Exception) as exc:
        logger.warning(f"[sentiment] AI failed, using fallback: {exc}")
        fallback_used = True
        results = [
            SentimentResult(
                review=rev,
                label=SentimentLabel.NEUTRAL,
                score=0.5,
                reason="Sentiment analysis temporarily unavailable.",
            )
            for rev in request.reviews
        ]

    # Build summary
    counts = {"positive": 0, "negative": 0, "neutral": 0}
    for r in results:
        counts[r.label.value] += 1

    total = len(results)
    summary = (
        f"Analyzed {total} review(s): "
        f"{counts['positive']} positive, "
        f"{counts['negative']} negative, "
        f"{counts['neutral']} neutral."
    )
    if fallback_used:
        summary += " (⚠️ AI unavailable — fallback mode active)"

    return SentimentResponse(results=results, summary=summary)
