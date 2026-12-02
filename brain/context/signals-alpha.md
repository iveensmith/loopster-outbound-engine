# Signal alpha (ranked)
Built with the GTM Alpha method: data most competitors do not use, publicly findable, and tied to an action. Rank is by uniqueness, impact, feasibility. [assumption: hypotheses to test in the pilot]

## A. Web scraping (Claygent or Firecrawl)
1. **Trust page "request report" gate.** Find trust/security pages that make visitors email for SOC 2 or pentest reports. Source: company site, /security, /trust. Stage: REACH. A manual process is the exact pain a Trust Center removes.
2. **Competitor-hosted trust center.** Detect trust.<domain> served by Vanta, SafeBase-like, Conveyor, or Whistic. Source: DNS/CNAME and page footer. Stage: FIND. Names who to displace and gives a hard fact.
3. **SOC 2 report date on trust page.** Extract "last audited" and report period. Stage: CONVERT. A report older than 12 months means the renewal and tooling decision is near.
4. **Compliance tool named in job posts.** Scrape careers pages for Vanta, Secureframe, Drata, AuditBoard. Stage: FIND. Shows tool and maturity without paid intent data.
5. **Questionnaire load in sales hiring.** Sales Engineer or Solutions roles mentioning security questionnaires, DDQ, RFP. Stage: REACH. Questionnaire volume is felt by sales first.
6. **First compliance owner.** Roles titled Security Compliance, GRC, or "compliance and risk" at companies with no prior GRC staff. Stage: FIND. Budget owner is being created now.
7. **"Frameworks supported" gaps.** Site lists SOC 2 only but sells in EU or healthcare. Stage: REACH. Implies ISO 27001 or HIPAA is coming.
8. **AI feature launches without governance language.** Product pages announce agents/AI but no AI policy, ISO 42001 or NIST AI RMF. Stage: FIND. Fits AI Governance.
9. **Subprocessor page length.** Count vendors listed. Stage: REACH. A long list means a large vendor-risk surface for TPRM.
10. **Customer-logo shift toward enterprise or regulated names.** Compare logo wall now vs six months ago (Wayback). Stage: CONVERT. Moving upmarket triggers security reviews.

## B. Structured sources and combinations
1. **Funding stage x headcount band** (Clay, PDL, funding providers). Series A-D with 100-999 FTE and no security leader. Stage: FIND.
2. **Job posting velocity for security/compliance roles** (Sumble, jobs providers). 2+ roles in 30 days. Stage: REACH.
3. **Tech stack x framework fit** (Sumble). AWS + Okta + GitHub + HubSpot with SOC 2 absent. Stage: FIND.
4. **Leadership change** (Clay people data). New CISO or Head of Trust within 90 days. Stage: REACH.
5. **Competitor customer churn proxy.** Companies whose job posts drop a competitor tool or add a rival. Stage: CONVERT.
6. **Regulatory calendar x industry** (DORA, HIPAA updates). Stage: FIND.
7. **Public breach or incident disclosures** (news, state AG filings). Stage: CONVERT, handle with care, never opportunistic in tone.
8. **Auditor and partner graph.** Companies using auditors in Drata's Audit Alliance. Stage: REACH. Warm referral path.

## C. Compound signals (stronger together)
- **Unblocked deal:** Series A/B + first enterprise logo + trust page without a SOC 2 report = highest-urgency Emerging/Commercial play.
- **Audit pain:** one compliance hire + 2+ frameworks on the site + competitor tool in job post = migration or consolidation play.
- **Questionnaire drag:** Sales Engineer post mentioning questionnaires + large customer base + HubSpot or Salesforce = Trust Center + AIQA play.
- **AI risk:** AI launch + AI hiring + no ISO 42001 = AI Governance play.

## D. Monitors (cadence)
- New security/GRC job posts at Tier A and B accounts: daily.
- Trust page changes (report date, gate removed): weekly.
- Funding and leadership changes: daily.
- Competitor tool mentions in new posts: weekly.
- Competitor sunsets or acquisitions: daily news watch.
