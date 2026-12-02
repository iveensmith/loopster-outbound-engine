# Signals
Each account yields signal points (capped at 30 in scoring) and at most one citable **observed fact** with a URL for outreach. Points and windows are [assumption] and should be retuned after the pilot. Ranked ideas and sourcing: [signals-alpha.md](signals-alpha.md). Signals are public and dated; none needs a logged-in session.

| ID | Signal | Source | Counts as | Window (days) | Points | Play | Type | Label |
|---|---|---|---|---|---|---|---|---|
| hire_gtm_engineer | Hiring a GTM engineer, growth engineer, RevOps or lead-research role (GTM Engineer, Clay Engineer, Revenue Operations, Lead Researcher, Outbound Specialist) | Sumble SearchJobs, employer careers page, ATS | posting date | 60 | 8 | The new seat picks the data stack: offer the flat-fee data and API angle | trigger | Hiring a GTM engineer or RevOps role |
| hiring_burst | Two or more distinct GTM, SDR, outbound or RevOps roles posted within the window | ATS count, Sumble job-function trend | newest posting date in the burst | 45 | 9 | A team is being staffed: stack choice is open | trigger | Hiring burst in GTM roles |
| new_leader | New Head of Growth, Head of Outbound, RevOps lead or GTM engineer whose start date is within the window; source the start date from a Clay or Sumble person record | Clay and Sumble person records | start date | 90 | 7 | New-leader stack review | trigger | New growth, outbound or RevOps leader |
| funding | Seed to Series B round announced within the window (a B2B startup now has budget to buy tools) | funding data providers, dated press release | announcement date | 180 | 6 | Fresh budget, first outbound build | trigger | Raised a funding round |
| new_offering | A new agency launched, or an agency added outbound, Clay or GTM engineering as a service (founder role start, new service page, launch post) | company site, Clay person start dates, launch posts | launch or start date | 120 | 7 | New agencies set their stack now | trigger | New agency or new GTM service |
| client_growth | More clients: new case studies, logos or testimonials on the site, or account-manager hiring | agency site, careers page | date printed on the page or post | 90 | 6 | More client workspaces and more data volume | trigger | Adding clients |
| credit_pain | A public post by the company or its founder about Clay credits, row limits, data costs or margins, outside the Clay community (those count as clay_community_question) | public LinkedIn, X, Reddit or YouTube posts via search | post date | 60 | 8 | Cost pain in their own words | trigger | Public post about credit or data costs |
| tool_change | A data, enrichment or sending tool newly appears or disappears in job posts or the tech stack | Sumble technology trends, job posts | date of the first mention or change | 90 | 7 | Their stack is moving | trigger | Changed data or enrichment tool |
| competitor_change | A competitor changed pricing, free credits or limits (for example a credit cut or plan change) and the company is a known user | competitor pricing and changelog pages, dated posts | date of the change | 60 | 8 | Migration window | trigger | Their tool changed pricing or limits |
| gtm_content | Publishes GTM or Clay build content (teardowns, workflow videos, newsletter) within the window | company blog, YouTube, newsletter archive | publish date | 90 | 4 | Build-in-public operators; affiliate-friendly | trigger | Publishing GTM build content |
| conference | Speaking at or hosting a GTM, outbound or Clay event within the window or in the next 60 days | Sumble events search, event pages | event date | 120 | 3 | Warm opener | trigger | Speaking at a GTM event |
| acquisition | The company acquired another or was acquired within the window | news, press releases | announcement date | 180 | 5 | Stack consolidation | trigger | Acquired or was acquired |
| tool_in_job | A job post names Clay or a competing data or enrichment tool (Clay, Apollo, ZoomInfo, Cognism, Lusha, Prospeo) as a required skill | job posts, Sumble tech stack | post date within window | 90 | 6 | Displacement play; the post is the fact | context | Competitor tool named in a job post |
| clay_user | Clay or another credit-based enrichment tool shows in the tech stack, case studies or service pages | Sumble tech stack, agency site | date observed | 90 | 6 | Displacement play | context | Uses Clay or a similar credit tool |
| sender_stack | Uses HeyReach, Instantly or Smartlead (sending already runs there, so Loopster slots in before it) | site, case studies, job posts, Sumble | date observed | 90 | 5 | Low integration friction | context | Sending stack is HeyReach, Instantly or Smartlead |
| mcp_builder | Builds GTM in code: names Claude Code, Cursor, MCP, n8n or API automation on the site, repos or job posts | company site, GitHub org, job posts | date observed | 90 | 5 | API and MCP fit | context | Builds GTM workflows in code |
| multi_client | Lists five or more client logos, case studies or testimonials | agency site | date observed | 90 | 5 | Client workspaces on Unlimited | context | Runs many client programs |
| data_margin | Sells on a per-lead, per-booked-meeting or data-included price, so data cost eats margin (held-meeting and quality promises count as quality_guarantee) | services and pricing pages | date observed | 90 | 5 | Flat data cost protects margin | context | Prices per lead or meeting |
| directory_listing | Listed in a HeyReach partner or similar agency directory (the Clay Solutions Partner directory counts as clay_partner_outbound) | public directories | date observed | 90 | 4 | Active operator and channel fit | context | Listed in a GTM agency directory |
| clay_legacy_plan | A public post or thread where the company or its founder asks how to stay on a legacy Clay plan or complains about forced migration to the modern plans (Clay says any plan change after 10 April 2026 forces a move) | community.clay.com, public LinkedIn, X and Reddit posts via search | post date | 90 | 7 | Migration window: a price jump waits behind any plan change | trigger | Stuck on a legacy Clay plan |
| clay_community_question | A dated question in the public Clay community about managing credit, action or row costs across client accounts, or about hitting limits | community.clay.com threads | post date | 60 | 7 | Help-seeking in their own words; company level only | trigger | Asked the Clay community about costs or limits |
| clay_partner_outbound | Listed as a Clay Solutions Partner, or showing a Clay partner or expert badge, with an outbound or lead-generation specialty | clay.com/experts, the company's own site | date observed | 90 | 5 | An active Clay operator selling outbound | context | Clay partner with an outbound specialty |
| scripts_off_clay | A GTM job post names Clay and also Python, scripts, API calls or webhooks, so builders already work outside the UI | ats.py reading posting text, careers pages | posting date | 90 | 5 | API and MCP fit: code-first builders | context | Builds around Clay with code |
| quality_guarantee | Sells on held or qualified meetings, or promises deliverability, bounce limits or replacement leads | services and pricing pages | date observed | 90 | 5 | Verified-email pitch: bad data is a direct margin loss | context | Guarantees meeting or data quality |

