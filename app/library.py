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


def all_guides() -> list[Guide]:
    gs = list(load().values())
    gs.sort(key=lambda g: (g.difficulty_score, g.provider.lower()))
    return gs


def get(slug: str) -> Guide | None:
    return load().get(slug)


def save_generated(guide: Guide) -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    path = GENERATED_DIR / f"{guide.slug}.json"
    path.write_text(json.dumps(guide.to_dict(), indent=2), encoding="utf-8")
    with _lock:
        if guide.slug not in _load_dir(SEEDED_DIR, "seeded"):
            _cache[guide.slug] = guide


def stats() -> dict[str, int]:
    gs = all_guides()
    return {
        "total": len(gs),
        "seeded": sum(1 for g in gs if g.generated_by == "seeded"),
        "generated": sum(1 for g in gs if g.generated_by == "agent"),
    }
