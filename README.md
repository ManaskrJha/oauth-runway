# OAuth Runway

**Know what it takes to launch an integration before you build it.**

A developer building an AI agent needs their users to connect an app. Before
that can ship, they usually need their own OAuth app with the provider, and
often an approval. Today they find that out by reading five doc sites, guessing,
and then discovering six weeks of review they had not budgeted for.

This gives them the answer before they start, and tells them which parts of the
answer to trust.

**Live:** https://oauth-runway-p5iy.onrender.com
**Repo:** https://github.com/ManaskrJha/oauth-runway

> Hosted on a free tier, so if it has been idle the first request takes around
> 20 seconds to wake. That is the hosting, not the build.

---

## The one decision that shaped everything

**Every factual claim in a guide carries an evidence level and, where one
exists, a source URL.**

| Level | Means |
|---|---|
| `tested` | Someone went and did it, in a real account, on a stated date. Outranks documentation |
| `verified` | Read in the provider's own documentation, source URL attached |
| `inferred` | Reasoned from adjacent documentation or consistent reporting. The provider does not state it directly |
| `unverified` | Could not be confirmed. Shown as a gap rather than quietly dropped or dressed up |

Every guide opens with the split: *"68% of this guide is backed by a source"*,
broken into those three.

The reason is simple. A model will write a fluent, confident, completely wrong
setup guide for an API that does not exist, and a developer cannot tell the
difference by reading it. An unlabelled guide is a liability dressed as a
product. The labels are the product; the rest is formatting.

It also forces an honest answer to the brief's actual question, *what can an
agent do for you and where do you take over*. Every guide splits exactly that.

## What happened when we actually did the setups

On 5 December 2026 we registered a GitHub OAuth App, a Notion OAuth connection
and a Notion API token connection in a live account, and wrote down every place
the screen disagreed with the documentation. **Eighteen claims in the library
now carry the `tested` label.** A sample:

- GitHub's form says **"Redirect URIs", plural, up to 10.** GitHub's own docs
  call it a single "Authorization callback URL".
- GitHub's **"Expire user access tokens" is off by default**, so tokens never
  expire unless you opt in. A real security decision behind an unchecked box.
- GitHub does **not generate the client secret for you.** The page tells you that
  you need one, and it does not exist until you create it.
- Notion's UI says **"connection"**; its docs say **"integration"**. Same object.
- Notion's **internal versus public model, which the docs describe, is gone.**
  The real choice is API token versus OAuth, and that choice silently decides
  whether you can ever list on the Marketplace.
- Notion's **development workspace cannot be changed later.** Stated once, in
  grey, with no warning styling.
- **Agent capabilities exist only on the API token type**, which is the one
  limited to a single workspace and barred from the Marketplace. If you are
  building an agent, that constraint picks your auth method for you.
- **Your own connections are invisible in Notion's page menu until you search.**
  The default list shows Marketplace suggestions, so it looks like yours was
  never created. We concluded exactly that, wrongly, before searching.

No amount of reading documentation produces that list.

## Live generation, and why it does its own retrieval

The obvious build is Gemini with its hosted `google_search` grounding. That tool
returns **HTTP 429 on the free tier**, while the same model answers fine without
it, so the quota is on grounding specifically.

Falling back to an ungrounded model was not an option. A model writing a setup
guide from memory produces confident, fluent, unsourced text, which is the exact
failure this product exists to prevent.

So retrieval is done here instead, in three steps:

1. **Ask the model where the documentation probably lives.** It is good at this,
   and a URL it produces is a guess.
2. **Fetch those URLs**, plus conventional roots (`developers.x`, `docs.x`,
   `x/docs`), then follow one hop of doc-shaped links from whatever resolved.
   Whatever returns 200 is now a page this server has read.
3. **Hand the model the actual page text** with URLs attached, and tell it to
   write the guide citing only what it was given.

Then `_enforce_sources` downgrades any claim whose source is not in the fetched
set. **The product cannot cite a page it did not open.**

