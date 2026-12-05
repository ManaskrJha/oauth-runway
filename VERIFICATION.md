# Verification pass

Checked a random sample of **45** sourced claims out of **230** in the library, 
across **10** unique provider documentation URLs.

| Outcome | Count | What it means |
|---|---|---|
| supported | 17 | Source is live and contains the claim's distinctive terms. |
| weak | 18 | Source is live but the terms are not in the HTML. Either the claim drifted, or the page renders its text in JavaScript. Needs a human to read. |
| dead | 0 | Source returned 4xx or 5xx. The claim is now unsourced and gets downgraded from verified to inferred. |
| unreachable | 10 | Could not be checked from this machine (SSL chain, DNS or timeout). **Left untouched.** This is not evidence the source is gone. |

This is triage, not proof. A `supported` row means the source plausibly backs the claim, 
not that a human has read both. A `weak` row is more often a JavaScript rendered docs site 
than a wrong claim, which is itself a finding: a large share of provider documentation 
cannot be checked by fetching HTML, so any pipeline that claims to verify automatically 
is overstating what it did.

---

## unreachable (10)

**Salesforce · review** · labelled `verified` · HTTP -1

> NO REVIEW for internal / local apps. nothing gates an External Client App you create in your own org. The gatekeeper is the customer's own admin (permitted-users policy, profiles/permission sets), not Salesforce.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `review`, `external client app`, `the`, `salesforce`, `internal`, `local` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> GETTING YOUR CLIENT SECRET REQUIRES AN EMAILED CODE, EVERY TIME. 'The Verify Your Identity web page opens. Check your email for a verification code.' People automating setup get stuck here.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `getting your client`, `secret requires`, `emailed code`, `every time`, `the verify your`, `identity` — found: `none`

**Salesforce · review** · labelled `verified` · HTTP -1

> IT RECURS. 'we conduct periodic security re-reviews of AgentExchange solutions. These reviews are similar in scope to an initial security review, and they include automated and manual testing. In both cases, security review fees apply.' Which solutions get picked is risk-based: 'To identify which listed solutions are due for re-review, we consider potential risk and the amount of time since the so

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `s likely that we require a re-review.`, `and you must`, `recurs`, `agentexchange`, `these`, `which` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> BUT connected apps are still mandatory for one specific case. 'If you're authorizing a Dev Hub org and plan to create scratch orgs or sandboxes with the org create scratch|sandbox commands, then you must create a connected app instead of an external client app.' So the deprecated thing is still required for CI setups. This is the kind of contradiction a naive agent will flatten.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `if you`, `but`, `dev hub`, `this`, `create`, `connected` — found: `none`

**Salesforce · step 1** · labelled `verified` · HTTP -1

> START HERE - THE BIG CHANGE MOST GUIDES MISS do not create a 'Connected App'. 9) and repeated verbatim in the REST API Developer Guide (p.6): 'Connected apps creation is restricted as of Spring '26. You can continue to use existing connected apps during and after Spring '26. However, we recommend using external client apps instead. If you must continue creating connected apps, contact Salesforce S

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `connected app`, `the dx guide adds:`, `start here`, `the big change`, `most guides miss`, `rest api developer` — found: `none`

**Salesforce · blockers** · labelled `verified` · HTTP -1

> A missed periodic re-review expires approval for ALL versions and de-lists you; relisting requires a brand new version and a new submission.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `all`, `missed`, `periodic`, `re-review`, `expires`, `approval` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> THE REFRESH TOKEN IP ALLOWLIST HAS A HARD CAP AND A TRAP. 'A total of 256 IP addresses are allowed across all IP ranges' and 'Enable this feature only if your CA/ECA uses a callback URL that is not a: Localhost, Salesforce org, Custom URL scheme'. Also: 'avoid configuring multiple callback URLs that have a mixed purpose.'.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `and`, `. also:`, `the refresh token`, `allowlist has`, `hard cap and`, `trap` — found: `none`

**Salesforce · review** · labelled `verified` · HTTP -1

