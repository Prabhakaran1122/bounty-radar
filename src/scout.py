"""Scout module: discovers live open bounties from public GitHub APIs."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from config import GITHUB_QUERIES, GITHUB_TOKEN, MAX_PER_QUERY


def _github_get(url: str) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "bounty-radar/1.0 (+https://github.com)",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _repo_from_url(repo_api_url: str) -> str:
    # Converts https://api.github.com/repos/owner/name -> owner/name
    parts = repo_api_url.rstrip("/").split("/")
    if len(parts) >= 2:
        return f"{parts[-2]}/{parts[-1]}"
    return repo_api_url


def scout_github_bounties() -> list[dict[str, Any]]:
    """Fetch and deduplicate open bounty issues from public GitHub search."""
    seen_urls: set[str] = set()
    results: list[dict[str, Any]] = []

    for query in GITHUB_QUERIES:
        encoded = urllib.parse.quote(query, safe="")
        url = (
            f"https://api.github.com/search/issues"
            f"?q={encoded}&per_page={MAX_PER_QUERY}"
        )
        try:
            payload = _github_get(url)
        except urllib.error.HTTPError as exc:
            print(f"[scout] GitHub HTTP {exc.code} for query '{query}': {exc.reason}")
            continue
        except Exception as exc:  # noqa: BLE001
            print(f"[scout] Error fetching query '{query}': {exc}")
            continue

        items = payload.get("items", [])
        print(f"[scout] Query returned {len(items)} items: {query}")

        for item in items:
            html_url = item.get("html_url", "")
            if not html_url or html_url in seen_urls:
                continue
            seen_urls.add(html_url)

            labels = [lbl.get("name", "") for lbl in item.get("labels", []) if lbl.get("name")]
            repo = _repo_from_url(item.get("repository_url", ""))
            body = (item.get("body") or "").strip()

            results.append(
                {
                    "id": item.get("id"),
                    "title": (item.get("title") or "").strip(),
                    "url": html_url,
                    "repo": repo,
                    "state": item.get("state", ""),
                    "labels": labels,
                    "comments": int(item.get("comments", 0)),
                    "created_at": item.get("created_at", ""),
                    "updated_at": item.get("updated_at", ""),
                    "body": body[:2000],
                }
            )

    print(f"[scout] Total unique raw candidates: {len(results)}")
    return results
