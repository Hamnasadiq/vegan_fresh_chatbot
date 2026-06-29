"""
Fallback Service
----------------
Provides rule-based responses when the OpenAI Agents SDK is unavailable
(network errors, rate limits, API outages, etc.).

Strategy:
  1. Keyword matching → canned helpful replies
  2. Generic friendly fallback message
  3. Logs the failure for monitoring
"""

import logging
import random

logger = logging.getLogger(__name__)

# Keyword → fallback responses
FALLBACK_RULES = {
    ("tomato", "tomatoes"): [
        "🍅 Tomatoes love sunlight! Store ripe ones at room temperature, never in the fridge.",
        "Quick tip: Blanch tomatoes for 30 seconds to peel them effortlessly.",
    ],
    ("carrot", "carrots"): [
        "🥕 Store carrots without their tops in the fridge — they last up to 4 weeks!",
        "Roast carrots with a drizzle of honey and cumin for a quick side dish.",
    ],
    ("spinach", "kale", "greens"): [
        "🥬 Wash greens only when you're ready to use them — moisture speeds up spoilage.",
        "Wilt spinach in just 1–2 minutes with olive oil and garlic for a simple side.",
    ],
    ("pepper", "peppers", "capsicum"): [
        "🫑 Peppers stay fresh for 1–2 weeks in the fridge. Freeze sliced peppers for longer storage.",
        "Try stuffing peppers with rice, beans, and cheese for an easy weeknight meal.",
    ],
    ("zucchini", "courgette"): [
        "🥒 Spiralize zucchini into 'zoodles' as a low-carb pasta alternative.",
        "Slice thin and grill with olive oil and salt — simple and delicious!",
    ],
    ("onion", "onions"): [
        "🧅 Store onions in a cool, dark, dry place — not in the fridge with other produce.",
        "Caramelized onions take about 40 minutes on low heat but are absolutely worth it!",
    ],
    ("potato", "potatoes"): [
        "🥔 Keep potatoes in a paper bag in a cool dark spot to prevent sprouting.",
        "Leftover mashed potatoes? Form into patties and pan-fry for crispy potato cakes!",
    ],
    ("order", "delivery", "track", "status"): [
        "I'm temporarily unable to check your order status. Please visit our website or call support.",
        "Our order tracking is momentarily unavailable. We apologize for the inconvenience!",
    ],
}

GENERIC_FALLBACKS = [
    "I'm having a little trouble thinking right now 🌿 — please try again in a moment!",
    "Our AI chef is taking a quick break. Give me a moment and try again!",
    "Something went a bit sideways on my end. Could you repeat that in a few seconds?",
    "I'm temporarily offline but will be back shortly. In the meantime, check our veggie guides on the website!",
]

SENTIMENT_FALLBACK = {
    "label": "neutral",
    "score": 0.5,
    "reason": "Sentiment analysis is temporarily unavailable.",
}


def get_fallback_chat_reply(message: str) -> str:
    """Return a keyword-matched or generic fallback chat reply."""
    lower = message.lower()
    for keywords, replies in FALLBACK_RULES.items():
        if any(kw in lower for kw in keywords):
            return random.choice(replies)
    return random.choice(GENERIC_FALLBACKS)


def get_fallback_sentiment(review: str) -> dict:
    """Return a neutral fallback sentiment result."""
    return {
        "review": review,
        **SENTIMENT_FALLBACK,
    }


def get_fallback_veggie_tips(vegetable: str) -> dict:
    """Return generic fallback tips for any vegetable."""
    return {
        "tips": [
            f"Store {vegetable} in a cool, dry place or the vegetable crisper.",
            f"Wash {vegetable} just before use to maintain freshness.",
            f"Most of {vegetable}'s nutrients are near the skin — peel minimally.",
            f"Try roasting {vegetable} at 200°C with olive oil, salt, and pepper.",
        ],
        "fun_fact": f"{vegetable.capitalize()} is packed with vitamins and minerals essential for a healthy diet!",
    }