> APPEALS AND NO-COST PATHS: no charge to ask for a second look at verification feedback, no charge to resubmit a returned (not yet tested) submission, no fee for Salesforce to evaluate a false-positives report. There IS a fee to retest a remediated solution.

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `appeals and`, `cost paths`, `salesforce`, `there`, `charge`, `appeals` — found: `none`

**Salesforce · review** · labelled `verified` · HTTP -1

> REVIEW REQUIRED to distribute. 'To distribute managed packages, Salesforce Platform API solutions, or Marketing Cloud Engagement API solutions on AgentExchange, they must pass our security review.' What it involves: a Salesforce Product Security team does black-box manual testing plus required automated scans, using a Developer Edition org you hand over with the exact package version installed, pl

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `review required`, `salesforce platform api`, `marketing cloud engagement`, `api`, `agentexchange`, `what` — found: `none`

**Salesforce · gotchas** · labelled `verified` · HTTP -1

> FOUR MANDATORY ISV SECURITY CONTROLS WITH A DEADLINE THAT HAS ALREADY PASSED. OAuth PKCE, OAuth Refresh Token Rotation, Refresh Token Idle TTL, Refresh Token IP Allowlist - all with 'Compliance Due Date: May 11, 2026'. Applies to 'any Connected App or External Client App (ECA) that is included or used in connection with a Partner Application, provided or created by the Partner, and in use by more 

Source: https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/salesforce_security_impl_guide.pdf

Looked for: `compliance due date: may 11, 2026`, `penalty, quoted:`, `s interoperation with salesforce`, `and once you self-attest,`, `t be disabled.`, `four mandatory isv` — found: `none`

## weak (18)

**Google · gotchas** · labelled `verified` · HTTP 200

> WORKSPACE ADMINS CAN OVERRIDE EVERYTHING. If a Workspace admin marks your app Trusted, it is treated as internal for that organization, bypassing the 100-user cap and the 7-day expiry. This is the real unlock for B2B deals and lets you sell into an enterprise before you are verified.

Source: https://support.google.com/cloud/answer/13463073

Looked for: `workspace admins can`, `override everything`, `workspace`, `trusted`, `this`, `admins` — found: `this`

**Notion · time_to_dev** · labelled `verified` · HTTP 200

> 10 to 30 minutes

Source: https://www.notion.so/developers/tokens

Looked for: `minutes` — found: `none`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> THE CALLBACK URL MATCHING RULE IS NON-OBVIOUS AND CHANGED. With wildcard matching enabled, the host excluding subdomains and the port must match, and the path must be a subdirectory of the registered callback. For a registered https://example.com/path, these MATCH: https://example.com/path, https://example.com/path/subdir/other, and https://oauth.example.com/path. These FAIL: https://example.com/b

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `example.com`, `oauth.example.com`, `example.org`, `the callback url`, `matching rule`, `non` — found: `the callback url`

**X / Twitter · gotchas** · labelled `verified` · HTTP 200

> AUTO-RECHARGE CAN STILL LEAVE YOU OUT OF CREDITS. 'Automatic charges can trigger at most once every 5 minutes' and auto-recharge 'does not run while your account balance is zero or negative.' X's own warning: 'If your usage is bursty enough to drain a full recharge in under 5 minutes, you can still see "out of credits" errors even with auto-recharge on.'.

Source: https://docs.x.com/llms.txt

Looked for: `and auto-recharge`, `s own warning:`, `out of credits`, `auto`, `recharge can still`, `leave you out` — found: `none`

**LinkedIn · gotchas** · labelled `verified` · HTTP 200

> authorization codes have "a 30-minute lifespan and must be used immediately.".

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `authorization`, `codes`, `minute`, `lifespan`, `immediately.` — found: `authorization`

**Google · time_to_production** · labelled `verified` · HTTP 200

> Days if non-sensitive. 6 to 12 weeks for restricted Gmail or Drive

Source: https://support.google.com/cloud/answer/13463073

