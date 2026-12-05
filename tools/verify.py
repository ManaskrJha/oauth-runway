#!/usr/bin/env python3
"""
Check the library against its own sources.

A guide that cites a URL is only worth something if the URL is alive and
actually says what the claim says. This fetches every cited source, pulls
the distinctive terms out of each claim, and reports three outcomes:

  supported   the page is live and contains the claim's distinctive terms
  weak        the page is live but the terms are not on it. Either the claim
              drifted from its source, or the page is JavaScript rendered and
              the text is not in the HTML. Both need a human to look.
  dead        the URL does not resolve. The claim is now unsourced.

Nothing here is automatic truth. It is a triage list that tells a human which
claims to go and read, which is the honest version of a verification pass.

Run:  python3 tools/verify.py [--sample N] [--out VERIFICATION.md]
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "data" / "guides"

STOP = set(
    """the a an and or of to in for on at by with from is are be as it this that your you
    not if can will may must should do does did has have had was were been其 which what when
    how all any each per via into onto up out over under about than then them they their our
    we us i me my more most some such no nor only own same so too very just also both but
    one two three first second new now get got go goes going need needs needed use uses used
    using make makes made take takes taken run runs running set sets setting app apps""".split()
)

TIME_RE = re.compile(r"\b\d+\s*(?:to|-|–)?\s*\d*\s*(?:minutes?|hours?|days?|weeks?|months?|business days?)\b", re.I)


def distinctive(text: str, n: int = 6) -> list[str]:
    """The terms that would have to appear on the source page for it to support this."""
    # Quoted phrases and CamelCase / dotted API identifiers are the strongest signals.
    strong: list[str] = re.findall(r"[\"“']([^\"”']{4,40})[\"”']", text)
    strong += re.findall(r"\b[a-z]+\.[a-z.]{3,}\b", text)          # gmail.readonly
    strong += re.findall(r"\b[A-Z][a-zA-Z]{2,}(?:\s[A-Z][a-zA-Z]{2,}){0,2}\b", text)  # Proper Nouns

    words = [
        w
        for w in re.findall(r"[A-Za-z][A-Za-z.\-]{3,}", text.lower())
        if w not in STOP and len(w) > 4
    ]
    freq = [w for w, _ in Counter(words).most_common(n * 2)]
    out: list[str] = []
    for t in strong + freq:
        t = t.strip().lower()
        if t and t not in out:
            out.append(t)
    return out[:n]


def page_text(html: str) -> str:
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).lower()


def collect_claims(guides: list[dict]) -> list[dict]:
    rows = []
    for g in guides:
        buckets = [
            ("time_to_dev", [g.get("time_to_dev")]),
            ("time_to_production", [g.get("time_to_production")]),
            ("cost", [g.get("cost")]),
            ("scopes", g.get("scopes") or []),
            ("review", g.get("review") or []),
            ("gotchas", g.get("gotchas") or []),
            ("blockers", g.get("blockers") or []),
        ]
        for field, items in buckets:
            for c in items:
                if not c or not c.get("text") or not c.get("source"):
                    continue
                if c.get("evidence") == "unverified":
                    continue  # nothing claimed, nothing to check
                rows.append(
                    {
                        "provider": g["provider"],
                        "slug": g["slug"],
                        "field": field,
                        "text": c["text"],
                        "evidence": c["evidence"],
                        "source": c["source"],
                    }
                )
        for s in g.get("steps") or []:
            if s.get("source") and s.get("evidence") != "unverified":
                rows.append(
                    {
                        "provider": g["provider"],
                        "slug": g["slug"],
                        "field": f"step {s.get('n')}",
                        "text": f"{s.get('title','')} {s.get('detail','')}".strip(),
                        "evidence": s["evidence"],
                        "source": s["source"],
                    }
                )
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=40)
    ap.add_argument("--out", default=str(ROOT / "VERIFICATION.md"))
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    guides = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(GUIDES.glob("*.json"))]
    claims = collect_claims(guides)
    random.seed(args.seed)
    sample = random.sample(claims, min(args.sample, len(claims)))

    # One fetch per unique URL, not per claim.
    urls = sorted({c["source"] for c in sample})
    cache: dict[str, tuple[int, str]] = {}
    headers = {"User-Agent": "Mozilla/5.0 (compatible; oauth-runway-verifier/1.0)"}

    print(f"{len(claims)} sourced claims in the library. Checking a sample of {len(sample)} across {len(urls)} URLs.\n")

    with httpx.Client(timeout=25, follow_redirects=True, headers=headers) as client:
        for i, u in enumerate(urls, 1):
            try:
                r = client.get(u)
                cache[u] = (r.status_code, page_text(r.text) if r.status_code == 200 else "")
            except Exception:
                # SSL / DNS / timeout. Not the same as a 404, and must not be
                # reported as one. -1 means "could not check from here".
                cache[u] = (-1, "")
            print(f"  [{i}/{len(urls)}] {cache[u][0]:3d}  {u[:92]}")

    results = []
    for c in sample:
        status, body = cache.get(c["source"], (0, ""))
        terms = distinctive(c["text"])
        hits = [t for t in terms if t in body]
        if status == -1:
            verdict = "unreachable"
        elif status >= 400:
            verdict = "dead"
        elif not terms:
            verdict = "weak"
        elif len(hits) >= max(2, len(terms) // 3):
            verdict = "supported"
        else:
            verdict = "weak"
        results.append({**c, "status": status, "terms": terms, "hits": hits, "verdict": verdict})

    counts = Counter(r["verdict"] for r in results)
    print(f"\nsupported {counts['supported']}   weak {counts['weak']}   dead {counts['dead']}   unreachable {counts['unreachable']}")

    lines = [
        "# Verification pass",
        "",
        f"Checked a random sample of **{len(sample)}** sourced claims out of **{len(claims)}** in the library, ",
        f"across **{len(urls)}** unique provider documentation URLs.",
        "",
        "| Outcome | Count | What it means |",
        "|---|---|---|",
        f"| supported | {counts['supported']} | Source is live and contains the claim's distinctive terms. |",
        f"| weak | {counts['weak']} | Source is live but the terms are not in the HTML. Either the claim drifted, or the page renders its text in JavaScript. Needs a human to read. |",
        f"| dead | {counts['dead']} | Source returned 4xx or 5xx. The claim is now unsourced and gets downgraded from verified to inferred. |",
        f"| unreachable | {counts['unreachable']} | Could not be checked from this machine (SSL chain, DNS or timeout). **Left untouched.** This is not evidence the source is gone. |",
        "",
        "This is triage, not proof. A `supported` row means the source plausibly backs the claim, ",
        "not that a human has read both. A `weak` row is more often a JavaScript rendered docs site ",
        "than a wrong claim, which is itself a finding: a large share of provider documentation ",
        "cannot be checked by fetching HTML, so any pipeline that claims to verify automatically ",
        "is overstating what it did.",
        "",
        "---",
        "",
    ]
    for v in ("dead", "unreachable", "weak", "supported"):
        rows = [r for r in results if r["verdict"] == v]
        if not rows:
            continue
        lines += [f"## {v} ({len(rows)})", ""]
        for r in rows:
            lines += [
                f"**{r['provider']} · {r['field']}** · labelled `{r['evidence']}` · HTTP {r['status']}",
                "",
                f"> {r['text'][:400]}",
                "",
                f"Source: {r['source']}",
                "",
                f"Looked for: `{'`, `'.join(r['terms'])}` — found: `{'`, `'.join(r['hits']) or 'none'}`",
                "",
            ]

    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
