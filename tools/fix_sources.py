#!/usr/bin/env python3
"""
Repair or downgrade claims whose source does not resolve.

This is the correction half of the verification loop. verify.py finds the dead
URLs; this acts on them.

Two behaviours, in order:

1. If the dead URL is in REPAIRS, swap in the working one. The Salesforce
   security implementation guide, for example, came back from research with a
   truncated path. The document exists, the citation was just wrong.

2. Otherwise, downgrade the claim from "verified" to "inferred" and say why.
   A claim whose source 404s is no longer verified, whatever it said yesterday.
   Leaving it marked verified would be the single most dishonest thing this
   product could do, because the label is the entire value proposition.

Run:  python3 tools/fix_sources.py [--dry-run]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "data" / "guides"

# Dead URL -> working replacement, confirmed by hand.
REPAIRS = {
    "https://resources.docs.salesforce.com/262/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf":
        "https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf",
}

UNREACHABLE = -1   # could not check, which is not the same as dead

CLAIM_FIELDS = ["scopes", "review", "gotchas", "blockers"]
SINGLE_FIELDS = ["time_to_dev", "time_to_production", "cost"]


def check(url: str, client: httpx.Client, cache: dict[str, int]) -> int:
    """HEAD first. Several provider docs are large PDFs and downloading the
    body just to learn the status code was timing out and marking live
    documents dead. That bug cost the Salesforce guide every one of its
    verified claims before it was caught."""
    if url in cache:
        return cache[url]
    code = UNREACHABLE
    for method in ("HEAD", "GET"):
        try:
            r = client.request(method, url)
            code = r.status_code
            if code < 400:
                break
        except Exception:
            # SSL failures, DNS failures and timeouts are NOT the same as a 404.
            # Treating them as dead silently destroyed every verified claim on
            # the Salesforce guide, because that host's certificate chain does
            # not resolve under this Python but the document is perfectly live.
            # "I could not check" must never be recorded as "this is gone".
            code = UNREACHABLE
    cache[url] = code
    return code


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cache: dict[str, int] = {}
    headers = {"User-Agent": "Mozilla/5.0 (compatible; oauth-runway-verifier/1.0)"}
    repaired = downgraded = 0
    nonlocal_unchecked: list[tuple[str, str, str]] = []

    with httpx.Client(timeout=25, follow_redirects=True, headers=headers) as client:
        for path in sorted(GUIDES.glob("*.json")):
            g = json.loads(path.read_text(encoding="utf-8"))
            changed = False

            def handle(obj: dict, where: str) -> None:
                nonlocal changed, repaired, downgraded
                src = (obj.get("source") or "").strip()
                if not src:
                    return
                if src in REPAIRS:
                    obj["source"] = REPAIRS[src]
                    print(f"  repaired  {g['slug']:14s} {where}")
                    repaired += 1
                    changed = True
                    src = obj["source"]
                code = check(src, client, cache)
                if code == UNREACHABLE:
                    nonlocal_unchecked.append((g["slug"], where, src))
                    return
                if code >= 400 and obj.get("evidence") == "verified":
                    obj["evidence"] = "inferred"
                    obj["source_note"] = f"Source returned HTTP {code} on last check; downgraded from verified."
                    print(f"  downgraded {g['slug']:14s} {where}  HTTP {code}  {src[:60]}")
                    downgraded += 1
                    changed = True

            for f in SINGLE_FIELDS:
                if isinstance(g.get(f), dict):
                    handle(g[f], f)
            for f in CLAIM_FIELDS:
                for i, c in enumerate(g.get(f) or []):
                    handle(c, f"{f}[{i}]")
            for s in g.get("steps") or []:
                handle(s, f"step {s.get('n')}")

            g["sources"] = [REPAIRS.get(u, u) for u in (g.get("sources") or [])]
            # Keep anything that is not provably gone. Unreachable stays.
            g["sources"] = [u for u in g["sources"] if check(u, client, cache) < 400]

            if changed and not args.dry_run:
                path.write_text(json.dumps(g, indent=2), encoding="utf-8")

    print(f"\nrepaired {repaired}, downgraded {downgraded}, could not check {len(nonlocal_unchecked)}"
          + ("  (dry run, nothing written)" if args.dry_run else ""))
    if nonlocal_unchecked:
        hosts = sorted({u.split("/")[2] for _, _, u in nonlocal_unchecked})
        print("  unreachable from this machine (left untouched): " + ", ".join(hosts))


if __name__ == "__main__":
    main()