Looked for: `days`, `gmail`, `drive`, `non-sensitive.`, `weeks`, `restricted` — found: `restricted`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> GITHUB APP NAMES ARE GLOBALLY UNIQUE AND CAPPED AT 34 CHARACTERS. Your preferred name is probably taken. Minor, but it stalls people mid-form.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `github app names`, `are globally unique`, `and capped`, `characters`, `your`, `minor` — found: `your`

**LinkedIn · gotchas** · labelled `verified` · HTTP 200

> "Personal email addresses won't pass the vetting process." A gmail.com address on the form is an automatic fail.

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `personal email addresses won`, `gmail.com`, `personal`, `email`, `addresses`, `vetting` — found: `email`

**X / Twitter · step 1** · labelled `verified` · HTTP 200

> Go to https://console.x.com and sign in with your X account.

Source: https://docs.x.com/llms.txt

Looked for: `console.x.com`, `https`, `account.` — found: `https`

**X / Twitter · gotchas** · labelled `verified` · HTTP 200

> YOU CANNOT REPLY UNLESS YOU WERE SUMMONED. 'Programmatic replies via POST /2/tweets are now only permitted when the original Post's author has "summoned" the replier (by @mentioning that account or quoting one of its Posts). Additional restrictions apply to programmatically @mentioning or quoting users. These changes affect self-serve tiers only.' This kills the classic reply-bot architecture on s

Source: https://docs.x.com/llms.txt

Looked for: `s author has`, `you cannot reply`, `unless you were`, `summoned`, `programmatic`, `post` — found: `post`

**X / Twitter · step 10** · labelled `verified` · HTTP 200

> Add a payment method in the console and purchase credits Set a spending limit and optionally auto-recharge.

Source: https://docs.x.com/llms.txt

Looked for: `add`, `set`, `payment`, `method`, `console`, `purchase` — found: `set`

**X / Twitter · step 7** · labelled `verified` · HTTP 200

> Add your callback / redirect URLs to the app's allowlist 'URLs must match exactly (including trailing slashes)', 'Maximum of 10 callback URLs per app', 'Use https:// in production', 'For local development, use http://127.0.0.1 (not localhost)'. A long list of protocols is disallowed, including javascript, data, file, ftp, mailto, telnet.

Source: https://docs.x.com/llms.txt

Looked for: `s allowlist`, `maximum of 10 callback urls per app`, `use https:// in production`, `add`, `urls`, `maximum` — found: `maximum`

**LinkedIn · gotchas** · labelled `verified` · HTTP 200

> "our Community Management APIs are only available to registered legal organizations for commercial use cases only." Side projects, hobby apps and individuals are explicitly out.

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `community management apis`, `side`, `community`, `management`, `available`, `registered` — found: `available`

**Google · gotchas** · labelled `verified` · HTTP 200

> HOME PAGE CANNOT BE BEHIND A LOGIN and must visibly relate to the app under review. A generic company landing page or a waitlist gate fails.

Source: https://support.google.com/cloud/answer/13463073

Looked for: `home page cannot`, `behind`, `login`, `cannot`, `visibly`, `relate` — found: `none`

**LinkedIn · step 12** · labelled `verified` · HTTP 200

> ".

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `` — found: `none`

**X / Twitter · gotchas** · labelled `verified` · HTTP 200

> THE 3 MILLION POST READ MONTHLY CAP applies to pay-per-use regardless of how much you are willing to spend.

Source: https://docs.x.com/llms.txt

Looked for: `the`, `million post read`, `monthly cap`, `million`, `monthly`, `applies` — found: `the`

**Google · gotchas** · labelled `verified` · HTTP 200

> DOMAIN OWNERSHIP IS This surprises people who do not own the apex domain.

Source: https://support.google.com/cloud/answer/13463073

Looked for: `domain ownership`, `this`, `domain`, `ownership`, `surprises`, `people` — found: `this`

**Google · gotchas** · labelled `inferred` · HTTP 200

> TWO SEPARATE 100-USER CAPS. Testing status caps you at 100 test users on the allowlist. Separately, an app that is published but unverified has a hard cap of 100 total users after the unverified-app screen. People conflate these. Whether the published-unverified cap is lifetime-cumulative rather than concurrent is widely reported as cumulative and unrecoverable, but I could NOT confirm that specif

