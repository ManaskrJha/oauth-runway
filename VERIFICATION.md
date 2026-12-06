# Verification pass

Checked a random sample of **45** sourced claims out of **115** in the library, 
across **10** unique provider documentation URLs.

| Outcome | Count | What it means |
|---|---|---|
| supported | 28 | Source is live and contains the claim's distinctive terms. |
| weak | 3 | Source is live but the terms are not in the HTML. Either the claim drifted, or the page renders its text in JavaScript. Needs a human to read. |
| dead | 0 | Source returned 4xx or 5xx. The claim is now unsourced and gets downgraded from verified to inferred. |
| unreachable | 14 | Could not be checked from this machine (SSL chain, DNS or timeout). **Left untouched.** This is not evidence the source is gone. |

This is triage, not proof. A `supported` row means the source plausibly backs the claim, 
not that a human has read both. A `weak` row is more often a JavaScript rendered docs site 
than a wrong claim, which is itself a finding: a large share of provider documentation 
cannot be checked by fetching HTML, so any pipeline that claims to verify automatically 
is overstating what it did.

---

## unreachable (14)

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> REFRESH TOKENS DIE AFTER 30 DAYS IDLE once the control is on. 'Salesforce invalidates the idle refresh token after 30 days', idle TTL resets on each use, and you can pre-emptively refresh before day 30 to stay alive.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `refresh tokens die`, `after`, `days idle`, `salesforce`, `ttl`, `refresh` — found: `none`

**Salesforce · scopes** · labelled `verified` · HTTP -1

