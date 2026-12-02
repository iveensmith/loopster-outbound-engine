# Signals
Each account yields signal points (capped at 30 in scoring) and at most one citable **observed fact** with a URL for outreach. Points and windows are [assumption] and should be retuned after the pilot. Longer ranked list and sourcing ideas: [signals-alpha.md](signals-alpha.md).

| ID | Signal | Source | Counts as | Window (days) | Points | Play | Type | Label |
|---|---|---|---|---|---|---|---|---|
| hire_grc | Hiring a GRC, compliance, risk or security-leadership role (GRC Analyst, Security Compliance, Third Party Risk Manager, Head of Security, CISO). Engineering roles (AppSec, product security, detection and response, SRE) do not count | Sumble SearchJobs, Firecrawl jobs, careers page | posting date within window | 60 | 8 | Audit-automation angle, ask who owns evidence today | trigger | Hiring a compliance or GRC role |
| tool_in_job | Job post names a competitor or GRC tool (Vanta, Secureframe, Sprinto, Hyperproof, AuditBoard, OneTrust) | job posts, Sumble tech stack | post date within window | 90 | 6 | Displacement play; the post is the fact | context | Competitor tool named in a job post |
| competitor_trust_center | Trust center is powered by a competitor (Vanta, Secureframe, Conveyor, Whistic and similar), seen in trust.<domain> branding, badges or page assets | trust.<domain> page | date observed | 90 | 6 | Displacement play; the trust page is the fact | context | Trust center run on a competitor |
| questionnaire_pain | Security-questionnaire or RFP pain in sales roles (Sales Engineer, Solutions Consultant posts mentioning questionnaires, DDQ, RFP) | job posts | post date within window | 90 | 7 | Trust Center + AIQA angle | trigger | Hiring for security questionnaires or RFPs |
| trust_gap | Public trust gap: NO trust center exists (no trust.<domain>, no "Trust center" link, no SafeBase/Vanta-style portal) AND SOC 2 is claimed but the report is by email or absent. If any trust center exists, the signal is invalid | company site, trust.<domain> | date the gap was observed | 90 | 7 | Trust Center angle; the page is the fact | context | No trust center, SOC 2 report only by email |
| new_framework | New framework or audit announced (SOC 2, ISO 27001, ISO 42001, HIPAA, HITRUST, FedRAMP, DORA) | press, blog, security page | announcement date | 180 | 6 | Multi-framework mapping angle | trigger | New compliance framework announced |
| funding | Funding round Series A-D announced within the window. Use a dated funding source (funding data provider or the company or investor press release); growth equity or a minority investment is not a Series A-D round | Alexandria funding providers, Clay, dated press release | announcement date | 180 | 6 | Enterprise-deal readiness angle | trigger | Raised funding (Series A to D) |
| upmarket | Moving upmarket: first enterprise logo or enterprise sales hire | press, careers, case studies | announcement or post date | 180 | 5 | "First enterprise deal needs SOC 2" angle | trigger | Moving upmarket (enterprise hires or logos) |
| ai_launch | New AI product or AI agents launched | product pages, news, AI job posts | launch date | 180 | 6 | AI Governance, ISO 42001 angle | trigger | Launched an AI product |
| new_leader | New CISO, Head of GRC or Head of Trust whose start date in the role is within the window. Source the start date from a Clay or Sumble person record, not a news search | Clay and Sumble person records (role start date) | start date | 90 | 7 | New-leader tooling review | trigger | New security or GRC leader |
| vendor_list | Large public vendor/subprocessor list (20+) | subprocessor page | date the page was observed | 90 | 4 | TPRM angle | context | Long vendor list (20 or more vendors) |
| reg_event | Regulatory event for their sector (DORA, new SEC/HIPAA rules) | news | event date | 180 | 3 | Compliance-deadline angle | trigger | Sector regulation or deadline |
| competitor_sunset | Competitor sunset or acquisition notice affecting their tool | news | notice date | 90 | 8 | Migration play | trigger | Their compliance tool is shutting down |
| hiring_burst | Two or more distinct security, GRC or compliance roles posted within the window (a hiring burst, not a single posting) | ats.py count, Sumble job-function hiring trend, Firecrawl jobs | newest posting date in the burst | 45 | 9 | Program-build angle: a team is being staffed, ask who owns the tooling decision | trigger | Several compliance or security hires at once |
| first_compliance_owner | A GRC or compliance role is open and no current GRC or compliance employee was found at the company, so the budget owner is being created now | ats.py candidate plus Clay or Sumble people search returning nobody current in GRC or compliance titles | posting date of the role | 60 | 8 | First-program angle: build the evidence system with the first hire, not after | trigger | First compliance owner being hired |
| acquisition | The company acquired another company, or was acquired, within the window | Sumble M&A signal, news and press releases | announcement date | 180 | 5 | Consolidation angle: more vendors, more frameworks and more audits to unify | trigger | Acquired or was acquired |
| tool_change | A competitor compliance tool newly appears (first mention in job posts or the tech stack) or disappears from job posts and the tech stack within the window | Sumble technology first-mention and trend signals, job posts | date of the first mention or of the change | 90 | 7 | Switching-window angle: the tool decision is open right now | trigger | Compliance tool newly adopted or dropped |
| framework_in_progress | A security, GRC or compliance job post names SOC 2, ISO 27001, ISO 42001, FedRAMP, HIPAA, HITRUST or PCI as a requirement or responsibility, which shows a framework effort under way | ats.py reading posting text, Firecrawl job posts | posting date | 60 | 6 | Framework-readiness angle: evidence automation for the audit they are staffing | trigger | Framework work under way (named in a job post) |
| conference | Speaking at or sponsoring a security, compliance or trust conference within the window or in the coming 60 days | Sumble events search | event date (an upcoming event up to 60 days ahead counts) | 120 | 3 | Warm-opener angle: reference the session or event | trigger | Speaking at or sponsoring a security event |

