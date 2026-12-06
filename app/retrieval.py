"""
Finding and reading the provider's documentation ourselves.

Why this exists rather than using hosted search grounding: Gemini's
`google_search` tool returns HTTP 429 on the free tier. The model answers fine
without it, so the quota is on grounding specifically, not on the model.

Falling back to an ungrounded model was not an option. A model writing a setup
guide from memory produces confident, fluent, unsourced text, which is the exact
failure this product exists to prevent. So retrieval is done here instead, in
three steps:

  1. Ask the model where the documentation probably lives. It is good at this
     and the answer costs nothing, but a URL it produces is a guess.
  2. Fetch those URLs. Whatever returns 200 is now a real page we have read.
  3. Hand the model the actual page text, with URLs attached, and tell it to
     write the guide citing only what it was given.

The result is better provenance than hosted grounding would have given us,
because every citation is a page this server fetched and can fetch again.
A claim can only be marked verified if its source is in the fetched set;
anything else is forced down. That check lives in agent.py.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
from urllib.parse import urlparse

import httpx

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

MAX_PAGES = 8
MAX_CHARS_PER_PAGE = 14000
FETCH_TIMEOUT = 20

# Patterns that developer documentation tends to live behind. Used to rank
# candidates, not to filter them out, because plenty of providers ignore all
# convention entirely.
DOC_HINTS = ("developer", "docs", "api", "oauth", "auth", "platform", "build")


def looks_like_docs(url: str) -> bool:
    u = url.lower()
    return any(h in u for h in DOC_HINTS)


def strip_html(html: str) -> str:
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<nav.*?</nav>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<footer.*?</footer>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"&nbsp;?", " ", t)
    t = re.sub(r"&amp;?", "&", t)
    t = re.sub(r"&lt;?", "<", t)
    t = re.sub(r"&gt;?", ">", t)
    t = re.sub(r"&quot;?", '"', t)
    t = re.sub(r"&#39;?", "'", t)
    return re.sub(r"\s+", " ", t).strip()


def valid(url: str) -> bool:
    try:
        p = urlparse(url)
    except ValueError:
        return False
    if p.scheme not in ("http", "https") or not p.netloc:
        return False
    host = p.netloc.split(":")[0].lower()
    if host in ("localhost", "127.0.0.1") or host.endswith((".local", ".example.com")):
        return False
    if "..." in url or "<" in url or "YOUR_" in url.upper():
        return False
    return True


async def fetch_one(client: httpx.AsyncClient, url: str) -> tuple[str, str, int, str]:
    """Return (url, text, status, html). Text is empty unless the fetch succeeded."""
    try:
        r = await client.get(url)
    except Exception:
        return url, "", -1, ""      # could not reach, not the same as a 404
    if r.status_code != 200:
        return url, "", r.status_code, ""
    ctype = (r.headers.get("content-type") or "").lower()
    if "html" not in ctype and "text" not in ctype:
        return url, "", r.status_code, ""
    # Report the URL we ACTUALLY landed on, not the one we asked for.
    final = str(r.url)
    return final, strip_html(r.text)[:MAX_CHARS_PER_PAGE], 200, r.text[:400000]


async def fetch_all(urls: list[str], budget: int | None = None) -> list[dict]:
    """Fetch candidates concurrently, keep the ones that actually resolved."""
    budget = budget or MAX_PAGES
    urls = [u for u in dict.fromkeys(urls) if valid(u)][: budget * 4]
    if not urls:
        return []
    async with httpx.AsyncClient(
        timeout=FETCH_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": UA},
    ) as client:
        results = await asyncio.gather(*(fetch_one(client, u) for u in urls))

    # Dedupe AFTER the fetch, on the resolved URL and on content.
    #
    # developers.x, developer.x, docs.x and x/docs frequently all redirect to
    # one page. Deduping on the requested string meant the same document
    # occupied four of eight slots and the guide listed four "sources" that
    # were one document. Airtable came back with 2 real pages out of 8 slots
    # that way.
    pages = []
    seen_url: set[str] = set()
    seen_body: set[str] = set()
    for url, text, status, raw in results:
        if status != 200 or len(text) <= 500:
            continue
        key = url.rstrip("/").lower()
        body = hashlib.sha1(text[:6000].encode("utf-8", "ignore")).hexdigest()
        if key in seen_url or body in seen_body:
            continue
        seen_url.add(key)
        seen_body.add(body)
        pages.append({"url": url, "text": text, "status": status, "html": raw})
    # Doc-looking URLs first, then longest, so the budget goes to real content.
    pages.sort(key=lambda p: (not looks_like_docs(p["url"]), -len(p["text"])))
    return pages[:budget]


def llms_txt_candidates(proposed: list[str]) -> list[str]:
    """Modern docs platforms publish /llms.txt, a plain-text index of the site.

    Worth probing because the sites that hide their content behind JavaScript,
    which defeats a plain fetch, are disproportionately the ones that ship it.
    """
    out: list[str] = []
    for u in proposed[:6]:
        try:
            p = urlparse(u)
        except ValueError:
            continue
        if p.scheme and p.netloc:
            root = f"{p.scheme}://{p.netloc}"
            for path in ("/llms.txt", "/llms-full.txt"):
                if root + path not in out:
                    out.append(root + path)
    return out


async def discover(app_query: str, proposed: list[str]) -> list[dict]:
    """Two rounds. Proposed URLs plus conventional roots, then a hop onward."""
    roots = guess_roots(app_query, proposed)
    first = await fetch_all(list(proposed) + roots + llms_txt_candidates(proposed + roots))
    if len(first) >= MAX_PAGES:
        return first
    seen = {p["url"] for p in first}
    nxt: list[str] = []
    for p in first:
        for u in links_from(p):
            if u not in seen:
                nxt.append(u)
                seen.add(u)
    if not nxt:
        return first
    second = await fetch_all(nxt, budget=MAX_PAGES - len(first))
    return (first + second)[:MAX_PAGES]


# Conventional homes for developer documentation. Tried alongside whatever the
# model proposes, because the model's guesses skew to deep pages that have moved,
# while these roots tend to survive reorganisations and link onward to the rest.
ROOT_PATTERNS = (
    "https://developers.{d}",
    "https://developer.{d}",
    "https://docs.{d}",
    "https://{d}/docs",
    "https://{d}/developers",
    "https://api.{d}",
)


def guess_roots(app_query: str, proposed: list[str]) -> list[str]:
    """Build conventional doc roots from whatever domains we have in hand."""
    domains: list[str] = []
    for u in proposed:
        try:
            host = urlparse(u).netloc.split(":")[0].lower()
        except ValueError:
            continue
        host = host.removeprefix("www.")
        for pre in ("developers.", "developer.", "docs.", "api."):
            host = host.removeprefix(pre)
        if host and host not in domains:
            domains.append(host)

    # If the query itself looks like a domain or a one-word brand, try that too.
    q = app_query.strip().lower()
    if "." in q and " " not in q:
        d = q.removeprefix("https://").removeprefix("http://").split("/")[0].removeprefix("www.")
        if d not in domains:
            domains.append(d)
    elif q and " " not in q and q.isalnum():
        for tld in (".com", ".io", ".dev"):
            cand = q + tld
            if cand not in domains:
                domains.append(cand)

    out: list[str] = []
    for d in domains[:3]:
        for pat in ROOT_PATTERNS:
            out.append(pat.format(d=d))
    return out


def links_from(page: dict, limit: int = 6) -> list[str]:
    """Doc links found on a page we already fetched. Cheap second hop."""
    raw = page.get("html") or ""
    base = page.get("url", "")
    try:
        host = urlparse(base).netloc
    except ValueError:
        return []
    found: list[str] = []
    for m in re.finditer(r'href="([^"#?]+)"', raw):
        href = m.group(1)
        if href.startswith("/"):
            href = f"https://{host}{href}"
        if not href.startswith("http"):
            continue
        if urlparse(href).netloc != host:
            continue
        low = href.lower()
        if any(k in low for k in ("oauth", "auth", "scope", "permission", "review",
                                  "verif", "publish", "app", "token")):
            if href not in found:
                found.append(href)
        if len(found) >= limit:
            break
    return found


def as_context(pages: list[dict]) -> str:
    """Format fetched pages for the prompt, with URLs attached to their text."""
    if not pages:
        return "(no pages could be fetched)"
    out = []
    for i, p in enumerate(pages, 1):
        out.append(f"--- SOURCE {i} ---\nURL: {p['url']}\n\n{p['text']}\n")
    return "\n".join(out)
