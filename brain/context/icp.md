# ICP
**Who buys:** GTM and lead-generation agencies and the lean teams that do outbound for themselves: companies that build lists, enrich contacts and run sequences at volume, and feel the cost of per-credit data. Loopster says it is built "for GTM agencies and SMB teams" and for GTM engineers who build with the API and MCP. [source: https://loopster.ai FAQ and /agencies]
**Size bands:** agencies 2-50 people; in-house GTM teams at B2B startups and SMBs 10-200 people; enterprise RevOps is out (Loopster itself says Clay fits enterprise RevOps better). [source: https://loopster.ai/vs/clay; bands are [assumption]]

## Evidence and interpretation (Iconic GTM Brain import, 2026-12-02)
Buying-trigger intent is inferred, not verified. The Brain supplies no validated employee-count, revenue or geography cutoffs, so every band below is an [assumption]. Heads of Sales and VPs of Sales appear in Loopster's demo prospect lists; that is illustrative demo data and does not establish them as confirmed buyers. G2 positions Loopster for small and medium-sized businesses that need lead generation and enrichment (medium confidence); agency and GTM-engineer fit is high confidence (testimonials from SalesCaptain, Understory, Workflows, Scalantec and Prospeqt). Raw copy: knowledge/imports/iconic-gtm-brain-2026-12-02/ICP.md.

## Fit tiers (company fit, before signals)
| Fit tier | Profile | Why | Likely plan |
|---|---|---|---|
| **1** | GTM, outbound or lead-gen agency, 5-50 people, runs lists for several clients, uses Clay or another credit-based tool, sends through HeyReach, Instantly or Smartlead | Highest data spend per head, margin pressure, client workspaces on Unlimited | Scale, Unlimited |
| **2a** | Small agency or freelancer collective, 2-4 people, or a GTM engineer building for a few clients | Fast self-serve start, lower ACV, volume and affiliate-friendly | Launch |
| **2b** | In-house outbound team at a B2B startup or SMB, 10-200 people, with a GTM engineer, RevOps or growth lead and a tool or data bill | Same pain, single workspace | Launch, Scale |
| **3** | Enterprise RevOps, B2C, solo hobbyists, sales teams with no outbound motion | Weak fit or timing | Case by case |
[assumption: tiers derived from Loopster's pricing, agency page and testimonials; confirm with the owner]

## Firmographic filters (Clay search)
- Industries: Marketing Services, Advertising Services, Business Consulting and Services, IT Services and IT Consulting, Software Development. [assumption: map to Clay values]
- Locations: primary US, Canada, UK, Ireland; secondary Western Europe, Estonia, Nordics, Australia, New Zealand, Israel, UAE; tertiary elsewhere. Loopster is based in Estonia and prices in USD; data coverage by country is not published. [assumption]
- Employees: 2-200 (tier 1 sweet spot 5-50).

## Signals of need
Outbound at volume, credit-based data tools (Clay and similar), a sending stack (HeyReach, Instantly, Smartlead), GTM engineering hires, client growth, public complaints about credits or pricing. See [signals.md](signals.md) and [signals-alpha.md](signals-alpha.md).

## Anti-ICP and do-not-contact
- Competitors: Clay, Freckle, MoltSets, Cargo, Bitscale, Databar, Floqer, Deepline, pipe0, Oxygen, ZoomInfo. [source: loopster.ai FAQ names Clay, Freckle, MoltSets; the rest from third-party Clay-alternative lists 2026-12-02; last seven partly assumption]
- Existing customers, public logos: SalesCaptain, Understory, Workflows, Scalantec, Prospeqt. [source: https://loopster.ai testimonials]
  [assumption] Customer count is unpublished. Export the real customer and trial-account domains from the CRM or billing before the first real run.
- Partners (Loopster's parent, integration vendors and affiliates; never cold-contact): HeyReach, Instantly, Smartlead, Upscale Outreach, Findymail, Icypeas, FullEnrich, BetterContact, Wiza, Surfe, Aviato, Blitz, AI Ark, Up2Data, Reverse Contact, PredictLeads, Kitt, Reoon, ClearoutPhone, Apify, MillionVerifier, Forager, Pipecorn, Signaliz, GetLeads. [source: https://loopster.ai/integrations]
- Excluded industry words: staffing, recruiting, recruiter, recruitment, talent solutions, talent partner, talent acquisition. They apply to the industry label and, in discovery, to the company description. [source: assumption; loopster-1 pilot found staffing firms in the hiring lane]
- Other disqualifiers: under 2 people, no website, B2C with no outbound motion, subsidiaries of excluded parents, anyone on an affiliate or partner agreement.
- Not in scope: agencies are the PRIMARY ICP here, so the earlier "agencies and staffing firms" disqualifier must not be applied. Staffing and recruiting firms stay out.

## Scoring rubric (0-100) [assumption: draft weights]
| Component | Max | How |
|---|---|---|
| Company fit | 40 | Industry 15 (core 15, adjacent 8, other 0) + size 15 (agencies 5-50 and in-house 10-200: 15; 2-4 or 51-200: 11; other known: 5) + geo 10 (primary 10, secondary 7, tertiary 4) |
| Technographic | 10 | positive-stack hits 0 = 0 points, 1 = 5 points, 2+ = 10 points; a competitor tool (Clay and similar) is a displacement flag, not points |
| Signals | 30 | Sum of signal points in [signals.md](signals.md), capped at 30 |
| Persona | 20 | Verified primary buyer 20, verified secondary 10, unverified 3, RESEARCH_HOLD 0 |

**Tiers:** A at 72 or above, B 50-71, C below 50. RESEARCH_HOLD caps the account at B. **Why-now gate: Tier A also needs at least one scored `trigger` signal. A high-scoring account with only context signals is capped at B.** Triggers older than 30 days earn half points. Outreach drafts are produced for every verified, relevant, non-excluded contact in all tiers (user rule 2026-12-01); tiers prioritise, they do not gate drafting. Every scored row needs a 1-2 sentence reason naming the top drivers.

### Implementation conventions
Industry aliases (case/punctuation normalized): core = Marketing Services, Advertising Services, Business Consulting and Services, IT Services and IT Consulting, Software Development, Computer Software, SaaS, B2B SaaS; adjacent = Financial Services, Fintech, Information Services, Technology Information and Internet, Internet Marketplace Platforms. Others/unknown earn 0. Size 5-50 earns 15; 2-4 or 51-200 earns 11; other known sizes earn 5; unknown earns 0; under 2 excluded. Geo must name a country: US/USA/United States/Canada/UK/United Kingdom/Ireland 10; Germany/Netherlands/France/Spain/Italy/Sweden/Norway/Denmark/Finland/Estonia/Australia/New Zealand/Israel/United Arab Emirates 7; Singapore/India/Poland/Portugal/South Africa/Brazil/Mexico 4; unknown/other 0. City-only geography requires upstream normalization.
[assumption] Several of these thresholds are hard-coded in scripts/scoring/score_accounts.py (size bands, the under-10 exclusion, the agency exclusion). They must be changed to read this file before a real run.

## Discovery lanes (Clay search settings)
These lanes are drafted from Loopster's pages and have not been measured. [assumption: validate on a first small run]
**Base filter (every lane):** industry in ("Marketing Services", "Advertising Services", "Business Consulting and Services", "IT Services and IT Consulting", "Software Development") and estimated_employee_count >= 2 and estimated_employee_count <= 200 and locations.any(country_name in ("United States", "Canada", "United Kingdom", "Ireland", "Germany", "Netherlands", "France", "Spain", "Australia") and is_headquarters = true)
- **Lane `fit`** (weight 0): the base filter alone, with `description contains ("outbound", "lead generation", "cold email", "LinkedIn outreach", "appointment setting", "demand generation", "go-to-market", "GTM")`. A filler lane when the others come up short.
- **Lane `hiring`** (weight 3): base filter and `jobs.exists(job_title is_similar_to ("GTM Engineer", "Growth Engineer", "Revenue Operations", "Sales Operations", "Outbound Specialist", "SDR", "Lead Researcher") and job_still_open = true and job_posted_date >= today() - interval 60 days)`. Open GTM roles are also the `hire_gtm_engineer` and `hiring_burst` signals (window 60 and 45).
- **Lane `tech`** (weight 2): base filter and `technographics.any(vendor in ("Clay", "HeyReach", "Instantly", "Smartlead", "Apollo"))`. Companies already running a credit-based data tool or a sending stack. [assumption: confirm these vendor names exist in Clay's technographics]
- **Lane `buyer`** (weight 1): base filter and `people.exists(job_title is_similar_to ("Founder", "GTM Engineer", "Head of Growth", "Head of Outbound") and is_current = true)`. Weak and noisy on its own; guarantees stage 4 has someone to find.
- Clay enum notes: carry over from earlier runs: seniority is spelled "C-suite"; the `locations` array can come back empty so HQ is only enforced by the query; keep the numeric `employee_count` when it disagrees with the `size` bucket.
- Drop as noise: investment firms and rows whose `size` bucket starts above 5,000.

## Discovery ranking keywords
Clay's filters already force industry, size and country, so most rows tie on company fit, and the pilot (loopster-1) showed lane evidence alone returns off-ICP companies (any firm with an open sales role). Discovery therefore ranks by the company's own description first: each distinct term below found adds one point (max 3), and that outranks lane weight; lane weight, then company fit, break ties. [assumption: tune against review outcomes]
- Agency terms: agency, agencies, consultancy, done-for-you, managed service, fractional, outsourced, studio, appointment setting. A description naming one of these scores +2 (an agency is the primary ICP; a platform vendor with the same keywords is closer to a competitor or partner).
- Positive terms: outbound, lead generation, cold email, LinkedIn, GTM, go-to-market, appointment setting, Clay, SDR, demand generation, revenue operations, enrichment, business development, prospecting, sales automation
