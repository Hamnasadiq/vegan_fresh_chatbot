"""
VeggieBot — FastAPI Application
================================
Features:
  ✅ DIY Veggie Tips          → POST /api/veggie/tips
  ✅ Sentiment Analysis       → POST /api/ai/sentiment
  ✅ Email Summaries          → POST /api/email/summary
  ✅ Chat with Memory         → POST /api/chat
  ✅ AI Fallback              → automatic on all AI routes
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.api.routes import chat, sentiment, email, veggie

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    logger.info(f"🥦 {settings.app_name} starting up (env={settings.app_env})")

    # Set the OpenAI API key for the Agents SDK
    import os
    os.environ["OPENAI_API_KEY"] = settings.openai_api_key

    yield
    logger.info("VeggieBot shutting down.")


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="VeggieBot API",
    description=(
        "AI-powered chatbot for a vegetable delivery service.\n\n"
        "**Features:** DIY veggie tips · Sentiment analysis · Email summaries · Context memory · AI fallback"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Global error handler ─────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again."},
    )


# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(chat.router)
app.include_router(sentiment.router)
app.include_router(email.router)
app.include_router(veggie.router)


# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@app.get("/", tags=["System"])
async def root():
    return {
        "message": f"Welcome to {settings.app_name} 🥦",
        "docs": "/docs",
        "endpoints": {
            "chat": "POST /api/chat",
            "sentiment": "POST /api/ai/sentiment",
            "email_summary": "POST /api/email/summary",
            "veggie_tips": "POST /api/veggie/tips",
        },
    }
