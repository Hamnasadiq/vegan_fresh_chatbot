"""
Tests for VeggieBot API
Run with: pytest tests/ -v
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ─── Health ───────────────────────────────────────────────────────────────────

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_root():
    res = client.get("/")
    assert res.status_code == 200
    assert "endpoints" in res.json()


# ─── Chat ─────────────────────────────────────────────────────────────────────

class TestChat:
    @patch("app.api.routes.chat.run_triage", new_callable=AsyncMock)
    def test_chat_success(self, mock_triage):
        mock_triage.return_value = {"reply": "Hello! I'm VeggieBot.", "agent_used": "TriageAgent"}
        res = client.post("/api/chat", json={"session_id": "sess-1", "message": "Hello!"})
        assert res.status_code == 200
        data = res.json()
        assert data["reply"] == "Hello! I'm VeggieBot."
        assert data["fallback_used"] is False

    @patch("app.api.routes.chat.run_triage", new_callable=AsyncMock)
    def test_chat_fallback_on_ai_error(self, mock_triage):
        from agents.exceptions import AgentsException
        mock_triage.side_effect = AgentsException("OpenAI down")
        res = client.post("/api/chat", json={"session_id": "sess-2", "message": "carrot tips"})
        assert res.status_code == 200
        data = res.json()
        assert data["fallback_used"] is True
        assert data["agent_used"] == "FallbackService"

    def test_chat_history(self):
        client.post("/api/chat", json={"session_id": "sess-hist", "message": "hi"})
        res = client.get("/api/chat/sess-hist/history")
        # history returns even if AI not configured in test env
        assert res.status_code == 200

    def test_clear_session(self):
        res = client.delete("/api/chat/sess-hist")
        assert res.status_code == 200
        assert "cleared" in res.json()["detail"]


# ─── Sentiment ────────────────────────────────────────────────────────────────

class TestSentiment:
    @patch("app.api.routes.sentiment.run_sentiment", new_callable=AsyncMock)
    def test_sentiment_success(self, mock_sent):
        from app.models.schemas import SentimentResult, SentimentLabel
        mock_sent.return_value = [
            SentimentResult(review="Great veggies!", label=SentimentLabel.POSITIVE, score=0.95, reason="Praise"),
            SentimentResult(review="Arrived late.", label=SentimentLabel.NEGATIVE, score=0.8, reason="Complaint"),
        ]
        res = client.post("/api/ai/sentiment", json={"reviews": ["Great veggies!", "Arrived late."]})
        assert res.status_code == 200
        data = res.json()
        assert len(data["results"]) == 2
        assert "2 review(s)" in data["summary"]

    @patch("app.api.routes.sentiment.run_sentiment", new_callable=AsyncMock)
    def test_sentiment_fallback(self, mock_sent):
        mock_sent.side_effect = Exception("AI failed")
        res = client.post("/api/ai/sentiment", json={"reviews": ["ok product"]})
        assert res.status_code == 200
        data = res.json()
        assert data["results"][0]["label"] == "neutral"
        assert "fallback mode" in data["summary"]


# ─── Veggie Tips ──────────────────────────────────────────────────────────────

class TestVeggieTips:
    @patch("app.api.routes.veggie.run_veggie_tips", new_callable=AsyncMock)
    def test_tips_success(self, mock_tips):
        mock_tips.return_value = {
            "tips": ["Tip 1", "Tip 2", "Tip 3", "Tip 4"],
            "fun_fact": "Carrots were originally purple!",
        }
        res = client.post("/api/veggie/tips", json={"vegetable": "carrot"})
        assert res.status_code == 200
        data = res.json()
        assert len(data["tips"]) == 4
        assert "fun_fact" in data

    @patch("app.api.routes.veggie.run_veggie_tips", new_callable=AsyncMock)
    def test_tips_fallback(self, mock_tips):
        mock_tips.side_effect = Exception("AI down")
        res = client.post("/api/veggie/tips", json={"vegetable": "zucchini"})
        assert res.status_code == 200
        data = res.json()
        assert len(data["tips"]) == 4  # fallback always returns 4


# ─── Email ────────────────────────────────────────────────────────────────────

class TestEmail:
    PAYLOAD = {
        "recipient_email": "admin@example.com",
        "recipient_name": "Admin",
        "orders": [
            {
                "order_id": "ORD-001",
                "customer_name": "Alice",
                "customer_email": "alice@example.com",
                "items": [{"product": "Carrot", "quantity": 2, "price": 3.99}],
                "total": 7.98,
            }
        ],
    }

    @patch("app.api.routes.email.send_daily_summary", new_callable=AsyncMock)
    def test_email_success(self, mock_email):
        mock_email.return_value = True
        res = client.post("/api/email/summary", json=self.PAYLOAD)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert data["orders_count"] == 1

    @patch("app.api.routes.email.send_daily_summary", new_callable=AsyncMock)
    def test_email_smtp_failure(self, mock_email):
        mock_email.return_value = False
        res = client.post("/api/email/summary", json=self.PAYLOAD)
        assert res.status_code == 502