> FULL OFFICIAL SCOPE LIST, Basic (identity URL service), Api (logged-in user's account over the APIs), Web (use the access_token on the web, includes Visualforce), Full ('Allows access to all data accessible by the logged-in user'), Chatter (Connect REST API only), CustomApplications, RefreshToken (same as OfflineAccess), OpenID, Profile, Email, Address, Phone, OfflineAccess, CustomPermissions, Wav

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `full official scope`, `list`, `basic`, `url`, `api`, `apis` — found: `none`

**Salesforce · review** · labelled `verified` · HTTP -1

> TIMEFRAMES: Security Review Operations verifies the submission is complete = 1-2 weeks. Product Security tests your solution the first time = 3-4 weeks. Product Security tests a resubmission that shows progress = 2-3 weeks. A second place in the same guide says 'After we verify your submission, the review process takes up to 4 weeks.'.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `timeframes`, `security review operations`, `product security`, `after`, `weeks.`, `security` — found: `none`

**Salesforce · scopes** · labelled `verified` · HTTP -1

> WHICH ONES ATTRACT SCRUTINY: 'Full' is the one to avoid - the official description is literally 'access to all data accessible by the logged-in user', and enterprise admins routinely refuse it. That admins push back on Full is RefreshToken/OfflineAccess is the one that changes your operational burden, because it pulls you into the mandatory ISV refresh-token controls (rotation, 30-day idle TTL, IP

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `full`, `which ones attract`, `scrutiny`, `that`, `refreshtoken`, `offlineaccess` — found: `none`

**Salesforce · review** · labelled `verified` · HTTP -1

> NO REVIEW for internal / local apps. nothing gates an External Client App you create in your own org. The gatekeeper is the customer's own admin (permitted-users policy, profiles/permission sets), not Salesforce.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `review`, `external client app`, `the`, `salesforce`, `internal`, `local` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> PKCE is ON BY DEFAULT for External Client Apps and connected apps were not. 'If set to true (default) Proof Key for Code for Exchange (PKCE) is required.' Code that worked against a connected app will break against an ECA unless you implement PKCE.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `pkce`, `default`, `external client apps`, `proof key`, `code`, `exchange` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> 'Admin approved users are pre-authorized' means zero users can connect until an admin assigns a profile or permission set.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `admin approved users are pre-authorized`, `admin`, `users`, `approved`, `pre-authorized`, `means` — found: `none`

**Salesforce · blockers** · labelled `verified` · HTTP -1

> Using the Metadata API for External Client Apps requires 'Opt in to External Client Apps' and 'Allow Access to OAuth Consumer Secrets via Metadata API' to be enabled in Setup first, plus the 'View External Client Apps Consumer Secrets in Metadata' user permission.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `opt in to external client apps`, `to be enabled in setup first, plus the`, `using`, `metadata api`, `external client apps`, `opt` — found: `none`

**Salesforce · review** · labelled `verified` · HTTP -1

> REVIEW REQUIRED to distribute. 'To distribute managed packages, Salesforce Platform API solutions, or Marketing Cloud Engagement API solutions on AgentExchange, they must pass our security review.' What it involves: a Salesforce Product Security team does black-box manual testing plus required automated scans, using a Developer Edition org you hand over with the exact package version installed, pl

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `review required`, `salesforce platform api`, `marketing cloud engagement`, `api`, `agentexchange`, `what` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> YOUR CUSTOMER'S SALESFORCE EDITION CAN BLOCK YOU ENTIRELY. 'API access isn't normally supported in Group and Professional Edition orgs. However, after your app passes the security review, you're eligible to use some APIs' - and you then need either a client ID API token or connected-app consumer allowlisting from Salesforce. Bulk API 2.0 stays unavailable in those editions regardless.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `api access isn`, `re eligible to use some apis`, `your customer`, `salesforce edition can`, `block you entirely`, `api` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> THE GLOBAL OAUTH SETTINGS FILE MUST NOT GO IN GIT. the.ecaGlblOauth file holds consumerKey and consumerSecret and the guide says it 'can't be packaged and must not be added to source control.'.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `the global oauth`, `settings file must`, `not`, `git`, `global`, `oauth` — found: `none`

**Salesforce · scopes** · labelled `verified` · HTTP -1

> Scopes are also constrained at runtime by two separate policies you set on the app: permittedUsersPolicyType (AdminApprovedPreAuthorized means no user can self-authorize - an admin must assign a profile or permission set first) and ipRelaxationPolicyType. Both.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `scopes`, `adminapprovedpreauthorized`, `both`, `constrained`, `runtime`, `separate` — found: `none`

**Salesforce · scopes** · labelled `verified` · HTTP -1

> The UI labels differ from the metadata names and that trips people up. 'Manage user data via APIs (api)', 'Manage user data via Web browsers (web)', 'Perform requests at any time (refresh_token, offline_access)'.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `manage user data via apis (api)`, `manage user data via web browsers (web)`, `the`, `manage`, `apis`, `web` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> SUBMIT MAJOR/MINOR VERSIONS, NOT PATCHES. 'You can submit a patch version of your solution for review, but we don't recommend it. With patches, security review inheritance is limited. To maximize inheritance, submit only major and minor versions, such as 1.0.0 and 1.1.0.'.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `submit major`, `minor versions`, `not patches`, `you`, `with`, `submit` — found: `none`

## weak (3)

**Google · gotchas** · labelled `verified` · HTTP 200

> PRIVACY POLICY MUST BE ON THE SAME DOMAIN AS THE HOME PAGE. A Notion page, a Google Doc, or a policy on a different domain fails.

Source: https://support.google.com/cloud/answer/13463073

Looked for: `privacy policy must`, `the same domain`, `the home page`, `notion`, `google doc`, `policy` — found: `policy`

**X / Twitter · step 1** · labelled `verified` · HTTP 200

> Go to https://console.x.com and sign in with your X account.

Source: https://docs.x.com/llms.txt

Looked for: `console.x.com`, `https`, `account.` — found: `https`

**Google · gotchas** · labelled `inferred` · HTTP 200

> TWO SEPARATE 100-USER CAPS. Testing status caps you at 100 test users on the allowlist. Separately, an app that is published but unverified has a hard cap of 100 total users after the unverified-app screen. People conflate these. Whether the published-unverified cap is lifetime-cumulative rather than concurrent is widely reported as cumulative and unrecoverable, but I could NOT confirm that specif

Source: https://support.google.com/cloud/answer/13463073

Looked for: `two separate`, `user caps`, `testing`, `separately`, `people`, `whether` — found: `none`

## supported (28)

**Meta / Facebook · step 9** · labelled `verified` · HTTP 200

> Only a person with an Admin role in the Business can complete it; an app Administrator can initiate the link.

Source: https://developers.facebook.com/docs/development/create-an-app

Looked for: `only`, `admin`, `business`, `administrator`, `person`, `complete` — found: `only`, `admin`, `business`, `administrator`, `person`, `complete`

**Notion · gotchas** · labelled `verified` · HTTP 200

> The redirect_uri rule in the token exchange is tri-state. required if you sent it on the authorize call, required if you have more than one redirect URI configured, and not allowed otherwise. Sending it when it is not allowed is an error, as is omitting it when it is required. This is unusual and it is a reliable source of lost debugging hours.

Source: https://developers.notion.com/docs/authorization

Looked for: `the`, `uri`, `sending`, `this`, `redirect`, `required` — found: `the`, `uri`, `sending`, `this`, `redirect`, `required`

**GitHub · review** · labelled `verified` · HTTP 200

> INSTALLATION. A GitHub App must be installed by an org owner or repo admin before it can act. That is a customer-side gate, not a GitHub-side one, and it is the thing that most resembles Google's consent screen.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `installation`, `github app`, `that`, `github`, `google`, `installation.` — found: `installation`, `github app`, `that`, `github`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> EVERYTHING IN THE APP RECORD IS PUBLIC. GitHub's docs warn to only use information you consider public and to avoid internal URLs. Teams leak staging hostnames here.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `everything`, `the app record`, `public`, `github`, `urls`, `teams` — found: `public`, `github`, `urls`

**Slack · blockers** · labelled `inferred` · HTTP 200

> No public landing page, no public support page, or support behind a login: blocks listing. Not a blocker: nothing above stops you shipping an unlisted publicly distributed app to real external customers today.

Source: https://docs.slack.dev/slack-marketplace/slack-marketplace-review-guide

Looked for: `not`, `public`, `support`, `landing`, `behind`, `login` — found: `not`, `public`, `support`, `login`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> PAID MARKETPLACE LISTINGS REQUIRE ORGANIZATION OWNERSHIP. An individual cannot sell. If you registered the app under your personal account intending to charge, you have a migration problem.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `paid marketplace listings`, `require organization ownership`, `marketplace`, `listings`, `require`, `organization` — found: `marketplace`, `require`, `organization`

**Notion · review** · labelled `verified` · HTTP 200

> Rejection reasons named by Notion: brand and trademark issues, quality concerns, and cases where baseline connection criteria are not met. Security review, 'Public connections must undergo a Notion security review before being listed on the Marketplace.' What the security review involves: I found a description via Notion-domain search results summarising Notion's marketplace/partner terms, stating

Source: https://developers.notion.com/docs/authorization

Looked for: `app.notion.com`, `rejection`, `notion`, `security`, `public`, `marketplace` — found: `app.notion.com`, `notion`, `security`, `public`, `marketplace`

**GitHub · review** · labelled `verified` · HTTP 200

> MARKETPLACE LISTING VERIFICATION (partly verified). Listing is optional and only affects discovery. Free plans need the general requirements: valid publisher contact info, a relevant description, a pricing plan, a working privacy policy link, a support link or email, meaningful integration beyond authentication, and public availability (no invite-only or public preview). Paid plans additionally re

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `docs.github.com`, `marketplace listing verification`, `listing`, `free`, `paid`, `github` — found: `listing`, `free`, `github`

**Notion · step 11** · labelled `verified` · HTTP 200

> Store the tokens the response gives access_token, refresh_token, bot_id, workspace_id, and optionally duplicated_template_id if a template was provided. Refresh via the same token endpoint with grant_type=refresh_token. a refresh returns a NEW access token AND a NEW refresh token, so you must persist both every time, including on re-authorisation.

Source: https://developers.notion.com/docs/authorization

Looked for: `store`, `refresh`, `new`, `and`, `token`, `access` — found: `store`, `refresh`, `new`, `and`, `token`, `access`

**LinkedIn · step 6** · labelled `verified` · HTTP 200

> Sign in with LinkedIn using OpenID Connect and Share on LinkedIn are self-service and instant Everything else opens an access request form.

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `sign`, `linkedin`, `openid connect`, `share`, `everything`, `openid` — found: `sign`, `linkedin`, `openid connect`, `share`, `openid`

**GitHub · scopes** · labelled `verified` · HTTP 200

> TOKEN LIFETIMES: GitHub App installation access tokens are short-lived, expiring after one hour, obtained by signing a JWT with your private key. OAuth App user access tokens are long-lived by default, with an optional 8-hour expiry plus refresh token. GitHub App user tokens default to expiring and GitHub recommends keeping that on.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `token lifetimes`, `github app`, `jwt`, `oauth app`, `github`, `tokens` — found: `github app`, `jwt`, `oauth app`, `github`, `tokens`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> 'PUBLIC' DOES NOT MEAN 'LISTED'. A public GitHub App is installable by anyone with the URL right away. Marketplace is only discovery. People wait for approval that was never required. the misconception framing is.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `public`, `listed`, `does not mean`, `github app`, `url`, `marketplace` — found: `public`, `github app`, `url`, `marketplace`

**Notion · gotchas** · labelled `verified` · HTTP 200

> Rate limits are the customer's plan, not yours. 180 requests per minute (about 3 per second) on standard plans, 600 per minute (about 10 per second) on Business and Enterprise, plus a separate shared per-workspace limit that can throttle you even when your own connection is inside its limit. 429 responses carry a rate_limit_reason telling you which limit you hit, and Retry-After can exceed 60 seco

Source: https://developers.notion.com/docs/authorization

Looked for: `rate`, `business`, `enterprise`, `retry`, `after`, `limit` — found: `rate`, `enterprise`, `after`, `limit`

**Notion · gotchas** · labelled `verified` · HTTP 200

> PATs are blocked by default on Business and Enterprise. If your evaluator or your first enterprise customer is on one of those plans, the quickstart path in every tutorial simply does not work for them until an owner flips a setting in Settings > Connections.

Source: https://developers.notion.com/docs/authorization

Looked for: `pats`, `business`, `enterprise`, `settings`, `connections`, `blocked` — found: `pats`, `enterprise`, `settings`, `connections`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> UP TO 10 CALLBACK URLS PER APP, and 100 OAuth apps per user or organization.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `callback urls per`, `app`, `oauth`, `callback`, `organization.` — found: `app`, `oauth`, `callback`

**Meta / Facebook · time_to_production** · labelled `verified` · HTTP 200

> Several weeks, assuming Business Verification clears

Source: https://developers.facebook.com/docs/development/create-an-app

Looked for: `several`, `business verification`, `weeks`, `assuming`, `business`, `verification` — found: `business verification`, `business`, `verification`

**Slack · review** · labelled `verified` · HTTP 200

> There is no review at all for a dev app or for unlisted public distribution. The review only exists for a Slack Marketplace listing. Marketplace review, all //docs.slack.dev/slack-marketplace/slack-marketplace-review-guide and the guidelines page: Entry bar before you may submit.

Source: https://docs.slack.dev/slack-marketplace/slack-marketplace-review-guide

Looked for: `docs.slack.dev`, `there`, `the`, `slack marketplace`, `marketplace`, `entry` — found: `there`, `the`, `slack marketplace`, `marketplace`

**Notion · gotchas** · labelled `verified` · HTTP 200

> Enterprise customers can block your connection before they ever see it. workspace owners can set 'Limit which connections members can install' to No restrictions, Approved & recommended, or Approved only. Under 'Approved only', an owner or admin must install your connection themselves before they can add it to the approved list. So your enterprise onboarding flow needs an admin path, not just an e

Source: https://developers.notion.com/docs/authorization

Looked for: `approved only`, `enterprise`, `limit`, `approved`, `under`, `connection` — found: `enterprise`, `limit`, `under`, `connection`

**Slack · gotchas** · labelled `verified` · HTTP 200

> admin.* is partner-program-only. If your product concept depends on workspace administration APIs, you are not getting listed through the normal door, and there is no self-serve path.

Source: https://docs.slack.dev/quickstart

Looked for: `apis`, `admin.`, `partner-program-only.`, `product`, `concept`, `depends` — found: `apis`, `concept`

**Google · cost** · labelled `verified` · HTTP 200

> Free unless you need restricted scopes, then a paid CASA assessment

Source: https://developers.google.com/health/app-verification

Looked for: `free`, `casa`, `unless`, `restricted`, `scopes`, `assessment` — found: `casa`, `restricted`, `scopes`, `assessment`

**LinkedIn · step 8** · labelled `verified` · HTTP 200

> LinkedIn reviews for approved use case, verified business email address, verified organization, verified organization website and domain address, and the app being verified by the LinkedIn Page of the same organization.

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `linkedin`, `linkedin page`, `verified`, `address`, `organization`, `reviews` — found: `linkedin`, `address`

**Slack · blockers** · labelled `verified` · HTTP 200

> Fewer than 10 active workspaces or fewer than 20 monthly active users: you cannot submit to the Marketplace at all. No exception except security and compliance partners using the Discovery API.

Source: https://docs.slack.dev/slack-marketplace/slack-marketplace-review-guide

Looked for: `fewer`, `marketplace`, `discovery api`, `active`, `workspaces`, `monthly` — found: `marketplace`, `discovery api`, `active`, `workspaces`

**X / Twitter · blockers** · labelled `verified` · HTTP 200

> The hard blockers are capability, not access: follows, likes and quote-posts are removed from all self-serve tiers; replies are only permitted when summoned; volume/firehose streams, likes streams, Powerstream and semantic embedding operators are Enterprise-only; 3 million post reads per month is a hard pay-per-use ceiling. Getting past any of those means an Enterprise contract via a sales form, w

Source: https://docs.x.com/llms.txt

Looked for: `the`, `powerstream`, `enterprise`, `getting`, `likes`, `streams` — found: `the`, `enterprise`, `getting`, `streams`

**GitHub · review** · labelled `verified` · HTTP 200

> ORG OAUTH APP ACCESS RESTRICTIONS. An org can require owner approval before any OAuth App touches its resources. Members can request access; owners approve or deny. Unapproved apps immediately lose access to the org's private resources, webhook deliveries from private org repos stop, and API access to private resources is blocked, while public resources remain reachable. GitHub's docs state this r

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `org oauth app`, `access restrictions`, `oauth app`, `members`, `unapproved`, `api` — found: `oauth app`, `api`

**Meta / Facebook · step 3** · labelled `verified` · HTTP 200

> Two hard constraints in the doc "Incompatible use cases are greyed out" and "Use cases cannot be removed after you create your app." Get this wrong and you start over with a new app.

Source: https://developers.facebook.com/docs/development/create-an-app

Looked for: `incompatible use cases are greyed out`, `two`, `incompatible`, `use`, `get`, `cases` — found: `incompatible use cases are greyed out`, `two`, `incompatible`, `use`, `get`, `cases`

**Slack · scopes** · labelled `verified` · HTTP 200

> Mechanics: Slack separates bot token scopes (the app acts as itself, token xoxb-) from user token scopes (the app acts as a specific person, token xoxp-). Granular scopes are the current model; the old classic single 'bot' scope is legacy. You configure both under OAuth & Permissions, or under oauth_config.scopes.bot /.user in a manifest. Adding a scope after install forces a reinstall for every w

Source: https://docs.slack.dev/quickstart

Looked for: `scopes.bot`, `mechanics`, `slack`, `granular`, `you`, `oauth` — found: `slack`, `you`

**Google · gotchas** · labelled `verified` · HTTP 200

> BRAND VERIFICATION RESULTS EXPIRE IN 7 DAYS. 'Compliant verification results are valid for 7 days. If you don't publish within that timeframe, the status will change to Need to re-verify.' You can pass and then lose it by not acting.

Source: https://support.google.com/cloud/answer/13463073

Looked for: `brand verification results`, `expire`, `days`, `compliant`, `need`, `you` — found: `compliant`, `need`, `you`

**Meta / Facebook · step 6** · labelled `verified` · HTTP 200

> "Apps in Development mode can only request permissions from role users" Add teammates/testers via Roles.

Source: https://developers.facebook.com/docs/development/create-an-app

Looked for: `apps`, `development`, `add`, `roles`, `request`, `permissions` — found: `apps`, `development`, `add`, `roles`, `request`, `permissions`
