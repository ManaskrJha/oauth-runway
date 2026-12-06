"""
OAuth Runway - API and static host.

Endpoints:
  GET  /                    the app
  GET  /g/{slug}            a shareable guide page (same SPA, deep linked)
  GET  /api/health          liveness and whether live generation is configured
  GET  /api/guides          the library, summary rows
  GET  /api/guides/{slug}   one full guide
  POST /api/generate        research a new provider live and return a guide
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import agent, library
from .schema import Guide

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

app = FastAPI(title="OAuth Runway", version="1.0.0", docs_url="/api/docs")


class GenerateRequest(BaseModel):
    app: str = Field(min_length=1, max_length=200)


# Generation is the only expensive endpoint and it is open to the internet, so
# the service should not be able to drain the day's model quota.
#
# Deliberately ONE GLOBAL BUCKET rather than per-IP. Behind Render's proxy the
# x-forwarded-for chain is not a reliable identity: a reviewer hit 429 on their
# first ever request because earlier traffic shared an egress address, while
# anyone who wanted to abuse it could just vary the header. Per-IP limiting here
# blocked the people it should serve and stopped nobody it should stop.
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_HOUR", "40"))
_calls: list[float] = []


def _rate_limited() -> bool:
    now = time.time()
    _calls[:] = [t for t in _calls if now - t < 3600]
    if len(_calls) >= RATE_LIMIT:
        return True
    _calls.append(now)
    return False


@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "live_generation": agent.agent_available(),
        "model": agent.DEFAULT_MODEL if agent.agent_available() else None,
        "library": library.stats(),
    }


@app.get("/api/guides")
def list_guides() -> dict:
    rows = []
    for g in library.all_guides():
        rows.append(
            {
                "provider": g.provider,
                "slug": g.slug,
                "difficulty": g.difficulty,
                "difficulty_score": g.difficulty_score,
                "summary": g.summary,
                "time_to_dev": g.time_to_dev.text,
                "time_to_production": g.time_to_production.text,
                "cost": g.cost.text,
                "generated_by": g.generated_by,
                "confidence_pct": g.confidence_pct(),
                "evidence_counts": g.evidence_counts(),
                "last_checked": g.last_checked,
                "days_since_check": g.days_since_check(),
                "freshness": g.freshness(),
                "blockers": [c.text for c in g.blockers[:1]],
            }
        )
    counts = {"current": 0, "recheck due": 0, "stale": 0, "unchecked": 0}
    for r in rows:
        counts[r["freshness"]] = counts.get(r["freshness"], 0) + 1
    return {"guides": rows, "stats": library.stats(), "health": counts}


@app.get("/api/guides/{slug}")
def get_guide(slug: str) -> dict:
    g = library.get(slug)
    if not g:
        raise HTTPException(status_code=404, detail="No guide with that id.")
    return g.to_dict()


@app.post("/api/generate")
async def generate(req: GenerateRequest, request: Request) -> JSONResponse:
    query = req.app.strip()
    if _rate_limited():
        raise HTTPException(
            status_code=429,
            detail=f"This demo is capped at {RATE_LIMIT} generations an hour across all "
                   f"visitors, to protect a free-tier API quota. The library still works. "
                   f"Try again shortly.",
        )
    if not query:
        raise HTTPException(status_code=400, detail="Tell me which app to research.")

    # If it is already in the library, hand that back instead of burning a call.
    existing = library.get(agent.slugify(query))
    if existing:
        return JSONResponse({"guide": existing.to_dict(), "cached": True})

    try:
        guide: Guide = await agent.generate_guide(query)
    except agent.AgentUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except agent.AgentFailed as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:  # network, timeout, anything else
        raise HTTPException(
            status_code=502, detail=f"The agent could not finish: {type(e).__name__}"
        ) from e

    library.save_generated(guide)
    return JSONResponse({"guide": guide.to_dict(), "cached": False})


# ---- static, mounted last so the API routes above win -------------------

@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/g/{slug}")
def shared(slug: str) -> FileResponse:
    # The SPA reads the slug off the path and fetches the guide itself.
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        reload=bool(os.environ.get("DEV")),
    )