Source: https://support.google.com/cloud/answer/13463073

Looked for: `two separate`, `user caps`, `testing`, `separately`, `people`, `whether` — found: `none`

## supported (17)

**Meta / Facebook · gotchas** · labelled `verified` · HTTP 200

> you cannot request Advanced Access until you have made a successful live API call with that exact permission, within the last 30 days. You must ship a working integration before you can ask permission to ship it.

Source: https://developers.facebook.com/docs/development/create-an-app

Looked for: `advanced access`, `api`, `you`, `permission`, `cannot`, `request` — found: `api`, `you`, `permission`, `cannot`, `request`

**Slack · scopes** · labelled `verified` · HTTP 200

> Flatly disallowed for the Marketplace: admin.*, identity.*, search:read, workflow.steps:execute, triggers:*. These are described as legacy or restricted scopes. admin.* is approved only for members of the partner program, which is a hard gate, not a form you fill in.

Source: https://docs.slack.dev/quickstart

Looked for: `workflow.steps`, `flatly`, `marketplace`, `these`, `admin.`, `disallowed` — found: `marketplace`, `these`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> 'PUBLIC' DOES NOT MEAN 'LISTED'. A public GitHub App is installable by anyone with the URL right away. Marketplace is only discovery. People wait for approval that was never required. the misconception framing is.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `public`, `listed`, `does not mean`, `github app`, `url`, `marketplace` — found: `public`, `github app`, `url`, `marketplace`

**Google · cost** · labelled `verified` · HTTP 200

> Free unless you need restricted scopes, then a paid CASA assessment

Source: https://developers.google.com/health/app-verification

Looked for: `free`, `casa`, `unless`, `restricted`, `scopes`, `assessment` — found: `casa`, `restricted`, `scopes`, `assessment`

**Meta / Facebook · step 3** · labelled `verified` · HTTP 200

> Two hard constraints in the doc "Incompatible use cases are greyed out" and "Use cases cannot be removed after you create your app." Get this wrong and you start over with a new app.

Source: https://developers.facebook.com/docs/development/create-an-app

Looked for: `incompatible use cases are greyed out`, `two`, `incompatible`, `use`, `get`, `cases` — found: `incompatible use cases are greyed out`, `two`, `incompatible`, `use`, `get`, `cases`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> UP TO 10 CALLBACK URLS PER APP, and 100 OAuth apps per user or organization.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `callback urls per`, `app`, `oauth`, `callback`, `organization.` — found: `app`, `oauth`, `callback`

**Notion · step 11** · labelled `verified` · HTTP 200

> Store the tokens the response gives access_token, refresh_token, bot_id, workspace_id, and optionally duplicated_template_id if a template was provided. Refresh via the same token endpoint with grant_type=refresh_token. a refresh returns a NEW access token AND a NEW refresh token, so you must persist both every time, including on re-authorisation.

Source: https://developers.notion.com/docs/authorization

Looked for: `store`, `refresh`, `new`, `and`, `token`, `access` — found: `store`, `refresh`, `new`, `and`, `token`, `access`

**LinkedIn · gotchas** · labelled `verified` · HTTP 200

> "Apps are permanently associated with a specific LinkedIn Page and cannot be transferred to another page." Associate with the wrong Page and the app is dead.

Source: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

Looked for: `apps`, `linkedin page`, `associate`, `page`, `permanently`, `associated` — found: `apps`, `page`

**GitHub · review** · labelled `verified` · HTTP 200

> ORG OAUTH APP ACCESS RESTRICTIONS. An org can require owner approval before any OAuth App touches its resources. Members can request access; owners approve or deny. Unapproved apps immediately lose access to the org's private resources, webhook deliveries from private org repos stop, and API access to private resources is blocked, while public resources remain reachable. GitHub's docs state this r

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `org oauth app`, `access restrictions`, `oauth app`, `members`, `unapproved`, `api` — found: `oauth app`, `api`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> WEBHOOK SECRET IS OPTIONAL BUT SHOULD NOT BE. GitHub 'highly recommends' setting it; without it you cannot verify payload origin.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `highly recommends`, `webhook secret`, `optional but should`, `not`, `github`, `webhook` — found: `not`, `github`, `webhook`

