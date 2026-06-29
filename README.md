# 🥦 VeggieBot — AI-Powered Chatbot API

A production-ready FastAPI chatbot for a vegetable delivery service,  
powered by the **OpenAI Agents SDK**.

---

## Features

| Feature | Endpoint | Agent / Service |
|---|---|---|
| 💬 Chat with memory | `POST /api/chat` | `TriageAgent` → specialist agents |
| 🥕 DIY Veggie Tips | `POST /api/veggie/tips` | `VeggieExpert` agent |
| 📊 Sentiment Analysis | `POST /api/ai/sentiment` | `SentimentAnalyst` agent |
| 📧 Email Summary | `POST /api/email/summary` | HTML email via aiosmtplib |
| 🛡️ Fallback Responses | _automatic_ | `FallbackService` (keyword rules) |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI App                             │
│                                                                 │
│   POST /api/chat         POST /api/ai/sentiment                 │
│        │                        │                               │
│        ▼                        ▼                               │
│  ┌─────────────┐       ┌─────────────────┐                      │
│  │TriageAgent  │       │SentimentAnalyst │                      │
│  │  (routes)   │       │    Agent        │                      │
│  └──────┬──────┘       └────────┬────────┘                      │
│         │                       │                               │
│    ┌────┴──────┐          OpenAI API                            │
│    │           │                                                 │
│    ▼           ▼                                                 │
│ VeggieExpert  (direct reply)                                    │
│   Agent                                                         │
│                                                                 │
│   All agents ──► FallbackService (on ANY exception)             │
│                                                                 │
│  ┌──────────────────────────────────────────────┐               │
│  │  MemoryStore (in-memory, TTL-based)          │               │
│  │  session_id → [ ChatMessage, ... ]           │               │
│  └──────────────────────────────────────────────┘               │
│                                                                 │
│   POST /api/email/summary                                       │
│        │                                                        │
│        ▼                                                        │
│   EmailService ──► aiosmtplib ──► SMTP Server                  │
│   (Jinja2 HTML template)                                        │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1. Install dependencies

```bash
cd veggie_chatbot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — add your OPENAI_API_KEY and SMTP credentials
```

### 3. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

Visit **http://localhost:8000/docs** for the interactive API docs.

### 4. Run tests

```bash
pytest tests/ -v
```

---

## API Examples

### Chat (with context memory)

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "user-123", "message": "What can I do with leftover zucchini?"}'
```

### Sentiment Analysis

```bash
curl -X POST http://localhost:8000/api/ai/sentiment \
  -H "Content-Type: application/json" \
  -d '{
    "reviews": [
      "Absolutely love the fresh carrots!",
      "Delivery was 2 hours late and spinach was wilted.",
      "Decent quality, nothing special."
    ]
  }'
```

### Daily Email Summary

```bash
curl -X POST http://localhost:8000/api/email/summary \
  -H "Content-Type: application/json" \
  -d '{
    "recipient_email": "admin@yourstore.com",
    "recipient_name": "Store Manager",
    "orders": [
      {
        "order_id": "ORD-001",
        "customer_name": "Alice",
        "customer_email": "alice@example.com",
        "items": [
          {"product": "Organic Carrots", "quantity": 2, "price": 3.99},
          {"product": "Baby Spinach", "quantity": 1, "price": 5.49}
        ],
        "total": 13.47
      }
    ]
  }'
```

### DIY Veggie Tips

```bash
curl -X POST http://localhost:8000/api/veggie/tips \
  -H "Content-Type: application/json" \
  -d '{"vegetable": "kale", "context": "I have a bunch thats about to go bad"}'
```

---

## Project Structure

```
veggie_chatbot/
├── app/
│   ├── main.py                  # FastAPI app, CORS, routers
│   ├── core/
│   │   └── config.py            # Pydantic settings (from .env)
│   ├── models/
│   │   └── schemas.py           # All request/response models
│   ├── services/
│   │   ├── agents.py            # OpenAI Agents SDK — all agents + runners
│   │   ├── memory.py            # In-memory session store with TTL
│   │   ├── email_service.py     # Async SMTP + Jinja2 HTML email
│   │   └── fallback.py          # Rule-based fallback responses
│   └── api/routes/
│       ├── chat.py              # /api/chat
│       ├── sentiment.py         # /api/ai/sentiment
│       ├── email.py             # /api/email/summary
│       └── veggie.py            # /api/veggie/tips
├── tests/
│   └── test_routes.py           # Pytest tests (all routes + fallbacks)
├── requirements.txt
├── .env.example
└── README.md
```

---

## Production Notes

- **Memory**: Replace `MemoryStore` with Redis (`aioredis`) for multi-worker deployments.
- **CORS**: Tighten `allow_origins` in `main.py` to your frontend domain.
- **Email**: Use SendGrid or AWS SES for better deliverability at scale.
- **Logging**: Integrate with Datadog / CloudWatch for production observability.
- **Auth**: Add API key middleware or OAuth2 before exposing publicly.
