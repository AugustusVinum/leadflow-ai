"""
Lead scoring service.

Uses rule-based local logic by default.
Set USE_REAL_AI=true in .env to enable OpenAI scoring.
"""
import asyncio
import json
import logging
import os
import random
import re

from backend.config import USE_REAL_AI
from backend.models.lead import Lead, ScoreResult

logger = logging.getLogger(__name__)

# ── Role & Industry scoring weights ────────────────────────────────────────

_ROLE_SCORES: dict[str, int] = {
    # C-suite
    "ceo": 30, "cto": 30, "cfo": 28, "coo": 28, "cmo": 27,
    "chief": 28, "founder": 26, "co-founder": 26,
    # VP / Head
    "vp": 24, "vice president": 24, "head": 22,
    # Director
    "director": 20,
    # Senior management
    "senior manager": 16, "manager": 14,
    # Senior individual
    "senior": 12, "lead": 12, "principal": 14,
    # Mid-level
    "analyst": 8, "specialist": 8, "coordinator": 6,
    "associate": 6, "executive": 10,
    # Entry
    "intern": 2, "assistant": 4, "junior": 4,
}

_INDUSTRY_SCORES: dict[str, int] = {
    "saas": 25, "software": 22, "technology": 22, "tech": 22,
    "finance": 22, "fintech": 24, "banking": 20,
    "healthcare": 20, "healthtech": 22, "biotech": 18,
    "insurance": 16, "insurtech": 18,
    "ai": 24, "machine learning": 24,
    "cybersecurity": 20, "security": 18,
    "e-commerce": 14, "ecommerce": 14, "retail": 10,
    "logistics": 12, "supply chain": 12,
    "education": 10, "edtech": 14,
    "media": 10, "advertising": 10,
    "startup": 16, "consulting": 14,
    "manufacturing": 8, "real estate": 8,
    "government": 6, "nonprofit": 5,
}

_EMAIL_BONUSES: dict[str, int] = {
    # Corporate domains score higher than free mail
    "gmail.com": -4, "yahoo.com": -6, "hotmail.com": -6,
    "outlook.com": -3, "aol.com": -8,
}

_REASON_TEMPLATES: dict[str, list[str]] = {
    "hot": [
        "{role} at {company} in the {industry} sector is a high-value decision-maker with strong buying authority.",
        "Senior leadership position at {company} combined with the high-growth {industry} industry makes this a top-priority lead.",
        "{name} holds a key decision-making role at {company}, operating in the lucrative {industry} space.",
    ],
    "warm": [
        "{role} at {company} shows moderate buying potential in the {industry} sector — worth nurturing.",
        "{name} operates in a relevant role at {company}; the {industry} industry presents decent opportunity.",
        "Mid-level influence at {company} in {industry} — a solid prospect to develop with targeted outreach.",
    ],
    "cold": [
        "{role} at {company} in {industry} has limited immediate decision-making authority — consider long-term nurturing.",
        "{name}'s current role at {company} suggests lower buying influence, though {industry} may present future opportunity.",
        "Lower seniority at {company} in {industry} — best approached as a long-term relationship-building opportunity.",
    ],
}


def _match_score(text: str, lookup: dict[str, int], default: int = 5) -> int:
    """Find the best matching key in lookup for the given text."""
    text_lower = text.lower().strip()
    best_score = default
    best_len = 0
    for key, score in lookup.items():
        if key in text_lower and len(key) > best_len:
            best_score = score
            best_len = len(key)
    return best_score


def _score_lead_local(lead: Lead) -> ScoreResult:
    """Rule-based scoring with slight randomness for realism."""
    role_score = _match_score(lead.role, _ROLE_SCORES, default=8)
    industry_score = _match_score(lead.industry, _INDUSTRY_SCORES, default=8)

    # Email domain bonus/penalty
    domain = lead.email.split("@")[-1].lower() if "@" in lead.email else ""
    email_bonus = _EMAIL_BONUSES.get(domain, 3)  # corporate = +3

    # Slight randomness (±5) for realism
    noise = random.randint(-5, 5)

    raw_score = role_score + industry_score + email_bonus + noise
    score = max(0, min(100, raw_score))

    if score >= 70:
        category = "hot"
    elif score >= 40:
        category = "warm"
    else:
        category = "cold"

    reason = random.choice(_REASON_TEMPLATES[category]).format(
        name=lead.name, role=lead.role,
        company=lead.company, industry=lead.industry,
    )

    return ScoreResult(score=score, category=category, reason=reason)


# ── OpenAI scoring (opt-in) ────────────────────────────────────────────────

async def _score_lead_openai(lead: Lead) -> ScoreResult:
    """Score a lead using OpenAI (enabled via USE_REAL_AI=true)."""
    from openai import AsyncOpenAI
    from backend.config import OPENAI_API_KEY, OPENAI_MODEL

    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    prompt = f"""Score this B2B lead 0-100. Return ONLY JSON: {{"score":<int>,"category":"hot|warm|cold","reason":"<sentence>"}}

Name: {lead.name} | Email: {lead.email} | Company: {lead.company} | Role: {lead.role} | Industry: {lead.industry}

hot>=70, warm 40-69, cold<40."""

    response = await client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2, max_tokens=200,
    )
    raw = response.choices[0].message.content or ""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    data = json.loads(match.group(0) if match else raw)
    return ScoreResult(score=int(data["score"]), category=data["category"], reason=data["reason"])


# ── Public API ─────────────────────────────────────────────────────────────

async def score_lead(lead: Lead) -> ScoreResult:
    if USE_REAL_AI:
        return await _score_lead_openai(lead)
    # Small delay to simulate AI processing
    await asyncio.sleep(random.uniform(0.05, 0.15))
    return _score_lead_local(lead)
