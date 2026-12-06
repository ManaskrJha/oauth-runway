"""
Data model for an OAuth setup guide.

The design decision this file encodes: every factual claim in a guide carries
an evidence level and, where one exists, a source URL. A guide that says
"Google review takes 4-6 weeks" is useless unless the reader can tell whether
that came from Google's own documentation or from a model's guess.

Three evidence levels, and they are deliberately coarse:

  tested     - someone went and did it, in a real account, on a real date.
               Outranks documentation, because documentation drifts and a
               setup attempt does not.
  verified   - read today in the provider's own documentation, source URL given
  inferred   - reasoned from adjacent documentation or consistent third party
               reporting, but the provider does not state it directly
  unverified - the agent could not confirm this. Shown to the user as a gap,
               not hidden.

Anything the agent cannot place in one of those three does not go in the guide.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Any, Literal

Evidence = Literal["tested", "verified", "inferred", "unverified"]
Difficulty = Literal["easy", "moderate", "hard", "very hard"]

EVIDENCE_ORDER: dict[str, int] = {"tested": 0, "verified": 1, "inferred": 2, "unverified": 3}

DIFFICULTY_SCORE: dict[str, int] = {
    "easy": 1,
    "moderate": 2,
    "hard": 3,
    "very hard": 4,
}


@dataclass
class Claim:
    """A single factual statement with its evidence level attached."""

    text: str
    evidence: Evidence = "unverified"
    source: str = ""
    tested_on: str = ""      # date of the setup attempt, for tested claims

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any] | str) -> "Claim":
        if isinstance(d, str):
            return cls(text=d, evidence="unverified", source="")
        return cls(
            text=str(d.get("text", "")),
            evidence=_coerce_evidence(d.get("evidence")),
            source=str(d.get("source") or ""),
            tested_on=str(d.get("tested_on") or ""),
        )


@dataclass
class Step:
    """One numbered action a developer takes, in order."""

    n: int
    title: str
    detail: str = ""
    evidence: Evidence = "unverified"
    source: str = ""
    console_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Step":
        return cls(
            n=int(d.get("n", 0)),
            title=str(d.get("title", "")),
            detail=str(d.get("detail") or ""),
            evidence=_coerce_evidence(d.get("evidence")),
            source=str(d.get("source") or ""),
            console_url=str(d.get("console_url") or ""),
        )


@dataclass
class Guide:
    provider: str
    slug: str
    aliases: list[str] = field(default_factory=list)
    difficulty: Difficulty = "moderate"
    summary: str = ""

    # Headline numbers. These are what a developer actually wants first.
    time_to_dev: Claim = field(default_factory=lambda: Claim(""))
    time_to_production: Claim = field(default_factory=lambda: Claim(""))
    cost: Claim = field(default_factory=lambda: Claim("No cost to create the app."))

    where_to_start: str = ""
    console_url: str = ""

    steps: list[Step] = field(default_factory=list)
    scopes: list[Claim] = field(default_factory=list)
    review: list[Claim] = field(default_factory=list)
    gotchas: list[Claim] = field(default_factory=list)
    blockers: list[Claim] = field(default_factory=list)
    agent_can_do: list[Claim] = field(default_factory=list)
    you_must_do: list[Claim] = field(default_factory=list)

    sources: list[str] = field(default_factory=list)
    last_checked: str = ""         # ISO date the sources were last re-fetched
    tested_on: str = ""            # ISO date of any real setup attempt
    generated_by: str = "seeded"   # "seeded" or "agent"
    generated_at: str = ""
    model: str = ""

    # ---------- derived ----------

    @property
    def difficulty_score(self) -> int:
        return DIFFICULTY_SCORE.get(self.difficulty, 2)

    def all_claims(self) -> list[Claim]:
        out = [self.time_to_dev, self.time_to_production, self.cost]
        out += self.scopes + self.review + self.gotchas + self.blockers
        out += self.agent_can_do + self.you_must_do
        return [c for c in out if c and c.text]

    def evidence_counts(self) -> dict[str, int]:
        """How much of this guide is actually backed by a source.

        Shown at the top of every guide. A guide that is 20% verified is still
        useful, but the reader is told that before they act on it.
        """
        counts = {"tested": 0, "verified": 0, "inferred": 0, "unverified": 0}
        for c in self.all_claims():
            counts[c.evidence] = counts.get(c.evidence, 0) + 1
        for s in self.steps:
            counts[s.evidence] = counts.get(s.evidence, 0) + 1
        return counts

    def confidence_pct(self) -> int:
        counts = self.evidence_counts()
        total = sum(counts.values())
        if not total:
            return 0
        # tested and documented count full, inferred half, unverified nothing.
        backed = counts["tested"] + counts["verified"] + 0.5 * counts["inferred"]
        return round(100 * backed / total)

    def days_since_check(self) -> int | None:
        """How stale this guide is. Supply health is a monitored number, not a
        one-off check, so the age goes on the guide rather than in a report."""
        if not self.last_checked:
            return None
        try:
            then = date.fromisoformat(self.last_checked[:10])
        except ValueError:
            return None
        return (date.today() - then).days

    def freshness(self) -> str:
        d = self.days_since_check()
        if d is None:
            return "unchecked"
        if d <= 14:
            return "current"
        if d <= 45:
            return "recheck due"
        return "stale"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["difficulty_score"] = self.difficulty_score
        d["evidence_counts"] = self.evidence_counts()
        d["confidence_pct"] = self.confidence_pct()
        d["days_since_check"] = self.days_since_check()
        d["freshness"] = self.freshness()
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Guide":
        return cls(
            provider=str(d.get("provider", "")),
            slug=str(d.get("slug", "")),
            aliases=[str(a).lower() for a in (d.get("aliases") or [])],
            difficulty=_coerce_difficulty(d.get("difficulty")),
            summary=str(d.get("summary") or ""),
            time_to_dev=Claim.from_dict(d.get("time_to_dev") or {}),
            time_to_production=Claim.from_dict(d.get("time_to_production") or {}),
            cost=Claim.from_dict(d.get("cost") or {}),
            where_to_start=str(d.get("where_to_start") or ""),
            console_url=str(d.get("console_url") or ""),
            steps=[Step.from_dict(s) for s in (d.get("steps") or [])],
            scopes=[Claim.from_dict(c) for c in (d.get("scopes") or [])],
            review=[Claim.from_dict(c) for c in (d.get("review") or [])],
            gotchas=[Claim.from_dict(c) for c in (d.get("gotchas") or [])],
            blockers=[Claim.from_dict(c) for c in (d.get("blockers") or [])],
            agent_can_do=[Claim.from_dict(c) for c in (d.get("agent_can_do") or [])],
            you_must_do=[Claim.from_dict(c) for c in (d.get("you_must_do") or [])],
            sources=[str(s) for s in (d.get("sources") or [])],
            last_checked=str(d.get("last_checked") or ""),
            tested_on=str(d.get("tested_on") or ""),
            generated_by=str(d.get("generated_by") or "seeded"),
            generated_at=str(d.get("generated_at") or ""),
            model=str(d.get("model") or ""),
        )


def _coerce_evidence(v: Any) -> Evidence:
    s = str(v or "").strip().lower()
    return s if s in EVIDENCE_ORDER else "unverified"  # type: ignore[return-value]


def _coerce_difficulty(v: Any) -> Difficulty:
    s = str(v or "").strip().lower()
    return s if s in DIFFICULTY_SCORE else "moderate"  # type: ignore[return-value]
