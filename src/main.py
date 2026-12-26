"""Entrypoint: orchestrates Scout -> Worker -> Verifier -> Packager."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly as `python src/main.py`
sys.path.insert(0, str(Path(__file__).resolve().parent))

from packager import package_outputs
from scout import scout_github_bounties
from verifier import verify_bounties
from worker import enrich_bounties


def main() -> int:
    print("=== Autonomous Bounty Radar: Starting Run ===")
    raw = scout_github_bounties()
    if not raw:
        print("[main] No raw candidates returned. Check network or GitHub rate limit.")
        return 1

    enriched = enrich_bounties(raw)
    verified, rejected = verify_bounties(enriched)
    if not verified:
        print("[main] No candidates passed verification threshold.")
        return 1

    paths = package_outputs(verified, rejected)
    print("\n=== Run Complete! Generated Deliverables ===")
    for label, p in paths.items():
        print(f"  - {label:12s}: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
