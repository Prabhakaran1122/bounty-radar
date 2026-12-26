"""Packager module: outputs sellable digital packs, free teaser, and static landing page."""

from __future__ import annotations

import csv
import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import OUTPUT_DIR, PRODUCT_PRICE, PRODUCT_TITLE, PRODUCT_URL, TEASER_COUNT

CSV_FIELDS = [
    "score",
    "reward",
    "reward_usd_est",
    "difficulty",
    "est_effort",
    "skills",
    "category",
    "repo",
    "title",
    "comments",
    "updated_days_ago",
    "labels",
    "summary",
    "url",
]


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _write_full_markdown(path: Path, date_str: str, rows: list[dict[str, Any]]) -> None:
    lines = [
        f"# {PRODUCT_TITLE} ({date_str})",
        "",
        f"**Verified Open Opportunities:** {len(rows)}  ",
        f"**Generated Automatically:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "| Score | Reward | Difficulty | Effort | Skills | Repo | Comments | Issue |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        safe_title = r["title"].replace("|", "\\|")
        lines.append(
            f"| {r['score']} | {r['reward']} | {r.get('difficulty', 'Medium')} | "
            f"{r.get('est_effort', 'TBD')} | {r.get('skills', '')} | `{r['repo']}` | "
            f"{r['comments']} | [{safe_title}]({r['url']}) |"
        )
    lines.extend(["", "## Action Notes", ""])
    for r in rows:
        lines.append(f"### [{r['title']}]({r['url']})")
        lines.append(
            f"- **Repo:** `{r['repo']}` | **Reward:** {r['reward']} | "
            f"**Score:** {r['score']}/100 | **Difficulty:** {r.get('difficulty', 'Medium')} ({r.get('est_effort', 'TBD')}) | "
            f"**Skills:** {r.get('skills', '')} | **Comments:** {r['comments']}"
        )
        lines.append(f"- **Summary:** {r['summary']}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_teaser_markdown(path: Path, date_str: str, rows: list[dict[str, Any]]) -> None:
    top = rows[:TEASER_COUNT]
    lines = [
        f"# Free Weekly Bounty Radar — Top {len(top)} Verified Leads ({date_str})",
        "",
        f"Every week our automated pipeline scans open-source repositories, removes closed/stale noise, "
        f"and ranks the highest-opportunity bounties. This week **{len(rows)}** opportunities passed verification.",
        "",
    ]
    for idx, r in enumerate(top, start=1):
        lines.append(f"### {idx}. {r['title']}")
        lines.append(
            f"- **Repository:** `{r['repo']}` | **Reward:** {r['reward']} | "
            f"**Score:** {r['score']}/100 | **Competition:** {r['comments']} comments"
        )
        lines.append(f"- **Quick Note:** {r['summary']}")
        lines.append(f"- **Direct Link:** {r['url']}")
        lines.append("")

    remaining = max(0, len(rows) - len(top))
    lines.extend(
        [
            "---",
            f"### Want all {len(rows)} verified bounties ({remaining} more) in clean CSV + JSON + Markdown?",
            f"Get the full weekly pack for **{PRODUCT_PRICE}**: {PRODUCT_URL}",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_landing_html(path: Path, date_str: str, rows: list[dict[str, Any]]) -> None:
    top = rows[:TEASER_COUNT]
    cards = []
    for r in top:
        cards.append(
            f"""
            <article class="card">
              <div class="meta">
                <span class="badge score">Score {r['score']}/100</span>
                <span class="badge reward">{html.escape(r['reward'])}</span>
                <span class="badge cat">{html.escape(r.get('difficulty', 'Medium'))} &middot; {html.escape(r.get('est_effort', 'TBD'))}</span>
                <span class="badge skills">{html.escape(r.get('skills', ''))}</span>
              </div>
              <h3><a href="{html.escape(r['url'])}" target="_blank" rel="noopener">{html.escape(r['title'])}</a></h3>
              <p class="repo">{html.escape(r['repo'])} &middot; {r['comments']} comments &middot; updated {r['updated_days_ago']}d ago</p>
              <p class="summary">{html.escape(r['summary'])}</p>
            </article>
            """
        )

    total_est = sum(float(r.get("reward_usd_est", 0) or 0) for r in rows)
    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(PRODUCT_TITLE)}</title>
  <style>
    :root {{ --bg:#0b1020; --panel:#131b31; --text:#eef2ff; --muted:#9fb0d0; --accent:#4ade80; --border:#253153; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
    .wrap {{ max-width:860px; margin:0 auto; padding:48px 20px 72px; }}
    h1 {{ font-size:2rem; margin:0 0 8px; }}
    .sub {{ color:var(--muted); margin:0 0 28px; }}
    .stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:28px; }}
    .stat {{ background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:16px; }}
    .stat b {{ display:block; font-size:1.4rem; color:var(--accent); }}
    .stat span {{ color:var(--muted); font-size:0.9rem; }}
    .cta {{ display:inline-block; background:var(--accent); color:#052e16; font-weight:700; text-decoration:none; padding:12px 22px; border-radius:8px; margin-bottom:32px; }}
    .card {{ background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:18px; margin-bottom:14px; }}
    .card h3 {{ margin:10px 0 6px; font-size:1.08rem; }}
    .card a {{ color:var(--text); text-decoration:none; }}
    .card a:hover {{ text-decoration:underline; }}
    .repo {{ color:var(--muted); font-size:0.88rem; margin:0 0 8px; }}
    .summary {{ margin:0; font-size:0.95rem; color:#dbe5ff; }}
    .badge {{ display:inline-block; font-size:0.75rem; font-weight:600; padding:3px 8px; border-radius:999px; margin-right:6px; border:1px solid var(--border); }}
    .score {{ color:var(--accent); }}
    .reward {{ color:#fbbf24; }}
    .cat {{ color:#93c5fd; }}
    .skills {{ color:#d8b4fe; }}
    footer {{ margin-top:36px; color:var(--muted); font-size:0.85rem; }}
  </style>
</head>
<body>
  <main class="wrap">
    <h1>{html.escape(PRODUCT_TITLE)}</h1>
    <p class="sub">Automated open-source &amp; AI bounty intelligence. Updated {html.escape(date_str)}.</p>
    <section class="stats">
      <div class="stat"><b>{len(rows)}</b><span>Verified Open Bounties</span></div>
      <div class="stat"><b>${total_est:,.0f}+</b><span>Detected Stated Pool</span></div>
      <div class="stat"><b>{len(top)}</b><span>Free Preview Below</span></div>
    </section>
    <a class="cta" href="{html.escape(PRODUCT_URL)}" target="_blank" rel="noopener">Get Full CSV + JSON + Report ({html.escape(PRODUCT_PRICE)})</a>
    <h2>Top {len(top)} Verified Leads (Free Preview)</h2>
    {''.join(cards)}
    <footer>Generated automatically by Bounty Radar (zero-cost Python + GitHub Actions pipeline).</footer>
  </main>
</body>
</html>
"""
    path.write_text(doc, encoding="utf-8")


def package_outputs(rows: list[dict[str, Any]], rejected: dict[str, int]) -> dict[str, str]:
    """Write all sellable and free-distribution files into output/."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    csv_path = OUTPUT_DIR / f"full_bounty_pack_{date_str}.csv"
    json_path = OUTPUT_DIR / f"full_bounty_pack_{date_str}.json"
    md_path = OUTPUT_DIR / f"full_bounty_pack_{date_str}.md"
    teaser_path = OUTPUT_DIR / f"free_teaser_{date_str}.md"
    html_path = OUTPUT_DIR / "index.html"

    _write_csv(csv_path, rows)
    json_path.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "verified_count": len(rows),
                "rejected_summary": rejected,
                "items": rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    _write_full_markdown(md_path, date_str, rows)
    _write_teaser_markdown(teaser_path, date_str, rows)
    _write_landing_html(html_path, date_str, rows)

    # Also mirror to docs/ for one-click GitHub Pages hosting
    docs_dir = OUTPUT_DIR.parent / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    docs_html_path = docs_dir / "index.html"
    _write_landing_html(docs_html_path, date_str, rows)
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

    return {
        "csv": str(csv_path),
        "json": str(json_path),
        "markdown": str(md_path),
        "teaser": str(teaser_path),
        "landing_html": str(html_path),
        "pages_html": str(docs_html_path),
    }
