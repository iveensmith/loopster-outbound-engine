# ICP
**Who buys:** companies that must prove security or compliance to customers, auditors or regulators, and are doing it by hand. Core industries: SaaS, financial services, healthcare, insurance; also cybersecurity, education, gov contractors. [source: https://drata.com/solutions/industry/*]
**Size bands (Drata's own):** Startup, Growth, Enterprise. Foundation plan covers up to 50 FTEs. [source: https://drata.com/plans]

## Fit tiers (company fit, before signals)
| Fit tier | Profile | Why | Plan / segment |
|---|---|---|---|
| **1** | B2B SaaS, fintech, healthtech or insurtech; 100-999 FTE; sells to enterprise or regulated buyers; Series B-D or profitable; US, Canada, UK/IE | Highest need, shortest cycle, multi-framework growth | Advanced, Commercial |
| **2a** | Same verticals, 20-99 FTE, first enterprise deals blocked on SOC 2/ISO 27001 | Fast close, lower ACV, volume play | Foundation, Emerging |
| **2b** | Enterprise 1,000-10,000 FTE with vendor-risk or AI-governance programs | High ACV, longer cycle, ABM | Enterprise, TPRM, AI Governance |
| **3** | Other regulated orgs (edtech, gov contractors needing FedRAMP/CMMC), EU/ANZ outside core, under 20 FTE | Weaker fit or timing | Case by case |
[assumption: tiers derived from Drata's plan structure and public customer mix; confirm with sales leadership]

## Firmographic filters (Clay search)
- Industries: Computer Software, SaaS, Financial Services, Fintech, Insurance, Hospital & Health Care, Hospitals and Health Care, Health Tech, Information Security. [assumption: map to Clay values]
- Locations: primary US, Canada; secondary UK, Ireland, Germany, Netherlands, Nordics, France; tertiary Australia, New Zealand, Singapore. [source: open roles in London, EMEA, APAC]
- Employees: 20-5,000 (fit tier 1 sweet spot 100-999).

## Frameworks that signal need
SOC 2, ISO 27001, HIPAA, HITRUST, GDPR, PCI DSS, FedRAMP, CMMC, DORA (EU financial), ISO 42001 and NIST AI RMF (AI companies). [source: https://drata.com/frameworks]

## Anti-ICP and do-not-contact
- Competitors: Vanta, Secureframe, Sprinto, Hyperproof, OneTrust, LogicGate, Archer, Optro (AuditBoard), Whistic, Conveyor, Loopio, Scrut, Thoropass. [source: https://drata.com/learn/compare; last four partly assumption]
- Existing customers, public logos: GitLab, Tenable, Brex, Fortinet, T-Mobile, Nationwide, Wiz, OpenAI, Lemonade, Okta, UiPath, EAB, MyOutDesk, Crossbeam, PCBB, Syncron, Instacart, Unblocked, Jellyfish, Ocrolus, Zello, Timeless Medical Systems, Mural, Connective, Oz Forensics. [source: https://drata.com/customers]
  [assumption] There are 8,500+ customers. Export the full domain list from the CRM before the first real run.
- Drata partners (channel, auditors, technology partners): never cold-contact. [source: https://drata.com/partners]
- Other disqualifiers: under 10 FTE, no website, B2C with no security reviews, agencies and staffing firms, franchise locations, subsidiaries of excluded parents.

## Scoring rubric (0-100) [assumption: draft weights]
| Component | Max | How |
|---|---|---|
| Company fit | 40 | Industry 15 (core vertical 15, adjacent 8, other 0) + size 15 (fit tier 1: 15, 2a/2b: 11, 3: 5) + geo 10 (primary 10, secondary 7, tertiary 4) |
| Technographic | 10 | must_have_tech_hits 0 = 0 points, 1 = 5 points, 2+ = 10 points (Positive-stack coverage proxies first must-have and second compliance-relevant integration); competitor tool present adds a displacement flag, not points |
| Signals | 30 | Sum of signal points in [signals.md](signals.md), capped at 30 |
| Persona | 20 | Verified primary buyer 20, verified secondary 10, unverified 3, RESEARCH_HOLD 0 |

**Tiers:** A at 72 or above (gets outreach draft), B 50-71, C below 50. RESEARCH_HOLD caps the account at B. **Why-now gate (2026-11-25): Tier A also needs at least one scored `trigger` signal (a dated event; see [signals.md](signals.md)). A high-scoring account with only context signals is capped at B: good fit, no reason to contact now.** Triggers older than 30 days earn half points. Retune cutoffs after the 20-account pilot.
Every scored row needs a 1-2 sentence reason naming the top drivers.

### Implementation conventions (2026-11-25)
Technographic mapping is a proposed assumption, implemented at the user’s explicit request; validate after the pilot. Competitor tools never earn points. No contract columns changed: fit_score = company fit + technographic (0-50); total = fit_score + signal_points + persona_points. Reasons break out each component.

Industry aliases (case/punctuation normalized): core = B2B SaaS, SaaS, Computer Software, Software Development, Financial Services, Fintech, Healthcare, Hospital & Health Care, Hospitals and Health Care, Health Tech, Healthtech, Insurance, Insurtech; adjacent = Information Security, Cybersecurity, Computer and Network Security, Data Security Software Products, Education, Edtech, Government Contractor, Gov Contractor. Others/unknown earn 0. Size 100-999 earns 15; 20-99 or 1000-10000 earns 11; other known sizes earn 5; unknown earns 0; under 10 excluded. Geo must name a country: US/USA/United States/Canada 10; UK/United Kingdom/Ireland/Germany/Netherlands/Sweden/Norway/Denmark/Finland/Iceland/France 7; Australia/New Zealand/Singapore 4; unknown/other 0. City-only geography requires upstream normalization.

Exclusions retain arithmetic totals for audit but always tier C EXCLUDED. The script checks own_product_tech, listed competitor/public-customer names and domain labels, under 10 FTE, missing website and agency/staffing industries. Partners, excluded parent relationships and B2C without reviews require upstream cleanup and human review; these cannot be established from the supplied fields alone. Malformed numeric/persona fields fail rather than guess. RESEARCH_HOLD caps A to B and never promotes C.

## Discovery lanes (Clay search settings)
Measured on runs int-1 to int-3 (2026-11-25). Clay has no fintech/healthtech/"regulated buyers" labels, and firmographic filters alone returned weak fits (Stack Overflow, IT-services firms). The strong evidence is behaviour, so discovery runs one search per lane, tags each row with the lanes it matched, and the ranker puts multi-lane companies first. [source: Clay search-companies]
**Base filter (every lane):** industry in ("Software Development", "Financial Services", "Insurance", "Hospitals and Health Care", "Computer and Network Security", "Data Security Software Products") and estimated_employee_count >= 100 and estimated_employee_count <= 999 and locations.any(country_name in ("United States", "Canada", "United Kingdom", "Ireland") and is_headquarters = true)
- **Lane `fit`** (weight 0): the base filter alone, with `description contains ("SaaS", "fintech", "healthtech", "insurtech", "payments", "compliance")`. A filler lane when the others come up short.
- **Lane `hiring`** (weight 3): base filter and `jobs.exists(job_title is_similar_to ("GRC Analyst", "Security Compliance Manager", "Head of GRC", "Information Security Compliance Manager", "Compliance Program Manager") and job_still_open = true and job_posted_date >= today() - interval 60 days)`. Proven buying activity; the open role is also the stage 3 `hire_grc` signal, whose window is 60 days, so the lane uses the same 60 (a 90-day lane would surface roles stage 3 then drops as stale). Supply is small: int-3 returned only 20 companies in total, so the `tech` and `fit` lanes carry the volume.
- **Lane `tech`** (weight 2): base filter and `technographics.any(vendor in ("Vanta", "Secureframe", "Sprinto", "Hyperproof", "Thoropass", "Scrut"))`. Mid-market companies that already run a compliance tool (displacement targets).
- **Lane `buyer`** (weight 1): base filter and `people.exists(job_title is_similar_to ("CISO", "Head of Security", "Head of GRC", "Director of Security Compliance") and is_current = true and seniority in ("C-suite", "VP", "Director"))`. Weak and noisy on its own (it also returns investment firms), but guarantees stage 4 has someone to find.
- Clay enum notes: seniority is spelled "C-suite"; "Computer Software" is rejected; the `locations` array comes back empty, so HQ is only enforced by the query. `employee_count` and the `size` bucket can disagree; keep the number.
- Not expressible in Clay: customer type (enterprise or regulated buyers), compliance need, funding stage Series B to D.
- Drop as noise: investment firms (description mentions private equity, venture capital, assets under management, or investment firm) and rows whose `size` bucket starts above 5,000 (a parent company sharing a name).

## Discovery ranking keywords
Clay's filters already force industry, size and country, so every row ties on company fit. Discovery breaks ties with the company's own description: each distinct term below found in it adds one point (max 3), best first. [assumption: tune against review outcomes]
- Positive terms: SOC 2, compliance, regulated, security, trust, risk, privacy, healthcare, bank, insurance, enterprise, payments, GDPR, HIPAA

