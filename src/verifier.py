"""Verifier module: strict quality gate before anything reaches customers."""

from __future__ import annotations

from typing import Any

from config import MIN_VERIFIED_SCORE

NOISE_REPO_TERMS = (
    "bounty-finder",
    "bounty-plaza",
    "bounty-bot",
    "bounty-hunter",
    "bounty-radar",
    "toyol",
)
NOISE_TITLE_TERMS = (
    "bounty patrol",
    "calon ganjaran",
    "auto-scraped",
    "ops digest",
    "weekly digest",
)


def verify_bounties(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Filter out invalid, closed, duplicate, aggregator-noise, or low-score entries."""
    verified: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    rejected: dict[str, int] = {
        "duplicate": 0,
        "not_open": 0,
        "missing_fields": 0,
        "noise": 0,
        "low_score": 0,
    }

    for row in items:
        url = (row.get("url") or "").strip()
        repo_low = (row.get("repo") or "").lower()
        title_low = (row.get("title") or "").lower()
        if url in seen_urls:
            rejected["duplicate"] += 1
            continue
        if row.get("state") != "open":
            rejected["not_open"] += 1
            continue
        if not row.get("title") or not url or not row.get("repo"):
            rejected["missing_fields"] += 1
            continue
        if any(t in repo_low for t in NOISE_REPO_TERMS) or any(t in title_low for t in NOISE_TITLE_TERMS):
            rejected["noise"] += 1
            continue
        if int(row.get("score", 0)) < MIN_VERIFIED_SCORE:
            rejected["low_score"] += 1
            continue

        seen_urls.add(url)
        verified.append(row)

    print(
        f"[verifier] Passed: {len(verified)} | "
        f"Rejected -> duplicate={rejected['duplicate']}, "
        f"not_open={rejected['not_open']}, "
        f"missing_fields={rejected['missing_fields']}, "
        f"noise={rejected['noise']}, "
        f"low_score={rejected['low_score']}"
    )
    return verified, rejected
