#!/usr/bin/env python3
"""Stamp today's date on guides whose sources were just re-fetched.

Supply health is the number this role is measured on, so a guide carries how
long it has been since anyone checked it. Run this after verify.py.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

GUIDES = Path(__file__).resolve().parent.parent / "data" / "guides"


def main() -> None:
    today = date.today().isoformat()
    for p in sorted(GUIDES.glob("*.json")):
        g = json.loads(p.read_text(encoding="utf-8"))
        g["last_checked"] = today
        p.write_text(json.dumps(g, indent=2), encoding="utf-8")
        print(f"  {g.get('slug','?'):14s} last_checked = {today}")


if __name__ == "__main__":
    main()