Date sources: every signal needs a `date_source` of `ats` (employer job board/API), `page` (date printed on the employer page), `press` (dated article) or `observed` (page observations with no printed date: trust_gap, vendor_list, competitor_trust_center; date = fetch date). Aggregator dates (Indeed, LinkedIn, Glassdoor) are not accepted. Scoring: a signal counts once per company. Points are summed and capped at 30 by `scripts/signals/score_signals.py`, which reads this table, so edit points and windows here only.

## Combined signals (bonus points)
Two signals together are stronger than their sum. When every required signal is among the company's scored signals, the bonus is added before the cap of 30. The script reads this table.

| ID | Requires | Bonus | Label | Meaning |
|---|---|---|---|---|
| unblocked_deal | funding;upmarket | 4 | Funded and selling to enterprise | Recent funding plus an enterprise move: the first big security review is near |
| audit_pain | hire_grc;framework_in_progress;tool_in_job | 4 | Audit pain: hire, framework and a competitor tool | A compliance hire, framework work and a competitor tool in a posting: a consolidation or switch play |
| program_build | hiring_burst;new_leader | 4 | New leader building a team | A new security or GRC leader plus several hires: the stack is being chosen now |

## Why now: trigger and context signals (2026-11-25, user request)
Every account needs a reason to be contacted now. The `Type` column splits the signals:
- **trigger**: a dated event that happened inside its window (a hire, a new leader, a funding round, a new framework, a regulatory event, a competitor sunset, an AI launch, an enterprise move, a questionnaire-heavy role). It answers "why now".
- **context**: a static observation with no event date (trust-center vendor, trust gap, subprocessor list, a tool named in a job post). It answers "is this a fit", never "why now".
Rules, all enforced by scripts: (1) a trigger earns full points when it is 30 days old or less and half (rounded up) after that; context signals earn full points. (2) Tier A needs at least one scored trigger; without one the account is capped at B ("good fit, no reason to call now"). (3) The observed fact for outreach must come from a trigger signal. (4) Stage 3 checks the triggers for every row, not only high scorers: `ats.py` finds hiring_burst, framework_in_progress and the first_compliance_owner candidate for free; Clay or Sumble people records give new_leader and the first_compliance_owner check; Sumble signals and the funding providers give funding, acquisition and tool_change; Sumble events give conference; news searches cover reg_event, ai_launch and competitor_sunset.

## Tech stack
- **Positive (integrates cleanly, evidence automation fit):** AWS, GCP, Azure, Okta, Google Workspace, Microsoft Entra, GitHub, GitLab, Jira, Slack, Rippling, Gusto, BambooHR, Workday, Salesforce, HubSpot, CrowdStrike. [source: https://drata.com/products/integrations, assumption on exact list]
- **Competitor tech (displacement):** Vanta, Secureframe, Sprinto, Hyperproof, Scrut, Thoropass, OneTrust, LogicGate, Archer, AuditBoard, Conveyor, Whistic. Detect via Sumble and job posts.
- **Own product (existing customer, exclude):** SafeBase, Drata. Detect via trust.<domain> branding and Sumble. [source: https://drata.com/customers, "SafeBase by Drata"]
- **Negative:** no cloud or SaaS footprint (mostly on-prem legacy), or an in-house custom GRC build with a large team.

## Observed-fact rule
One verifiable fact per account, with a URL and the date seen. No solid fact means no draft.