The result is better provenance than hosted grounding would have given, because
every citation is a page this server fetched and can fetch again. Typical run:
8 pages fetched, 25 to 30 seconds, 74 to 92% source-backed.

## Scope, and why this slice

The brief describes a library of 100 guides plus live generation. This ships
**eight seeded guides and the live generation flow**, which is the smallest
thing that proves the idea.

The eight were chosen for contrast, not coverage:

| Provider | Dev app | Live for real users | Why it is here |
|---|---|---|---|
| GitHub | 5 to 10 min | Same day, no approval | The easy end of the range |
| Notion | 10 to 30 min | Same day unlisted | Approval is not the blocker, a human sharing pages is |
| Slack | 15 to 45 min | 10 workspaces and 20 MAU before you can submit, then up to 10 weeks | A chicken and egg wall most builders do not know exists |
| X | 15 to 30 min | Immediate | The gate is money, not review |
| Google | 30 to 60 min | Days, or 6 to 12 weeks for restricted Gmail | One console screen decides which of three worlds you are in |
| Meta | 15 to 45 min | Several weeks | Needs Business Verification with legal documents |
| Salesforce | 15 to 45 min | Own org same day, AppExchange months | Two completely different projects behind one name |
| LinkedIn | Under an hour | Often no self-serve path at all | The honest answer is sometimes "you cannot" |

A guide that says "every provider takes about a week" is worse than useless.
The spread between GitHub and LinkedIn **is** the information.

## Running it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add a Gemini API key for live generation
uvicorn app.main:app --reload
```

Open http://localhost:8000

The library works without an API key. Live generation needs one; get a free key
at https://aistudio.google.com/apikey. The header tells you which mode you are in.

### The tools

```bash
python3 tools/build_library.py data/research.json  # research prose -> guide JSON
python3 tools/attribute.py                         # does each cited page actually say this?
python3 tools/verify.py --sample 45                # sample check, writes VERIFICATION.md
python3 tools/fix_sources.py                       # repair or downgrade dead citations
python3 tools/apply_tested.py                      # fold in findings from real setup attempts
python3 tools/stamp_checked.py                     # record when sources were last re-fetched
```

## The worst defect in this project, and it was mine

An independent review found it, not me, and it went to the heart of the thing.

**One source URL had been stamped across an entire guide.** Google had 36 of 38
sourced claims pointing at a single support page. That page contains the word
"weeks" zero times, while the claim attached to it reads "6 to 12 weeks for
restricted Gmail". Slack had 32 of 35 citations on a quickstart page that
mentions neither workspaces nor review.

Every one of those was labelled `verified`.

A label that survives no checking is worse than no label, because it launders a
guess into a citation. The product's whole pitch is that the label tells you
whether to trust the line, and the labels did not hold.

**The fix is `tools/attribute.py`, and it is now part of the pipeline.** It
fetches every cited page and asks, per claim, whether that page actually
contains the claim's distinctive terms. If not, the claim is demoted out of
`verified` and the dud citation is stripped.

Run against the library:

| Outcome | Count |
|---|---|
| kept `verified` | 70 |
| demoted, cited page does not support the claim | **123** |
| unreachable, left untouched | 31 |
| dead source | 2 |

**64% of the verified claims did not survive.** Confidence fell everywhere:
Google 46% to 32%, Slack 77% to 56%, LinkedIn 78% to 51%. Those numbers are
worse and they are true, which is the trade this product exists to make.

The first version of the checker still missed the exact claim the reviewer had
named. "6 to 12 weeks for restricted Gmail" passed, because the cited page does
contain "restricted", "Gmail" and "Drive". It contains "weeks" zero times.

Term matching cannot check a number, and the number is the part a developer
plans around. So the checker now also requires that **every quantity a claim
asserts appears on the page it cites**. That one rule caught the headline claim
on the hardest guide, which is now `inferred` with no source, where it belongs.

Full output in [ATTRIBUTION.md](ATTRIBUTION.md).

Two things worth saying about what the pass does and does not prove. A `kept`
result means plausibly supported, not proven; "does this page support this
sentence" is not fully answerable by string matching and the tool is deliberately
conservative. And some demotions are negatives that cannot be verified by term
matching at all, such as "there is no approval step" cited to a page that simply
never mentions approval. Absence of evidence is `inferred`, and the tool is right
to say so even though the claim is correct.

## What the verification pass also found

This is the part worth reading, because every finding was a defect in my own
pipeline that I did not spot by eye.

**1. Placeholder URLs were being cited as sources.** Provider docs are full of
example redirect URIs. A naive URL scrape turned `http://127.0.0.1` and
`https://example.com/path` into citations. A claim sourced to `127.0.0.1` is
worse than an uncited one, because it looks checked. Fixed by filtering
placeholder hosts and any URL containing `...`, `<`, or `YOUR_`.

