#!/usr/bin/env python3
"""
Make `verified` mean something.

A review found the defect this fixes, and it was the worst one in the project:
one source URL had been stamped across an entire guide. Google had 36 of 38
sourced claims pointing at a single support page that contains the word "weeks"
zero times, while the claim attached to it says "6 to 12 weeks". Slack had 32 of
35 citations on a quickstart page that mentions neither workspaces nor review.

The product's entire pitch is that a label tells you whether to trust a line.
A label that survives no checking at all is worse than no label, because it
launders a guess into a citation.

So this fetches every cited page and asks, for each claim: does this page
actually contain the distinctive terms of this claim? If not, the claim is
demoted out of `verified` and the dud citation is stripped.

It is deliberately conservative. The question "does this page support this
sentence" is not fully answerable by string matching, so a pass here means
"plausibly supported, a human could check it" and never "proven". Where it
cannot reach a page at all, nothing is changed, because unreachable is not the
same as unsupported. That distinction cost this project a whole guide once.

Run:  python3 tools/attribute.py [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "data" / "guides"

UA = "Mozilla/5.0 (compatible; oauth-runway-attributor/1.0)"
UNREACHABLE = -1

STOP = set(
    """the a an and or of to in for on at by with from is are be as it this that your you
    not if can will may must should do does did has have had was were been which what when
    how all any each per via into onto up out over under about than then them they their our
    we us my more most some such no nor only own same so too very just also both but one two
    three first second new now get got go goes going need needs needed use uses used using
    make makes made take takes taken run runs running set sets setting app apps you'll it's
    there here while after before once every other another same still even much many few
    will would could should might must shall cannot does doesn't don't won't
    create created creating add added adding give given gives page pages click clicks
    note notes important required require requires requirement requirements""".split()
)


def distinctive(text: str, n: int = 7) -> list[str]:
    """Terms that would have to appear on a page for it to support this claim.

    The previous version let the proper-noun and quoted-phrase lists through
    without ever filtering them against STOP, so an ALL-CAPS claim header could
    emit terms like "the" and then match any page on the internet. Everything
    is filtered now, and multi-word phrases are kept whole because they are the
    strongest signal available.
    """
    raw: list[str] = []
    raw += re.findall(r"[\"“']([^\"”']{5,45})[\"”']", text)   # quoted phrases
    raw += re.findall(r"\b[a-z]+\.[a-z.]{3,}\b", text)                       # gmail.readonly
    raw += re.findall(r"\b[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,}){1,2}\b", text)  # Proper Noun Phrases
    raw += re.findall(r"\b\d{1,3}\s*(?:to|-|–)\s*\d{1,3}\s*(?:minutes?|hours?|days?|weeks?|months?)\b", text, re.I)

    words = [w for w in re.findall(r"[a-z][a-z\-]{4,}", text.lower()) if w not in STOP]
    raw += [w for w, _ in Counter(words).most_common(n * 2)]

    out: list[str] = []
    for t in raw:
        t = re.sub(r"\s+", " ", str(t)).strip().lower()
        # Every term, phrase or single word, must survive the stoplist.
        if not t or t in STOP or len(t) < 5:
            continue
        if " " not in t and t in STOP:
            continue
        if t not in out:
            out.append(t)
    return out[:n]


def page_text(html: str) -> str:
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).lower()


# A duration or a price is the part of a claim a developer actually plans
# around, and it is exactly the part term matching cannot check. "6 to 12 weeks
# for restricted Gmail" passed the first version of this because the cited page
# does contain "restricted", "Gmail" and "Drive". It contains "weeks" zero
# times. If a claim asserts a number, that number has to be on the page.
QUANTITY = re.compile(
    r"(\d{1,4})\s*(?:to|-|–|or)?\s*(\d{1,4})?\s*"
    r"(minutes?|hours?|days?|weeks?|months?|years?|usd|dollars?|%)",
    re.I,
)


def quantities(text: str) -> list[tuple[str, str]]:
    out = []
    for m in QUANTITY.finditer(text or ""):
        unit = m.group(3).lower().rstrip("s")
        for num in (m.group(1), m.group(2)):
            if num:
                out.append((num, unit))
    return out


def quantity_supported(body: str, claim: str) -> bool:
    """Every number-plus-unit in the claim must be findable on the page."""
    qs = quantities(claim)
    if not qs:
        return True          # nothing quantitative asserted, nothing to check
    for num, unit in qs:
        if not re.search(rf"\b{re.escape(num)}\b[^.]{{0,40}}{re.escape(unit)}", body, re.I):
            if unit not in body:
                return False
            if not re.search(rf"\b{re.escape(num)}\b", body):
                return False
    return True


def supports(body: str, claim: str) -> tuple[bool, list[str], list[str]]:
    """Does this page plausibly contain this claim? Conservative by design."""
    terms = distinctive(claim)
    if not terms or not body:
        return False, terms, []
    hits = [t for t in terms if t in body]
    # At least a third of the distinctive terms, and never fewer than two.
    need = max(2, (len(terms) + 2) // 3)
    if len(hits) < need:
        return False, terms, hits
    # And if it asserts a number, the number has to be there too.
    if not quantity_supported(body, claim):
        return False, terms + ["<quantity not on page>"], hits
    return True, terms, hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cache: dict[str, tuple[int, str]] = {}
    stats = Counter()
    report: list[str] = []

    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": UA}) as client:

        def body_for(url: str) -> tuple[int, str]:
            if url in cache:
                return cache[url]
            try:
                r = client.get(url)
                cache[url] = (r.status_code, page_text(r.text) if r.status_code == 200 else "")
            except Exception:
                cache[url] = (UNREACHABLE, "")
            return cache[url]

        for path in sorted(GUIDES.glob("*.json")):
            g = json.loads(path.read_text(encoding="utf-8"))
            changed = False

            def check(obj: dict, where: str) -> None:
                nonlocal changed
                if obj.get("evidence") != "verified":
                    return
                src = (obj.get("source") or "").strip()
                claim = f"{obj.get('title','')} {obj.get('detail','')} {obj.get('text','')}".strip()
                if not src:
                    obj["evidence"] = "inferred"
                    stats["no source"] += 1
                    changed = True
                    return
                status, body = body_for(src)
                if status == UNREACHABLE:
                    stats["unreachable, left alone"] += 1
                    return
                if status >= 400:
                    obj["evidence"] = "inferred"
                    obj["source_note"] = f"Source returned HTTP {status}."
                    obj["source"] = ""
                    stats["dead source"] += 1
                    changed = True
                    return
                ok, terms, hits = supports(body, claim)
                if ok:
                    stats["kept verified"] += 1
                    return
                obj["evidence"] = "inferred"
                obj["source_note"] = "Cited page does not contain this claim's key terms."
                obj["source"] = ""
                stats["demoted, page does not support"] += 1
                changed = True
                report.append(
                    f"- **{g.get('provider')} / {where}** demoted\n"
                    f"  - claim: {claim[:150]}\n"
                    f"  - cited: {src}\n"
                    f"  - looked for: {', '.join(terms[:5])} | found: {', '.join(hits) or 'none'}"
                )

            for f in ("time_to_dev", "time_to_production", "cost"):
                if isinstance(g.get(f), dict):
                    check(g[f], f)
            for f in ("scopes", "review", "gotchas", "blockers"):
                for i, c in enumerate(g.get(f) or []):
                    check(c, f"{f}[{i}]")
            for s in g.get("steps") or []:
                check(s, f"step {s.get('n')}")

            if changed and not args.dry_run:
                path.write_text(json.dumps(g, indent=2), encoding="utf-8")

    print("\nattribution pass")
    for k, v in stats.most_common():
        print(f"  {v:4d}  {k}")

    out = ROOT / "ATTRIBUTION.md"
    lines = [
        "# Attribution pass",
        "",
        "Every claim labelled `verified` was checked against the page it cites. "
        "A claim keeps the label only if the cited page actually contains its "
        "distinctive terms. Anything else is demoted to `inferred` and the dud "
        "citation is removed.",
        "",
        "| Outcome | Count |",
        "|---|---|",
    ]
    for k, v in stats.most_common():
        lines.append(f"| {k} | {v} |")
    lines += [
        "",
        "Pages that could not be reached are left untouched. Unreachable is not "
        "the same as unsupported.",
        "",
        "## Demoted",
        "",
    ]
    lines += report or ["Nothing demoted."]
    if not args.dry_run:
        out.write_text("\n".join(lines), encoding="utf-8")
        print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
