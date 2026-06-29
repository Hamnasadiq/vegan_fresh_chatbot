from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime


# ─── Chat ────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Unique session ID for context memory")
    message: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    agent_used: str  # which agent/tool handled it
    fallback_used: bool = False


# ─── Sentiment ───────────────────────────────────────────────────────────────

class SentimentLabel(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class SentimentRequest(BaseModel):
    reviews: List[str] = Field(..., min_length=1, description="List of review texts")


class SentimentResult(BaseModel):
    review: str
    label: SentimentLabel
    score: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    reason: str


class SentimentResponse(BaseModel):
    results: List[SentimentResult]
    summary: str


# ─── Email ───────────────────────────────────────────────────────────────────

class OrderItem(BaseModel):
    product: str
    quantity: int
    price: float


class Order(BaseModel):
    order_id: str
    customer_name: str
    customer_email: EmailStr
    items: List[OrderItem]
    total: float
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EmailSummaryRequest(BaseModel):
    recipient_email: EmailStr
    recipient_name: str = "Admin"
    orders: List[Order]
    date: Optional[str] = None  # defaults to today


class EmailSummaryResponse(BaseModel):
    success: bool
    message: str
    orders_count: int
    total_revenue: float


# ─── DIY Veggie Tips ─────────────────────────────────────────────────────────

class VeggieTipRequest(BaseModel):
    vegetable: str = Field(..., description="Name of the vegetable")
    context: Optional[str] = None  # e.g. "I have leftover zucchini"


class VeggieTipResponse(BaseModel):
    vegetable: str
    tips: List[str]
    fun_fact: str