**2. A real dead citation.** The Salesforce security implementation guide was
cited at a versioned path that 404s. The document exists at a different URL.
Repaired, and the repair is recorded in `tools/fix_sources.py` rather than
silently applied.

**3. One genuinely dead endpoint**, on the X guide, correctly downgraded from
`verified` to `inferred` with a note saying why.

**4. The one that matters most: my checker was wrong about what "dead" means.**
The first version treated any failed request as a dead source and downgraded the
claim. It wiped out every verified claim on the Salesforce guide, taking it from
68% confidence to 37%. The cause was not a dead document. It was an SSL
certificate chain that does not resolve under this Python install, while `curl`
on the same machine fetches the file fine.

So an automated verifier that does not separate *"the server said 404"* from
*"I could not reach it"* will quietly destroy good data and report it as
diligence. The checker now distinguishes them and leaves unreachable sources
untouched, naming the host so a human can look.

Current run: 17 supported, 18 weak, 0 dead, 10 unreachable. Full output in
[VERIFICATION.md](VERIFICATION.md).

**On the 18 weak results.** Most are not wrong claims. They are documentation
sites that render their text in JavaScript, so fetching the HTML finds nothing.
That is itself a finding: a large share of provider documentation cannot be
checked by fetching a page, so any pipeline claiming to verify automatically is
overstating what it did. Those rows are triage for a human, not a verdict.

## Limitations

- **Eight guides, not 100.** The pipeline scales, the research time does not.
- **The agent is one model with search grounding.** No multi pass, no cross
  checking two sources against each other. A second agent arguing with the first
  would raise quality and roughly double the latency.
- **Generated guides are stored on disk and do not survive a redeploy on a free
  tier.** They persist and are shareable within a running instance, which is
  enough to demonstrate the flow. A database would fix it properly.
- **Free tier cold start.** First request after idle takes roughly 20 seconds.
- **`weak` is not graded.** It groups "the claim drifted from its source" with
  "the page is JavaScript rendered", which are very different problems.
- **Tested claims cover 2 providers of 8.** GitHub and Notion, which are the two
  easiest on the list. The six where setup is genuinely hard have none, because
  reaching the wall on Google or Meta costs real time and a legal entity.
- **No path from 8 guides to 100.** No per-guide cost, no batch runner, no
  prioritised app list, no quality bar for admitting a generated guide beyond a
  source count. For a product about supply, that is the honest gap.
- **Rate limited, not authenticated.** Six generations per IP per hour, so one
  visitor cannot drain the day's quota. There is no login.
- **The agent can read about a setup process. It cannot perform one.** Nothing
  here has actually created an OAuth app end to end, and the guides say so in
  the "you have to do yourself" section rather than implying otherwise.
- **Provider documentation changes.** A guide is a snapshot. `verify.py` exists
  because of that, and in a real version it would run on a schedule and flag
  drift rather than waiting for someone to notice.

## If this were the real thing

The next three things, in order:

1. **Run the verifier on a schedule** and show a staleness age on every guide.
   Supply health is not a one time check, it is a monitored number.
2. **Make a `weak` result route to a human queue** with the specific sentence
   to check, so correcting a guide takes two minutes rather than a re-read.
3. **Let the agent attempt the setup** in a sandbox for providers where that is
   possible, and record what actually happened rather than what the docs claim.
   The gap between those two is the most valuable thing this product could own.

---