**Notion · gotchas** · labelled `verified` · HTTP 200

> The redirect_uri rule in the token exchange is tri-state. required if you sent it on the authorize call, required if you have more than one redirect URI configured, and not allowed otherwise. Sending it when it is not allowed is an error, as is omitting it when it is required. This is unusual and it is a reliable source of lost debugging hours.

Source: https://developers.notion.com/docs/authorization

Looked for: `the`, `uri`, `sending`, `this`, `redirect`, `required` — found: `the`, `uri`, `sending`, `this`, `redirect`, `required`

**Notion · review** · labelled `verified` · HTTP 200

> Rejection reasons named by Notion: brand and trademark issues, quality concerns, and cases where baseline connection criteria are not met. Security review, 'Public connections must undergo a Notion security review before being listed on the Marketplace.' What the security review involves: I found a description via Notion-domain search results summarising Notion's marketplace/partner terms, stating

Source: https://developers.notion.com/docs/authorization

Looked for: `app.notion.com`, `rejection`, `notion`, `security`, `public`, `marketplace` — found: `app.notion.com`, `notion`, `security`, `public`, `marketplace`

**GitHub · gotchas** · labelled `verified` · HTTP 200

> ORG POLICY CAN KILL AN OAUTH APP WITHOUT WARNING. Access restrictions are enabled by default for new orgs, and an unapproved OAuth App loses private-resource access and webhook deliveries immediately. If your product sells to companies, this is a silent churn mechanism, and GitHub Apps are exempt from it.

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `org policy can`, `kill`, `oauth app without`, `warning`, `access`, `oauth app` — found: `warning`, `access`, `oauth app`

**Notion · gotchas** · labelled `verified` · HTTP 200

> Two things are permanent at creation and both are easy to get wrong in the first five minutes. the development workspace is fixed at creation and cannot be changed, and the installation scope ('Any workspace' vs selected workspaces) cannot be changed after creation. Pick 'Any workspace' if there is any chance you will want public distribution or a Marketplace listing, because the only fix later is

Source: https://developers.notion.com/docs/authorization

Looked for: `any workspace`, `two`, `any`, `pick`, `marketplace`, `workspace` — found: `any workspace`, `any`, `pick`, `marketplace`, `workspace`

**Google · gotchas** · labelled `verified` · HTTP 200

> BRAND VERIFICATION RESULTS EXPIRE IN 7 DAYS. 'Compliant verification results are valid for 7 days. If you don't publish within that timeframe, the status will change to Need to re-verify.' You can pass and then lose it by not acting.

Source: https://support.google.com/cloud/answer/13463073

Looked for: `brand verification results`, `expire`, `days`, `compliant`, `need`, `you` — found: `compliant`, `need`, `you`

**X / Twitter · review** · labelled `verified` · HTTP 200

> Enforcement is after the fact, not before. 'Violations can result in app suspension, API access revocation, or permanent account bans.' The troubleshooting docs cover the suspended-app case: 'If your app shows as suspended, check your email for a notice from the X platform team, and review the Developer Guidelines.'.

Source: https://docs.x.com/llms.txt

Looked for: `enforcement`, `violations`, `api`, `the`, `developer guidelines`, `after` — found: `api`, `the`, `developer guidelines`

**GitHub · review** · labelled `verified` · HTTP 200

> MARKETPLACE LISTING VERIFICATION (partly verified). Listing is optional and only affects discovery. Free plans need the general requirements: valid publisher contact info, a relevant description, a pricing plan, a working privacy policy link, a support link or email, meaningful integration beyond authentication, and public availability (no invite-only or public preview). Paid plans additionally re

Source: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app

Looked for: `docs.github.com`, `marketplace listing verification`, `listing`, `free`, `paid`, `github` — found: `listing`, `free`, `github`
