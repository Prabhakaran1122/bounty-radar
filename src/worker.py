"""Worker module: scores bounties and enriches them using optional free LLM APIs."""

from __future__ import annotations

import json
import re
import urllib.request
from datetime import datetime, timezone
from typing import Any

from config import (
    GEMINI_API_KEY,
    GROQ_API_KEY,
    LLM_ENRICH_LIMIT,
    OPENROUTER_API_KEY,
)

MONEY_PATTERNS = [
    re.compile(r"\$\s?(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)", re.IGNORECASE),
    re.compile(r"(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)\s?(?:USD|USDC|USDT)\b", re.IGNORECASE),
    re.compile(r"€\s?(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)", re.IGNORECASE),
]


def _extract_reward(title: str, body: str) -> tuple[str, float]:
    """Prefer explicit payout amounts stated in the issue title before scanning body."""
    for text in (title, body):
        best_amount = 0.0
        best_label = "Unspecified"
        for pat in MONEY_PATTERNS:
            for match in pat.finditer(text):
                raw_num = match.group(1).replace(",", "")
                try:
                    val = float(raw_num)
                except ValueError:
                    continue
                if 10 <= val <= 100000 and val > best_amount:
                    best_amount = val
                    token = match.group(0).strip()
                    best_label = token if any(c in token for c in "$€U") else f"${val:,.0f}"
        if best_amount > 0:
            return best_label, best_amount

    return "Unspecified", 0.0


def _estimate_category(title: str, labels: list[str]) -> str:
    combined = f"{title} {' '.join(labels)}".lower()
    if any(k in combined for k in ["doc", "readme", "guide", "translation"]):
        return "Docs / Content"
    if any(k in combined for k in ["bug", "fix", "crash", "error"]):
        return "Bug Fix"
    if any(k in combined for k in ["ai", "llm", "agent", "ml", "rag", "prompt"]):
        return "AI / ML"
    if any(k in combined for k in ["ui", "css", "frontend", "react", "design"]):
        return "Frontend / UI"
    if any(k in combined for k in ["security", "audit", "vuln"]):
        return "Security"
    return "Feature / Engineering"


def _days_since(iso_ts: str) -> int:
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        return max(0, delta.days)
    except Exception:  # noqa: BLE001
        return 999


def _compute_score(reward_val: float, comments: int, updated_days: int, body_len: int) -> int:
    score = 20  # Base for being an open bounty-labeled issue
    if reward_val >= 500:
        score += 35
    elif reward_val >= 100:
        score += 25
    elif reward_val >= 10:
        score += 15

    # Low comments = less competition / fresher opportunity
    if comments <= 2:
        score += 20
    elif comments <= 6:
        score += 12
    elif comments <= 15:
        score += 5

    # Recency bonus
    if updated_days <= 3:
        score += 15
    elif updated_days <= 14:
        score += 10
    elif updated_days <= 30:
        score += 5

    # Spec clarity bonus
    if body_len >= 200:
        score += 10
    elif body_len >= 60:
        score += 5

    return min(100, score)


SKILL_KEYWORDS = {
    "Python": ["python", "fastapi", "django", "pytest", "pandas", "pip"],
    "TypeScript": ["typescript", " ts ", ".ts", "tsx", "nextjs", "next.js"],
    "JavaScript": ["javascript", "node", "nodejs", "npm", "react", "vue"],
    "Rust": ["rust", "cargo", "crate"],
    "Go": ["golang", " go ", "goroutine"],
    "AI / LLM": ["llm", "ai ", "agent", "mcp", "rag", "openai", "gemini", "claude", "prompt"],
    "Web3 / Crypto": ["solidity", "zk", "zcash", "usdc", "smart contract", "blockchain", "web3"],
    "Docs / Writing": ["readme", "docs", "documentation", "guide", "translation", "tutorial"],
    "Security": ["security", "audit", "vulnerability", "xss", "cve"],
    "SQL / Data": ["sql", "postgres", "sqlite", "csv", "etl", "scraping", "dataset"],
    "UI / CSS": ["css", "tailwind", "ui ", "frontend", "figma", "layout"],
}


def _extract_skills(text: str, category: str) -> list[str]:
    low = f" {text.lower()} "
    found = [skill for skill, keys in SKILL_KEYWORDS.items() if any(k in low for k in keys)]
    if not found:
        if category == "Docs / Content":
            found.append("Docs / Writing")
        elif category == "Frontend / UI":
            found.append("UI / CSS")
        else:
            found.append("General Dev")
    return found[:4]


