"""
Outreach message generation service.

Uses template-based local logic by default.
Set USE_REAL_AI=true in .env to enable OpenAI generation.
"""
import asyncio
import json
import logging
import random
import re

from backend.config import USE_REAL_AI
from backend.models.lead import Lead, ScoreResult, MessageResult

logger = logging.getLogger(__name__)

# ── Templates by category ──────────────────────────────────────────────────

_SUBJECTS: dict[str, list[str]] = {
    "hot": [
        "Quick question for {role}s at {company}",
        "{name}, a strategic idea for {company}",
        "Helping {company} accelerate growth in {industry}",
        "Tailored for {company}: a {industry} advantage",
    ],
    "warm": [
        "{name}, noticed something about {company}",
        "An idea worth 5 minutes — {company} + {industry}",
        "For {role}s solving challenges in {industry}",
        "Could this help {company} in {industry}?",
    ],
    "cold": [
        "New perspective for {industry} professionals",
        "{name}, a resource for {role}s in {industry}",
        "Something {industry} teams are talking about",
        "Worth a look: insights for {company}",
    ],
}

_BODIES: dict[str, list[str]] = {
    "hot": [
        (
            "Hi {name},\n\n"
            "I've been tracking how {industry} leaders like {company} are navigating this market, "
            "and I wanted to reach out directly.\n\n"
            "As {role}, you're likely focused on driving efficiency and scaling what works. "
            "We've helped similar companies in {industry} cut operational overhead by 30-40% "
            "while accelerating their core growth metrics.\n\n"
            "Would you be open to a 15-minute call this week to explore whether there's a fit?\n\n"
            "Best,\nLeadFlow AI Team"
        ),
        (
            "Hi {name},\n\n"
            "In my research on {company}, I noticed some exciting momentum in your {industry} work. "
            "Given your role as {role}, I imagine scaling without adding complexity is a priority.\n\n"
            "We've built a platform specifically for teams like yours — one that's already helping "
            "{industry} companies streamline their pipeline and close 2x faster.\n\n"
            "I'd love to share a few data points. Does a brief call on Tuesday or Thursday work?\n\n"
            "Regards,\nLeadFlow AI Team"
        ),
    ],
    "warm": [
        (
            "Hi {name},\n\n"
            "I came across {company} while researching {industry} companies doing interesting work. "
            "As a {role}, you probably deal with the challenge of balancing speed and quality daily.\n\n"
            "I wanted to share a quick resource we put together specifically for {industry} teams — "
            "it covers strategies that have helped similar companies improve their workflows by 25%.\n\n"
            "Would you like me to send it over? No strings attached.\n\n"
            "Cheers,\nLeadFlow AI Team"
        ),
        (
            "Hi {name},\n\n"
            "I noticed {company} is growing in the {industry} space — congratulations on the momentum.\n\n"
            "In my experience working with {industry} teams, {role}s often face a common bottleneck "
            "around operational visibility. We've helped teams solve this without adding overhead.\n\n"
            "If you're curious, I'd be happy to share a 2-minute case study. Just reply and I'll send the link.\n\n"
            "Best,\nLeadFlow AI Team"
        ),
    ],
    "cold": [
        (
            "Hi {name},\n\n"
            "I know your inbox is busy, so I'll keep this brief.\n\n"
            "We recently published a guide on how {industry} companies are modernizing their approach "
            "to lead management and revenue operations. Given your work at {company}, "
            "it seemed relevant.\n\n"
            "Here's the link if you're interested: [Resource Link]\n\n"
            "No follow-up unless you'd like one.\n\n"
            "Take care,\nLeadFlow AI Team"
        ),
        (
            "Hi {name},\n\n"
            "Quick note — I've been compiling insights from {industry} professionals on the biggest "
            "challenges facing teams like yours at {company}.\n\n"
            "If you'd be open to it, I'd love to include your perspective. It's a 3-minute survey "
            "and you'll get the full report when it's ready.\n\n"
            "Either way, keep up the great work.\n\n"
            "Best,\nLeadFlow AI Team"
        ),
    ],
}


def _generate_local(lead: Lead, score_data: ScoreResult) -> MessageResult:
    """Template-based message generation with category-appropriate tone."""
    cat = score_data.category
    subject = random.choice(_SUBJECTS.get(cat, _SUBJECTS["cold"])).format(
        name=lead.name, role=lead.role,
        company=lead.company, industry=lead.industry,
    )
    body = random.choice(_BODIES.get(cat, _BODIES["cold"])).format(
        name=lead.name, role=lead.role,
        company=lead.company, industry=lead.industry,
    )
    return MessageResult(subject=subject, body=body)


# ── OpenAI generation (opt-in) ──────────────────────────────────────────────

async def _generate_openai(lead: Lead, score_data: ScoreResult) -> MessageResult:
    """Generate a message using OpenAI (enabled via USE_REAL_AI=true)."""
    from openai import AsyncOpenAI
    from backend.config import OPENAI_API_KEY, OPENAI_MODEL

    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    prompt = f"""Write a B2B outreach email. Return ONLY JSON: {{"subject":"...","body":"..."}}

Lead: {lead.name}, {lead.role} at {lead.company} ({lead.industry})
Score: {score_data.score}/100 ({score_data.category}). Reason: {score_data.reason}

Rules: personalized, concise, no filler, tone matches score category."""

    response = await client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7, max_tokens=500,
    )
    raw = response.choices[0].message.content or ""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    data = json.loads(match.group(0) if match else raw)
    return MessageResult(subject=data["subject"], body=data["body"])


# ── Public API ─────────────────────────────────────────────────────────────

async def generate_message(lead: Lead, score_data: ScoreResult) -> MessageResult:
    if USE_REAL_AI:
        return await _generate_openai(lead, score_data)
    await asyncio.sleep(random.uniform(0.05, 0.15))
    return _generate_local(lead, score_data)
