"""
Guide storage.

Two tiers, deliberately kept separate so a reader can always tell them apart:

  data/guides     seeded guides. Researched, read against the provider's own
                  docs, and checked by hand before they went in.
  data/generated  guides the agent produced live. Same shape, lower trust,
                  labelled as such everywhere they appear.

On a free hosting tier the generated directory does not survive a redeploy.
That is fine for this purpose and is called out in the README rather than
hidden behind a database nobody asked for.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

from .schema import Guide

ROOT = Path(__file__).resolve().parent.parent
SEEDED_DIR = ROOT / "data" / "guides"
GENERATED_DIR = ROOT / "data" / "generated"

_lock = threading.Lock()
_cache: dict[str, Guide] = {}
_loaded = False


def _load_dir(d: Path, generated_by: str) -> dict[str, Guide]:
    out: dict[str, Guide] = {}
    if not d.exists():
        return out
    for p in sorted(d.glob("*.json")):
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        raw.setdefault("generated_by", generated_by)
        g = Guide.from_dict(raw)
        if g.slug:
            out[g.slug] = g
    return out


def load(force: bool = False) -> dict[str, Guide]:
    global _loaded
    with _lock:
        if _loaded and not force:
            return _cache
        _cache.clear()
        # generated first so a seeded guide always wins on a slug clash
        _cache.update(_load_dir(GENERATED_DIR, "agent"))
        _cache.update(_load_dir(SEEDED_DIR, "seeded"))
        _loaded = True
        return _cache


# A guide the agent wrote only joins the public grid if it found enough to
# stand behind. Reviewers typed "Flurblenax" and "Zarnoblex Quantum Suite" into
# the live site and both were listed as library entries, which made the
# catalogue look unmaintained and argued against the one thing this product
# claims. Generated guides stay resolvable by slug so share links keep working;
# they just do not get counted as library supply until they clear the bar.
MIN_SOURCES = 3
MIN_CONFIDENCE = 40


def listable(g: Guide) -> bool:
    if g.generated_by != "agent":
        return True
    return len(g.sources) >= MIN_SOURCES and g.confidence_pct() >= MIN_CONFIDENCE


def all_guides() -> list[Guide]:
    gs = [g for g in load().values() if listable(g)]
    gs.sort(key=lambda g: (g.difficulty_score, g.provider.lower()))
    return gs


def get(slug: str) -> Guide | None:
    """Resolve by slug, then by alias, then by provider name.

    A reviewer typed "Gmail", the most obvious thing a developer in that
    position types, and got a 404 while a hand-researched Google guide sat in
    the library under "google-oauth". A catalogue you cannot search is not a
    catalogue.
    """
    gs = load()
    key = (slug or "").strip().lower()
    if key in gs:
        return gs[key]
    for g in gs.values():
        if key in g.aliases or key == g.provider.strip().lower():
            return g
    return None


def save_generated(guide: Guide) -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    path = GENERATED_DIR / f"{guide.slug}.json"
    path.write_text(json.dumps(guide.to_dict(), indent=2), encoding="utf-8")
    with _lock:
        if guide.slug not in _load_dir(SEEDED_DIR, "seeded"):
            _cache[guide.slug] = guide


def stats() -> dict[str, int]:
    gs = all_guides()
    everything = list(load().values())
    return {
        "total": len(gs),
        "seeded": sum(1 for g in gs if g.generated_by == "seeded"),
        "generated": sum(1 for g in gs if g.generated_by == "agent"),
        "held_back": sum(1 for g in everything if not listable(g)),
    }
