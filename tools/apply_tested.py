#!/usr/bin/env python3
"""
Add the findings from real setup attempts to the guides.

On 5 December 2026 we registered a GitHub OAuth App, a Notion OAuth connection
and a Notion API token connection in a live account, and wrote down every place
the screens disagreed with the documentation. Sixteen of them did.

Those claims get the `tested` evidence level, which outranks `verified`.
Documentation is what the provider says. A setup attempt is what the provider
does. When they disagree, the attempt wins, and the guide should say which it
is relying on.

Run:  python3 tools/apply_tested.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ROOT / "data" / "guides"

DATE = "2026-12-05"

FINDINGS: dict[str, dict[str, list[str]]] = {
    "github": {
        "gotchas": [
            "The form says 'Redirect URIs', plural, and accepts up to 10. GitHub's own documentation calls it a single 'Authorization callback URL'. A developer following the docs will look for a field that is no longer named that.",
            "There is an 'Allow wildcard matching' option the documentation does not surface, which sends tokens to all subdomains and additional paths. GitHub attaches its own warning to it. Leave it off unless you control every possible match.",
            "'Expire user access tokens' is OFF by default, which means your tokens never expire. Turning it on is what gives you refresh tokens. This is a real security decision sitting behind an unchecked box most people scroll past.",
            "An 'Enable Device Flow' toggle exists on the creation form for logging in on devices without a browser.",
            "The client secret is NOT generated for you. The app page tells you that you need one to authenticate, and it does not exist until you explicitly create it.",
        ],
        "review": [
            "Registration is instant. No review, no approval, no waiting, confirmed by creating one.",
            "A GitHub Marketplace listing is a separate path with its own requirements, offered on the app page after creation. 'No approval needed' is true for building and using the app, not for being discoverable in the Marketplace.",
        ],
    },
    "notion": {
        "gotchas": [
            "The product UI says 'connection'. Notion's developer documentation says 'integration'. Same object, two words, and nothing on either surface tells you they are the same thing.",
            "The internal versus public integration model described in the docs no longer exists. The real choice is Authentication method: API token or OAuth.",
            "That auth choice silently decides Marketplace eligibility. API token is limited to one workspace and is NOT Marketplace-eligible. OAuth supports multiple workspaces and is.",
            "The development workspace cannot be changed after creation. This is stated once, in grey text, under the dropdown, with no warning styling.",
            "Redirect URIs must be HTTPS, with no URL fragments, no relative paths, no wildcards and no public IP addresses. A localhost or 127.0.0.1 callback will be rejected.",
            "The client secret is generated for you automatically, which is the opposite of GitHub's behaviour. The full authorization URL is also pre-built for you.",
            "Reading user email addresses is its own separate capability tier, distinct from reading basic profiles. Worth knowing before a privacy review asks about it.",
            "Agent capabilities, which let a connection invoke and edit Notion agents, exist ONLY on the API token type. That is the type limited to a single workspace and barred from the Marketplace. If you are building an agent, that constraint decides your auth method for you.",
            "Your own connections do not appear in a page's Connections menu by default. The list shows Marketplace suggestions, and you have to type in the search box before your own connection appears. It is easy to conclude it was never created.",
            "Connections is two levels deep in the page menu: the three dots, then More, then Connections.",
            "A banner on the Developer connections page warns that OAuth connections only appear in their development workspace, and to switch workspaces if you cannot find one.",
        ],
    },
}


def main() -> None:
    total = 0
    for slug, buckets in FINDINGS.items():
        path = GUIDES / f"{slug}.json"
        if not path.exists():
            print(f"  skip {slug}, no guide")
            continue
        g = json.loads(path.read_text(encoding="utf-8"))
        for bucket, texts in buckets.items():
            existing = g.get(bucket) or []
            tested = [
                {"text": t, "evidence": "tested", "source": "", "tested_on": DATE}
                for t in texts
            ]
            # Tested claims go first. They are what a reader should see.
            g[bucket] = tested + existing
            total += len(tested)
        g["tested_on"] = DATE
        path.write_text(json.dumps(g, indent=2), encoding="utf-8")
        print(f"  {slug:10s} +{sum(len(v) for v in buckets.values())} tested claims")
    print(f"\n{total} findings from real setup attempts, {DATE}")


if __name__ == "__main__":
    main()
