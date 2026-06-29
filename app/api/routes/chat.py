"""
Chat Router — /api/chat
"""

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException
from agents.exceptions import AgentsException

from app.models.schemas import ChatRequest, ChatResponse, ChatMessage
from app.services.memory import memory_store
from app.services.agents import run_triage
from app.services.fallback import get_fallback_chat_reply

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint with:
    - Context memory (per session_id)
    - OpenAI Agents SDK triage agent
    - Automatic fallback on AI failure
    """
    session_id = request.session_id
    user_message = request.message.strip()

    # Retrieve conversation history for this session
    history = memory_store.get_openai_history(session_id)

    fallback_used = False
    agent_used = "TriageAgent"
    reply = ""

    try:
        result = await run_triage(user_message, history)
        reply = result["reply"]
        agent_used = result["agent_used"]

    except AgentsException as exc:
        logger.warning(f"[chat:{session_id}] AgentsException: {exc}")
        reply = get_fallback_chat_reply(user_message)
        agent_used = "FallbackService"
        fallback_used = True

    except Exception as exc:
        logger.error(f"[chat:{session_id}] Unexpected error: {exc}", exc_info=True)
        reply = get_fallback_chat_reply(user_message)
        agent_used = "FallbackService"
        fallback_used = True

    # Persist both turns to memory
    memory_store.add_message(session_id, ChatMessage(role="user", content=user_message))
    memory_store.add_message(session_id, ChatMessage(role="assistant", content=reply))

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        agent_used=agent_used,
        fallback_used=fallback_used,
    )


@router.delete("/{session_id}", summary="Clear session memory")
async def clear_session(session_id: str):
    """Delete all stored messages for a given session."""
    memory_store.clear_session(session_id)
    return {"detail": f"Session '{session_id}' cleared."}


@router.get("/{session_id}/history", summary="Get session history")
async def get_history(session_id: str):
    """Return the full message history for a session."""
    history = memory_store.get_history(session_id)
    return {
        "session_id": session_id,
        "message_count": len(history),
        "messages": [
            {"role": m.role, "content": m.content, "timestamp": m.timestamp}
            for m in history
        ],
    }
