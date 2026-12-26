"""Central configuration for the Autonomous Bounty & Grant Radar ($0 stack)."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

# Public GitHub issue queries targeting open, active software bounties
GITHUB_QUERIES = [
    'is:issue is:open label:bounty state:open sort:updated-desc',
    'is:issue is:open label:"💎 Bounty" state:open sort:updated-desc',
    'is:issue is:open "USD" bounty in:title,body state:open sort:updated-desc',
]

MAX_PER_QUERY = int(os.getenv("MAX_PER_QUERY", "25"))
MIN_VERIFIED_SCORE = int(os.getenv("MIN_VERIFIED_SCORE", "30"))
TEASER_COUNT = int(os.getenv("TEASER_COUNT", "5"))
LLM_ENRICH_LIMIT = int(os.getenv("LLM_ENRICH_LIMIT", "15"))

# Optional free-tier API keys (pipeline works with zero keys via deterministic fallback)
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()

# Customize once you create your free Gumroad / Lemon Squeezy listing
PRODUCT_URL = os.getenv("PRODUCT_URL", "https://caprokaran.gumroad.com/l/bounty-radar")
PRODUCT_PRICE = os.getenv("PRODUCT_PRICE", "$9")
PRODUCT_TITLE = os.getenv("PRODUCT_TITLE", "Weekly Verified Open-Source & AI Bounty Pack")
