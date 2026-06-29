"""
AI Agents Service (OpenAI Agents SDK)
--------------------------------------
Defines all agents:
  1. VeggieAgent    – DIY vegetable tips
  2. SentimentAgent – review sentiment analysis
  3. TriageAgent    – routes user messages to the right specialist
"""

import json
import logging
from typing import List

from agents import Agent, Runner, function_tool, ModelSettings
from agents.exceptions import AgentsException

from app.core.config import get_settings
from app.models.schemas import SentimentResult, SentimentLabel

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Tool definitions ─────────────────────────────────────────────────────────

@function_tool
def get_veggie_tips(vegetable: str, context: str = "") -> str:
    """
    Return DIY tips and a fun fact for a given vegetable.
    Called by the VeggieAgent. The AI fills in actual knowledge.
    """
    # This is a passthrough tool — the agent itself generates the content.
    # In production you could call a recipe API or database here.
    return json.dumps({
        "vegetable": vegetable,
        "context": context,
        "instruction": (
            "Generate 4 practical DIY tips for using this vegetable at home "
            "and one surprising fun fact. Format as JSON with keys 'tips' (list) and 'fun_fact' (str)."
        )
    })


@function_tool
def analyze_sentiment(reviews: list) -> str:
    """
    Analyze a list of review strings and return structured sentiment data.
    Each item should have: review, label (positive/negative/neutral), score (0-1), reason.
    """
    return json.dumps({
        "reviews": reviews,
        "instruction": (
            "For each review return: label (positive/negative/neutral), "
            "confidence score 0.0-1.0, and a one-sentence reason. "
            "Respond only with a valid JSON array."
        )
    })


# ─── Agent definitions ────────────────────────────────────────────────────────

MODEL = settings.openai_model

veggie_agent = Agent(
    name="VeggieExpert",
    model=MODEL,
    instructions="""
You are VeggieBot's DIY Vegetable Expert. Your job is to give friendly, practical,
home-cook-level tips on how to use vegetables. Tips should cover:
- Storage hacks
- Easy cooking methods
- Flavour pairings
- Waste-reduction ideas

Always include one surprising fun fact. Keep the tone warm, encouraging, and concise.
Respond in JSON with keys: "tips" (list of 4 strings) and "fun_fact" (string).
""",
    tools=[get_veggie_tips],
    model_settings=ModelSettings(temperature=0.7),
)

sentiment_agent = Agent(
    name="SentimentAnalyst",
    model=MODEL,
    instructions="""
You are a sentiment analysis specialist for a vegetable delivery service.
When given customer reviews, classify each one as positive, negative, or neutral.
Provide a confidence score (0.0 to 1.0) and a brief one-sentence reason.

Respond ONLY with a valid JSON array. Each element must have:
  - "review": the original text
  - "label": "positive" | "negative" | "neutral"
  - "score": float between 0 and 1
  - "reason": one concise sentence explaining the label

Do not include markdown, code fences, or any text outside the JSON array.
""",
    tools=[analyze_sentiment],
    model_settings=ModelSettings(temperature=0.2),
)

triage_agent = Agent(
    name="TriageAgent",
    model=MODEL,
    instructions="""
You are the friendly front-desk assistant for VeggieBot, a vegetable delivery service chatbot.
Your job is to help customers with:
  1. DIY veggie tips & cooking ideas
  2. Questions about their orders
  3. General chitchat about vegetables and healthy eating

Be warm, concise, and helpful. If someone asks about a specific vegetable,
give them 2–3 quick tips directly without using any tool calls.
If the question is complex or needs expertise, hand off to the appropriate specialist agent.

Always maintain conversation context across multiple turns.
""",
    model_settings=ModelSettings(temperature=0.6),
    handoffs=[veggie_agent, sentiment_agent],
)


# ─── Runner helpers ───────────────────────────────────────────────────────────

async def run_triage(message: str, history: List[dict]) -> dict:
    """Run the triage agent with full conversation history."""
    messages = history + [{"role": "user", "content": message}]
    result = await Runner.run(triage_agent, messages)
    return {
        "reply": result.final_output,
        "agent_used": result.last_agent.name if result.last_agent else "TriageAgent",
    }


async def run_sentiment(reviews: List[str]) -> List[SentimentResult]:
    """Run sentiment analysis on a list of reviews."""
    prompt = f"Analyze the sentiment of these reviews:\n{json.dumps(reviews)}"
    result = await Runner.run(sentiment_agent, prompt)

    raw = result.final_output.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    parsed = json.loads(raw)
    return [
        SentimentResult(
            review=item["review"],
            label=SentimentLabel(item["label"]),
            score=float(item["score"]),
            reason=item["reason"],
        )
        for item in parsed
    ]


async def run_veggie_tips(vegetable: str, context: str = "") -> dict:
    """Run the veggie expert agent for a specific vegetable."""
    prompt = f"Give me DIY tips for: {vegetable}. Context: {context}" if context else \
             f"Give me DIY tips for: {vegetable}"
    result = await Runner.run(veggie_agent, prompt)

    raw = result.final_output.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)
