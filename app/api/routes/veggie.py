"""
Veggie Tips Router — /api/veggie
"""

import logging
from agents.exceptions import AgentsException

from fastapi import APIRouter
from app.models.schemas import VeggieTipRequest, VeggieTipResponse
from app.services.agents import run_veggie_tips
from app.services.fallback import get_fallback_veggie_tips

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/veggie", tags=["DIY Veggie Tips"])


@router.post("/tips", response_model=VeggieTipResponse)
async def get_veggie_tips(request: VeggieTipRequest):
    """
    Get DIY tips and a fun fact for a specific vegetable.
    Falls back to pre-written tips if AI is unavailable.
    """
    try:
        data = await run_veggie_tips(request.vegetable, request.context or "")
        return VeggieTipResponse(
            vegetable=request.vegetable,
            tips=data.get("tips", []),
            fun_fact=data.get("fun_fact", ""),
        )

    except (AgentsException, Exception) as exc:
        logger.warning(f"[veggie-tips] AI failed for '{request.vegetable}': {exc}")
        fallback = get_fallback_veggie_tips(request.vegetable)
        return VeggieTipResponse(
            vegetable=request.vegetable,
            tips=fallback["tips"],
            fun_fact=fallback["fun_fact"],
        )
