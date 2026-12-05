#!/usr/bin/env python3
"""
Turn the raw provider research into seeded guide JSON.

The research came back as prose per provider. This splits it into the claim
shape the app expects and, critically, reads the VERIFIED / INFERRED markers
the researcher left inline so the evidence level on each claim is carried
through rather than invented here.

Run:  python3 tools/build_library.py <research.json>
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "guides"

URL_RE = re.compile(r"https?://[^\s,;)\]\"'<>]+")

# Caught by the verification pass, not by me. Provider docs are full of example
# redirect URIs and placeholder hosts, and a naive URL scrape turns them into
# citations. A guide whose source is http://127.0.0.1 is worse than one with no
# source at all, because it looks cited.
PLACEHOLDER_HOSTS = {
    "127.0.0.1",
    "localhost",
    "example.com",
    "www.example.com",
    "example.org",
    "yourapp.com",
    "your-app.com",
    "myapp.com",
    "redirect.example.com",
}


def usable_url(u: str) -> bool:
    u = u.rstrip(".,);:")
    if not u.startswith(("http://", "https://")):
        return False
    # Literal placeholders left in the docs: client_id=..., <your-app>, YOUR_KEY
    if "..." in u or "<" in u or "YOUR_" in u.upper():
        return False
    host = u.split("//", 1)[1].split("/", 1)[0].split(":", 1)[0].lower()
    if host in PLACEHOLDER_HOSTS:
        return False
    if host.endswith((".example.com", ".example.org", ".local")):
        return False
    if host.startswith("192.168.") or host.startswith("10."):
        return False
    # A bare host with no path is rarely the page that supports a specific claim.
    path = u.split("//", 1)[1][len(host) :].lstrip(":0123456789")
    if path.strip("/") == "" and "docs" not in host and "developer" not in host:
        return False
    return True


def find_urls(text: str) -> list[str]:
    out: list[str] = []
    for m in URL_RE.finditer(text or ""):
        u = m.group(0).rstrip(".,);:")
        if usable_url(u) and u not in out:
            out.append(u)
    return out

# Who does what. Derived by hand per provider rather than guessed by a parser,
# because this is the product judgement the guide is actually for.
SPLIT = {
    "google-oauth": {
        "agent": [
            "Work out which of your scopes are non-sensitive, sensitive or restricted, which decides your whole approval path.",
            "Draft the per-scope justification explaining why a narrower scope will not work.",
            "Check your privacy policy actually discloses how Google user data is accessed, used, stored and shared.",
            "List every domain that has to appear under Authorized domains.",
        ],
        "human": [
            "Verify domain ownership in Google Search Console with an account that has owner permission.",
            "Record the unlisted demo video showing the consent flow with the client ID visible and each scope in use.",
            "Pay for and sit through the CASA security assessment if you need restricted scopes from a server.",
            "Re-verify every 12 months or lose the restricted scopes.",
        ],
    },
    "github": {
        "agent": [
            "Decide between an OAuth App and a GitHub App, which is the only real decision here.",
            "Work out the minimum permission set and draft the app description.",
            "Generate the callback URLs and wire up the flow.",
        ],
        "human": [
            "Create the app under the right account or organisation.",
            "Store the client secret and private key somewhere that is not the repo.",
        ],
    },
    "slack": {
        "agent": [
            "Pick the minimum bot and user scopes and explain each one.",
            "Draft the app manifest.",
            "Check your app is not in one of the banned Marketplace categories before you invest in a listing.",
        ],
        "human": [
            "Get the app installed in 10 active workspaces with 20 monthly active users before you can even submit to the Marketplace.",
            "Sit through a security review that can run ten weeks.",
            "Decide to ship unlisted first, which is the answer for almost everyone.",
        ],
    },
    "notion": {
        "agent": [
            "Choose between an internal and a public integration and explain the tradeoff.",
            "Set capabilities to the minimum the product needs.",
            "Draft the integration listing copy.",
        ],
        "human": [
            "Share the specific pages or databases with the integration. Nothing works until a human does this.",
            "Submit for a Marketplace listing if you want distribution.",
        ],
    },
    "meta-facebook": {
        "agent": [
            "Map which permissions need Advanced Access and which are available by default.",
            "Draft the use-case description App Review asks for.",
            "Pre-check the common rejection reasons against your own app.",
        ],
        "human": [
            "Complete Business Verification with legal documents for a real registered entity.",
            "Record a screencast walking a reviewer through every permission in use.",
            "Appoint someone to hold the Meta Business account and respond to review feedback.",
        ],
    },
    "linkedin": {
        "agent": [
            "Establish which API products exist and which are partner gated, which is the only question that matters here.",
            "Draft the partner programme application.",
        ],
        "human": [
            "Own a verified LinkedIn Page for a real company. There is no individual path.",
            "Apply to the partner programme and wait on a decision you do not control.",
            "Accept that for several APIs there is no self-serve route at all.",
        ],
    },
    "salesforce": {
        "agent": [
            "Work out whether you need a Connected App for your own org or a packaged app for distribution. Completely different amounts of work.",
            "Choose the OAuth scopes and draft the configuration.",
            "Check the callback URL and refresh token policy settings.",
        ],
        "human": [
            "Get a Developer Edition org or access to the target org.",
            "Go through security review if you want an AppExchange listing, and pay for it.",
        ],
    },
    "x-twitter": {
        "agent": [
            "Work out which access tier your actual usage needs, which is a pricing question, not an approval one.",
            "Set up the OAuth 2.0 app and callback URLs.",
        ],
        "human": [
            "Put a card down. The constraint here is money, not review.",
            "Decide whether the endpoint limits at your tier make the product viable at all.",
        ],
    },
}

# The headline numbers and the one-paragraph summary are written by hand.
# A parser can split prose into claims. It cannot decide which number a
# developer actually needs to see first, and getting that wrong is the whole
# product. Each one is taken from the research, not invented here.
OVERRIDES = {
    "google-oauth": {
        "summary": "Getting a working OAuth client takes an hour. Getting it live for real users depends entirely on one screen: whether Google labels your scopes non-sensitive, sensitive or restricted. Non-sensitive is effectively no review. Restricted Gmail or Drive from a hosted server means a paid third-party security assessment and a wait measured in months.",
        "dev": "30 to 60 minutes",
        "prod": "Days if non-sensitive. 6 to 12 weeks for restricted Gmail or Drive",
        "cost": "Free unless you need restricted scopes, then a paid CASA assessment",
    },
    "github": {
        "summary": "The easiest provider on this list. No review, no approval, no waiting. The only real decision is OAuth App versus GitHub App, and GitHub App is almost always the right answer because permissions are finer grained and it can act on its own behalf.",
        "dev": "5 to 10 minutes",
        "prod": "Same day. There is no approval step",
        "cost": "Free",
    },
    "slack": {
        "summary": "Building and installing an app is a single sitting. Listing it on the Slack Marketplace is a different sport: since July 2026 you need 10 active workspaces and 20 monthly active users before you can even submit, then a security review that can run ten weeks. Ship unlisted first.",
        "dev": "15 to 45 minutes",
        "prod": "Unlisted, same day. Marketplace, 10 workspaces and 20 MAU first, then up to 10 weeks",
        "cost": "Free. No submission or listing fee",
    },
    "notion": {
        "summary": "Internal integrations are immediate. Public OAuth integrations are also self-serve and need no approval to go live unlisted. The thing that catches everyone is not approval, it is that a human has to explicitly share each page or database with the integration before anything works.",
        "dev": "10 to 30 minutes",
        "prod": "Same day unlisted. A Marketplace listing is a separate review",
        "cost": "Free",
    },
    "meta-facebook": {
        "summary": "You can build against your own account in under an hour. Letting anyone else use it needs Advanced Access, which needs App Review, which needs Business Verification with legal documents for a real registered company. Plan for rejection cycles rather than a single submission.",
        "dev": "15 to 45 minutes",
        "prod": "Several weeks, assuming Business Verification clears",
        "cost": "Free to submit",
    },
    "linkedin": {
        "summary": "The hardest one here, and not because the setup is difficult. Most useful LinkedIn APIs sit behind partner programmes you have to be accepted into. You need a verified company Page before you can create an app at all, and for several products there is no self-serve route at any price.",
        "dev": "Under an hour, if you already have a verified company Page",
        "prod": "Gated on partner programme acceptance. Often no self-serve path exists",
        "cost": "Free to apply. Acceptance is the constraint, not money",
    },
    "salesforce": {
        "summary": "For your own org, a Connected App is straightforward. For a product you distribute to other companies, you are in packaging and AppExchange security review, which is a different and much longer project. Decide which one you are doing before you start.",
        "dev": "15 to 45 minutes inside an org you control",
        "prod": "Own org, same day. AppExchange listing, months and a paid review",
        "cost": "Free for your own org. AppExchange security review is paid",
    },
    "x-twitter": {
        "summary": "Unusual on this list because the gate is money, not approval. Getting an app takes minutes and nobody reviews it. What stops you is the access tier: the free tier is near unusable for a real product, and the paid tiers are expensive relative to what you get.",
        "dev": "15 to 30 minutes",
        "prod": "Immediate. The constraint is which paid tier you can afford",
        "cost": "Free tier is barely usable. Real use starts at a paid tier",
    },
}

BASE_DIFFICULTY = {
    "google-oauth": "hard",
    "github": "easy",
    "slack": "moderate",
    "notion": "easy",
    "meta-facebook": "hard",
    "linkedin": "very hard",
    "salesforce": "hard",
    "x-twitter": "moderate",
}


def evidence_of(text: str) -> str:
    """Read the marker the researcher left. Default down, never up."""
    t = text.upper()
    if "VERIFIED" in t and "NOT VERIFIED" not in t and "UNVERIFIED" not in t:
        return "verified"
    if "INFERRED" in t:
        return "inferred"
    return "unverified"


def first_url(text: str, fallback: list[str]) -> str:
    us = find_urls(text)
    if us:
        return us[0]
    return fallback[0] if fallback else ""


def clean(text: str) -> str:
    """Strip the inline markers once we have read them into the evidence field."""
    t = text or ""
    # Whole parenthetical that exists only to carry the marker.
    t = re.sub(r"\(\s*(?:[^()]*\b(?:VERIFIED|INFERRED|UNVERIFIED)\b[^()]*)\)", "", t)
    # Bare marker plus whatever qualifier trails it up to the next sentence end.
    t = re.sub(r"\b(?:VERIFIED|INFERRED|UNVERIFIED)\b[^.;:]*[.;:]?", "", t)
    t = re.sub(r"\s+([.,;:])", r"\1", t)      # space before punctuation
    t = re.sub(r"([.,;:])\s*\1+", r"\1", t)   # doubled punctuation
    t = re.sub(r"\s{2,}", " ", t)
    t = t.strip(" .;:,-—").strip()
    return (t + ".") if t and not t.endswith((".", "!", "?")) else t


def split_items(text: str) -> list[str]:
    """Numbered or bulleted list, otherwise paragraphs."""
    if not text:
        return []
    parts = re.split(r"\n\s*(?:\d+\.\s+|[-•]\s+)", "\n" + text.strip())
    parts = [p.strip() for p in parts if p and p.strip()]
    if len(parts) <= 1:
        parts = [p.strip() for p in re.split(r"\n{2,}", text.strip()) if p.strip()]
    if len(parts) <= 1:
        parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip()) if len(s.strip()) > 40]
    return parts[:12]


def to_claims(text: str, sources: list[str]) -> list[dict]:
    out = []
    for item in split_items(text):
        body = clean(item)
        if len(body) < 25:
            continue
        out.append({"text": body, "evidence": evidence_of(item), "source": first_url(item, sources)})
    return out


def to_steps(text: str, sources: list[str]) -> list[dict]:
    out = []
    for i, item in enumerate(split_items(text), start=1):
        body = clean(item)
        if not body:
            continue
        # First sentence becomes the title, the rest the detail.
        m = re.match(r"(.{10,110}?[.:])\s+(.*)", body, re.S)
        title, detail = (m.group(1).rstrip(".:"), m.group(2).strip()) if m else (body[:110], "")
        out.append(
            {
                "n": i,
                "title": title,
                "detail": detail,
                "evidence": evidence_of(item),
                "source": first_url(item, sources),
                "console_url": first_url(item, []),
            }
        )
    return out


def build(p: dict) -> dict:
    slug = p.get("slug", "")
    srcs = find_urls(p.get("official_sources", ""))

    dev = p.get("time_to_dev_app", "")
    prod = p.get("time_to_production", "")
    cost = p.get("costs", "") or "No documented cost."

    def headline(text: str) -> str:
        """The number a developer wants, not the paragraph around it."""
        first = re.split(r"(?<=[.!?])\s", clean(text).strip())[0] if text else ""
        return first[:120]

    split = SPLIT.get(slug, {"agent": [], "human": []})
    ov = OVERRIDES.get(slug, {})

    return {
        "provider": p.get("provider", "").split(" (")[0],
        "slug": slug,
        "difficulty": BASE_DIFFICULTY.get(slug, "moderate"),
        "summary": ov.get("summary") or clean(p.get("difficulty", ""))[:300],
        "time_to_dev": {
            "text": ov.get("dev") or headline(dev),
            "evidence": evidence_of(dev),
            "source": first_url(dev, srcs),
        },
        "time_to_production": {
            "text": ov.get("prod") or headline(prod),
            "evidence": evidence_of(prod),
            "source": first_url(prod, srcs),
        },
        "cost": {
            "text": ov.get("cost") or headline(cost),
            "evidence": evidence_of(cost),
            "source": first_url(cost, srcs),
        },
        "where_to_start": clean(p.get("where_to_start", ""))[:400],
        "console_url": first_url(p.get("where_to_start", ""), srcs),
        "steps": to_steps(p.get("steps", ""), srcs),
        "scopes": to_claims(p.get("scopes_notes", ""), srcs),
        "review": to_claims(p.get("review_process", ""), srcs),
        "gotchas": to_claims(p.get("gotchas", ""), srcs),
        "blockers": to_claims(p.get("blockers", ""), srcs),
        "agent_can_do": [{"text": t, "evidence": "inferred", "source": ""} for t in split["agent"]],
        "you_must_do": [{"text": t, "evidence": "inferred", "source": ""} for t in split["human"]],
        "sources": srcs,
        "generated_by": "seeded",
    }


def main() -> None:
    src = Path(sys.argv[1])
    raw = json.loads(src.read_text(encoding="utf-8"))
    providers = raw.get("result", raw).get("providers", [])
    OUT.mkdir(parents=True, exist_ok=True)
    for p in providers:
        g = build(p)
        if not g["slug"]:
            continue
        (OUT / f"{g['slug']}.json").write_text(json.dumps(g, indent=2), encoding="utf-8")
        counts = {"verified": 0, "inferred": 0, "unverified": 0}
        for c in g["scopes"] + g["review"] + g["gotchas"] + g["blockers"] + g["steps"]:
            counts[c["evidence"]] += 1
        print(f"{g['slug']:16s} steps={len(g['steps']):2d}  claims={sum(counts.values()):2d}  {counts}")
    print(f"\nwrote {len(providers)} guides to {OUT}")


if __name__ == "__main__":
    main()