def _estimate_difficulty_and_effort(
    title: str, labels: list[str], reward_val: float, body_len: int
) -> tuple[str, str]:
    combined = f"{title} {' '.join(labels)}".lower()
    if any(k in combined for k in ["good first issue", "docs", "readme", "translation", "typo"]):
        return "Easy / Quick Win", "1-3 hrs"
    if reward_val >= 2000 or body_len >= 1200 or any(k in combined for k in ["grant", "architecture", "harness", "security"]):
        return "Hard / High Scope", "1+ week"
    if reward_val >= 300 or any(k in combined for k in ["integration", "dashboard", "refactor"]):
        return "Medium", "1-3 days"
    if reward_val >= 50:
        return "Easy-Medium", "0.5-1 day"
    return "Medium", "0.5-2 days"


def _deterministic_summary(
    title: str,
    category: str,
    reward: str,
    comments: int,
    difficulty: str,
    effort: str,
    skills: list[str],
) -> str:
    comp = "low competition" if comments <= 3 else f"{comments} comments"
    skill_str = ", ".join(skills[:2])
    return (
        f"{difficulty} ({effort}) · Skills: {skill_str} · {comp}. "
        f"Start by reading the issue spec & linked repo tests for: {title[:75]}."
    )


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _llm_summarize(prompt: str) -> tuple[str | None, str]:
    """Try free LLM tiers in order: Gemini -> Groq -> OpenRouter."""
    if GEMINI_API_KEY:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
            )
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            res = _post_json(url, payload, {"Content-Type": "application/json"})
            text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
            return text, "gemini"
        except Exception:  # noqa: BLE001
            pass

    if GROQ_API_KEY:
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            payload = {
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 120,
                "temperature": 0.2,
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {GROQ_API_KEY}",
            }
            res = _post_json(url, payload, headers)
            text = res["choices"][0]["message"]["content"].strip()
            return text, "groq"
        except Exception:  # noqa: BLE001
            pass

    if OPENROUTER_API_KEY:
        try:
            url = "https://openrouter.ai/api/v1/chat/completions"
            payload = {
                "model": "meta-llama/llama-3.1-8b-instruct:free",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 120,
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            }
            res = _post_json(url, payload, headers)
            text = res["choices"][0]["message"]["content"].strip()
            return text, "openrouter"
        except Exception:  # noqa: BLE001
            pass

    return None, "deterministic"


def enrich_bounties(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Score all candidates and optionally enrich top items via free LLM tiers."""
    enriched: list[dict[str, Any]] = []
    has_llm_key = bool(GEMINI_API_KEY or GROQ_API_KEY or OPENROUTER_API_KEY)

    for item in raw_items:
        reward_label, reward_val = _extract_reward(item["title"], item["body"])
        category = _estimate_category(item["title"], item["labels"])
        skills = _extract_skills(f"{item['title']} {' '.join(item['labels'])} {item['body'][:500]}", category)
        difficulty, est_effort = _estimate_difficulty_and_effort(
            item["title"], item["labels"], reward_val, len(item["body"])
        )
        updated_days = _days_since(item.get("updated_at", ""))
        score = _compute_score(
            reward_val=reward_val,
            comments=item["comments"],
            updated_days=updated_days,
            body_len=len(item["body"]),
        )

        summary = _deterministic_summary(
            item["title"], category, reward_label, item["comments"], difficulty, est_effort, skills
        )
        enriched.append(
            {
                "id": item["id"],
                "title": item["title"],
                "repo": item["repo"],
                "url": item["url"],
                "state": item["state"],
                "category": category,
                "difficulty": difficulty,
                "est_effort": est_effort,
                "skills": ", ".join(skills),
                "reward": reward_label,
                "reward_usd_est": reward_val,
                "comments": item["comments"],
                "updated_days_ago": updated_days,
                "updated_at": item["updated_at"],
                "labels": ", ".join(item["labels"][:6]),
                "score": score,
                "summary": summary,
                "summary_source": "deterministic",
                "body_len": len(item["body"]),
            }
        )

    # Sort highest opportunity score first
    enriched.sort(key=lambda x: (x["score"], x["reward_usd_est"]), reverse=True)

    # Optional LLM enrichment on top N items to stay well within free API limits
    if has_llm_key:
        for idx, row in enumerate(enriched[:LLM_ENRICH_LIMIT]):
            raw_body = next((r["body"] for r in raw_items if r["url"] == row["url"]), "")
            prompt = (
                "Summarize this open-source bounty in ONE crisp sentence (max 25 words) "
                "stating what needs to be done to earn the reward. No fluff.\n\n"
                f"Title: {row['title']}\nReward: {row['reward']}\nBody: {raw_body[:700]}"
            )
            llm_text, provider = _llm_summarize(prompt)
            if llm_text:
                row["summary"] = llm_text.replace("\n", " ")
                row["summary_source"] = provider
            if idx == 0:
                print(f"[worker] LLM router active via provider: {provider}")
    else:
        print("[worker] No LLM API key detected — using zero-cost deterministic enrichment.")

    return enriched
