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


# Generation is the only expensive endpoint and it is open to the internet,
# so one visitor should not be able to drain the day's quota on their own.
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_HOUR", "6"))
_hits: dict[str, list[float]] = {}


def _rate_limited(request: Request) -> bool:
    who = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    who = who or (request.client.host if request.client else "unknown")
    now = time.time()
    recent = [t for t in _hits.get(who, []) if now - t < 3600]
    if len(recent) >= RATE_LIMIT:
        _hits[who] = recent
        return True
    recent.append(now)
    _hits[who] = recent
    if len(_hits) > 5000:          # keep the dict from growing without bound
        for k in [k for k, v in _hits.items() if not v or now - v[-1] > 3600]:
            _hits.pop(k, None)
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
            }
        )
    return {"guides": rows, "stats": library.stats()}


@app.get("/api/guides/{slug}")
def get_guide(slug: str) -> dict:
    g = library.get(slug)
    if not g:
        raise HTTPException(status_code=404, detail="No guide with that id.")
    return g.to_dict()


@app.post("/api/generate")
async def generate(req: GenerateRequest, request: Request) -> JSONResponse:
    query = req.app.strip()
    if _rate_limited(request):
        raise HTTPException(
            status_code=429,
            detail=f"That is {RATE_LIMIT} generations in an hour from this address. "
                   f"The library below still works. Try again shortly.",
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
