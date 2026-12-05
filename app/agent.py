"""
The research agent.

Given an app name or website, it goes and reads the provider's own developer
documentation and produces a setup guide in the shape defined in schema.py.

Two things are deliberate here.

1. The agent is told to search before it answers, and to cite. It runs with
   Google Search grounding enabled, so the claims it makes can be traced.

2. The prompt forces an evidence level on every claim and explicitly rewards
   saying "unverified". A model asked for a setup guide will happily invent a
   plausible one. A model asked to label what it could not confirm will usually
   tell you. The output is only useful because of that second instruction.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from datetime import datetime, timezone
from typing import Any

import httpx

from . import retrieval
from .schema import Guide


def _load_env() -> None:
    """Read .env into the environment if it exists.

    Deliberately not a dependency. Four lines of parsing is cheaper than
    another package, and the file format here is two keys.
    """
    env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(env):
        return
    try:
        with open(env, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))
    except OSError:
        pass


_load_env()

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
TIMEOUT_S = float(os.environ.get("AGENT_TIMEOUT_S", "180"))


class AgentUnavailable(RuntimeError):
    """No API key configured. The library still works without one."""


class AgentFailed(RuntimeError):
    """The agent ran but did not come back with a usable guide."""


SYSTEM_BRIEF = """You research how a developer creates an OAuth application with a \
given provider and gets it approved for production use with real end users.

You are writing for a developer who is about to start, and who needs to know \
before they begin whether this is an afternoon of work or six weeks of waiting.

HOW TO WORK
1. Search for the provider's OFFICIAL developer documentation and read it. Not \
blog posts, not tutorials, not your own memory. The provider's own docs.
2. Find the actual console or portal URL where a developer starts.
3. Work out the real steps, in order, as someone would follow them.
4. Find out whether there is a review or verification process, what triggers it, \
what the provider asks for, and how long it takes.
5. Separate two very different timelines: how long to get a working app for \
development and testing, versus how long until external users can use it.

THE RULE THAT MATTERS MOST
Every claim you make carries an evidence level:

  "verified"   - you read this in the provider's own documentation during this \
search, and you give the URL in the source field.
  "inferred"   - you are reasoning from adjacent documentation or consistent \
third party reporting. The provider does not state it directly.
  "unverified" - you could not confirm it.

Do not round "inferred" up to "verified". Do not drop a useful fact just because \
it is unverified. A guide that says "approval usually takes 4 to 6 weeks \
(unverified, the provider publishes no SLA)" is far more useful than one that \
states a confident number with nothing behind it. Marking something unverified \
is the correct answer when you could not check it, and it is never penalised.

If the provider does not support OAuth at all, or you cannot find any developer \
programme, say so in the summary and return whatever you did establish.

