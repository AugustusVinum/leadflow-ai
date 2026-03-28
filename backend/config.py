"""
LeadFlow AI – Configuration

Toggle between local AI simulation and real OpenAI calls.
Set USE_REAL_AI=true and OPENAI_API_KEY in .env for production.
Default: local rule-based simulation (zero API cost).
"""
import os

# ── AI Mode ──────────────────────────────────────────────────────────────────
USE_REAL_AI: bool = os.getenv("USE_REAL_AI", "false").lower() in ("true", "1", "yes")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# ── Processing ───────────────────────────────────────────────────────────────
MAX_CONCURRENT: int = int(os.getenv("MAX_CONCURRENT", "5"))