Date sources: every signal needs a `date_source` of `ats` (employer job board/API), `page` (date printed on the employer page), `press` (dated article) or `observed` (page observations with no printed date: clay_user, sender_stack, mcp_builder, multi_client, data_margin, directory_listing, clay_partner_outbound, quality_guarantee; date = fetch date). Aggregator dates (Indeed, LinkedIn, Glassdoor) are not accepted.

## Combined signals (bonus points)
Two signals together are stronger than their sum. When every required signal is among the company's scored signals, the bonus is added before the cap of 30. The script reads this table.

| ID | Requires | Bonus | Label | Meaning |
|---|---|---|---|---|
| credit_squeeze | clay_user;credit_pain | 4 | Uses Clay and complains about costs | A credit-based tool and a public cost complaint: switch window |
| agency_scaling | client_growth;hire_gtm_engineer | 4 | Adding clients and hiring a builder | Volume is rising and a builder is arriving: stack decision now |
| build_in_code | mcp_builder;hiring_burst | 4 | Builds in code and is hiring | A code-first team staffing up: API and MCP fit |
| legacy_squeeze | clay_legacy_plan;clay_user | 4 | Legacy Clay plan and a Clay user | A plan change triggers a forced move to modern pricing: switch window |
| margin_trap | data_margin;quality_guarantee | 3 | Per-meeting price plus a quality promise | Data quality is a direct margin risk: the verified-email case |

## Why now: trigger and context signals
Every account needs a reason to be contacted now. The `Type` column splits the signals:
- **trigger**: a dated event inside its window (a hire, a new leader, a funding round, a new agency, a public cost complaint, a competitor pricing change). It answers "why now".
- **context**: a static observation with no event date (a tool in the stack, a sending stack, many clients). It answers "is this a fit", never "why now".
Rules, enforced by scripts: (1) a trigger earns full points when it is 30 days old or less and half (rounded up) after that; context signals earn full points. (2) Tier A needs at least one scored trigger; without one the account is capped at B. (3) The observed fact for outreach must come from a trigger signal. Missing why-now evidence must never become invented urgency (user rule 2026-12-01).

## Tech stack
- **Positive (integrates cleanly, Loopster fit):** HeyReach, Instantly, Smartlead, HubSpot, Salesforce, Attio, Slack, Zapier, n8n, Make, Claude, OpenAI, Cursor, Google Sheets. [source: https://loopster.ai/integrations]
- **Competitor tech (displacement):** Clay, Freckle, MoltSets, Cargo, Bitscale, Databar, Floqer, Apollo, ZoomInfo, Cognism, Lusha, Prospeo. Detect via Sumble, job posts and agency pages. [assumption on Apollo, ZoomInfo, Cognism, Lusha, Prospeo as displacement targets]
- **Own product (existing customer, exclude):** Loopster. Detect via Sumble and app.loopster.ai mentions.
- **Negative:** no outbound motion, or an enterprise contract with a data vendor that locks in a multi-year term.

## Observed-fact rule
One verifiable fact per account, with a URL and the date seen. No solid fact means no claim in the email. Scoring: a signal counts once per company. Points are summed and capped at 30 by `scripts/signals/score_signals.py`, which reads this table, so edit points and windows here only.