OUTPUT
Return ONLY a single JSON object. No prose before or after, no markdown fence.
"""

JSON_SHAPE = """{
  "provider": "Human readable name, e.g. Slack",
  "slug": "lowercase-url-safe-id",
  "difficulty": "easy | moderate | hard | very hard",
  "summary": "2 to 3 sentences. What a developer is actually in for.",
  "time_to_dev": {"text": "e.g. about 20 minutes", "evidence": "verified|inferred|unverified", "source": "url"},
  "time_to_production": {"text": "e.g. 2 to 6 weeks including review", "evidence": "...", "source": "url"},
  "cost": {"text": "Any money involved, including third party security assessments. Say 'Free' if free.", "evidence": "...", "source": "url"},
  "where_to_start": "One sentence naming the exact portal and first screen.",
  "console_url": "https://...",
  "steps": [
    {"n": 1, "title": "Short imperative. Give 6 to 12 of these, in the order a developer actually does them", "detail": "What the developer actually does and what to watch for.", "evidence": "...", "source": "url", "console_url": "optional direct link"}
  ],
  "scopes": [{"text": "How scopes work here, and which ones trigger extra scrutiny.", "evidence": "...", "source": "url"}],
  "review": [{"text": "What the review is, what triggers it, what they ask for, how long.", "evidence": "...", "source": "url"}],
  "gotchas": [{"text": "Give 3 to 8 of these. The things that surprise people. Redirect URI rules, user caps, verification cliffs.", "evidence": "...", "source": "url"}],
  "blockers": [{"text": "What can stop you entirely, e.g. partner programme gating.", "evidence": "...", "source": "url"}],
  "agent_can_do": [{"text": "A step an automated agent could realistically complete or prepare.", "evidence": "inferred", "source": ""}],
  "you_must_do": [{"text": "A step that needs a human: legal entity, billing, a demo video, a signed agreement.", "evidence": "inferred", "source": ""}],
  "sources": ["every official url you actually opened"]
}"""


def api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def agent_available() -> bool:
    return bool(api_key())


async def generate_guide(app_query: str, model: str | None = None) -> Guide:
    """Research one provider and return a Guide. Raises on failure."""
    key = api_key()
    if not key:
        raise AgentUnavailable(
            "No GEMINI_API_KEY set. The guide library still works; live generation needs a key."
        )

    model = model or DEFAULT_MODEL

    # Step 1: ask where the docs probably are. Cheap, ungrounded, and a guess.
    candidates = await _propose_sources(app_query, model, key)

    # Step 2: actually fetch them. Whatever returns 200 is a page we have read.
    pages = await retrieval.discover(app_query, candidates)
    fetched = [p["url"] for p in pages]

    # Step 3: write the guide from the real text, citing only what we fetched.
    prompt = (
        f"{SYSTEM_BRIEF}\n\n"
        f"The app or provider to research: {app_query!r}\n\n"
        f"Below is the ACTUAL TEXT of pages fetched from the web just now, each with "
        f"its URL. These are the only sources you may cite. If a fact is not "
        f"supported by this text, you may still include it, but it must be marked "
        f"\"inferred\" or \"unverified\" with an empty source.\n\n"
        f"{retrieval.as_context(pages)}\n\n"
        f"Return JSON in exactly this shape:\n{JSON_SHAPE}"
    )

    data = await _call(model, key, prompt, max_tokens=8192)
    text = _extract_text(data)
    if not text:
        raise AgentFailed("Model returned no text.")

    raw = _parse_json(text)
    if raw is None:
        raise AgentFailed("Model did not return parseable JSON.")

    raw = _normalise(raw, app_query)
    guide = Guide.from_dict(raw)
    guide.generated_by = "agent"
    guide.generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    guide.model = model

    guide.sources = fetched
    _enforce_sources(guide, fetched)
    return guide


def _enforce_sources(guide: Guide, fetched: list[str]) -> None:
    """A claim may only be 'verified' if its source is a page we actually read.

    Without this the model will happily attach a plausible-looking URL it never
    opened, and the evidence label becomes decoration.
    """
    allowed = set(fetched)

    def fix(obj) -> None:
        if not getattr(obj, "text", "") and not getattr(obj, "title", ""):
            return
        src = (getattr(obj, "source", "") or "").strip()
        if obj.evidence == "verified" and src not in allowed:
            obj.evidence = "inferred" if src else "unverified"
            obj.source = src if src in allowed else ""

    for c in (guide.time_to_dev, guide.time_to_production, guide.cost):
        fix(c)
    for bucket in (guide.scopes, guide.review, guide.gotchas, guide.blockers,
                   guide.agent_can_do, guide.you_must_do):
        for c in bucket:
            fix(c)
    for s in guide.steps:
        fix(s)


# ---------------------------------------------------------------- helpers


async def _call(model: str, key: str, prompt: str, max_tokens: int = 2048) -> dict[str, Any]:
    """One model call, with backoff on the two transient failures that matter.

    503 means the model is busy and 429 means the per-minute quota is full.
    Both clear on their own within seconds, and failing a user's generation
    because of either would be a bad reason to lose a result.
    """
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens},
    }
    url = GEMINI_URL.format(model=model)
    delays = (0, 3, 9, 20)
    last = ""
    async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
        for wait in delays:
            if wait:
                await asyncio.sleep(wait)
            resp = await client.post(url, params={"key": key}, json=payload)
            if resp.status_code == 200:
                return resp.json()
            last = f"{resp.status_code}: {resp.text[:220]}"
            if resp.status_code not in (429, 503):
                break
    raise AgentFailed(f"Model call failed ({last})")


async def _propose_sources(app_query: str, model: str, key: str) -> list[str]:
    """Ask where the official docs live. These are guesses until we fetch them."""
    prompt = (
        f"List the most likely URLs of the OFFICIAL developer documentation for "
        f"setting up an OAuth application with {app_query!r}.\n\n"
        f"Include the developer console or app-creation page, the OAuth or "
        f"authentication guide, the scopes or permissions reference, and any page "
        f"about app review, verification or publishing.\n\n"
        f"Return ONLY a JSON array of 6 to 10 URL strings, most likely first. "
        f"No prose, no markdown fence."
    )
    try:
        data = await _call(model, key, prompt, max_tokens=900)
        text = _extract_text(data)
    except AgentFailed:
        return []
    urls = re.findall(r"https?://[^\s\"',\]]+", text or "")
    return [u.rstrip('.,);:"\'') for u in urls]


def _extract_text(data: dict[str, Any]) -> str:
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError):
        return ""
    return "".join(p.get("text", "") for p in parts if isinstance(p, dict))


def _grounding_urls(data: dict[str, Any]) -> list[str]:
    urls: list[str] = []
    try:
        chunks = data["candidates"][0]["groundingMetadata"]["groundingChunks"]
    except (KeyError, IndexError, TypeError):
        return urls
    for c in chunks or []:
        web = (c or {}).get("web") or {}
        u = web.get("uri") or ""
        if u and u not in urls:
            urls.append(u)
    return urls


def _parse_json(text: str) -> dict[str, Any] | None:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Last resort: the outermost {...}
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return None


def _normalise(raw: dict[str, Any], fallback_name: str) -> dict[str, Any]:
    """The model is mostly well behaved but not always. Make the shape safe."""
    raw.setdefault("provider", fallback_name.strip() or "Unknown provider")
    if not raw.get("slug"):
        raw["slug"] = slugify(raw["provider"])
    raw["slug"] = slugify(raw["slug"])

    for k in ("time_to_dev", "time_to_production", "cost"):
        v = raw.get(k)
        if isinstance(v, str):
            raw[k] = {"text": v, "evidence": "unverified", "source": ""}
        elif not isinstance(v, dict):
            raw[k] = {"text": "", "evidence": "unverified", "source": ""}

    for k in ("scopes", "review", "gotchas", "blockers", "agent_can_do", "you_must_do"):
        v = raw.get(k) or []
        if isinstance(v, str):
            v = [v]
        raw[k] = [
            {"text": x, "evidence": "unverified", "source": ""} if isinstance(x, str) else x
            for x in v
            if x
        ]

    steps = raw.get("steps") or []
    cleaned = []
    for i, s in enumerate(steps, start=1):
        if isinstance(s, str):
            s = {"title": s}
        if not isinstance(s, dict):
            continue
        s["n"] = int(s.get("n") or i)
        cleaned.append(s)
    raw["steps"] = cleaned
    return raw


def slugify(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (s or "").strip().lower())
    return re.sub(r"-+", "-", s).strip("-") or "provider"
