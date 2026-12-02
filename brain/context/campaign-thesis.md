# Campaign thesis: Loopster for GTM agencies
Written for the IGNITE S2 challenge "Act as their GTM team" (2026-12-02). Every number below is either published by Loopster or a third party (source tagged) or an explicit illustration (labelled). No customer result is invented.

## 1. Segment
**GTM, outbound and lead-generation agencies of 5-50 people that run Clay tables for several clients and send through HeyReach, Instantly or Smartlead.** This is fit tier 1 in [icp](icp.md). Why this segment first:
- Loopster says it is built "for GTM agencies and SMB teams" and all five named testimonials (SalesCaptain, Understory, Workflows, Scalantec, Prospeqt) speak from an agency or GTM-engineering seat. [source: loopster.ai, [case-studies](case-studies.md)]
- It has a live trigger: Clay's March 2026 plan change split one credit pool into Data Credits and Actions, and legacy plans face a forced move after 10 April 2026 if the plan changes. [source: [competitors/clay](competitors/clay.md)]
- It has a public, structured seed list: Clay's Solutions Partner directory and similar partner pages. [source: [signals-alpha](signals-alpha.md)]
Out of scope for the first campaign: enterprise RevOps (Loopster itself says Clay fits them better), recruiters and staffing firms, sales-tech vendors, and in-house teams (tier 2b, second campaign).

## 2. Buyer and problem
- **Signs the deal:** the founder or owner ([persona](personas/gtm-agency-founder.md)). **Uses it:** the GTM engineer ([persona](personas/gtm-engineer.md)), who is also the champion.
- **What they care about:** margin per client, predictable delivery cost, build speed, not being stuck in a UI.
- **What is broken today:** data and workflow usage is metered twice, so the cost of a client is hard to forecast before the work is priced; row caps (50,000 on Clay's Launch and Growth per Loopster's comparison) and per-credit data push cost up as lists grow; contact data and enrichment are billed per lookup. [source: bitscale.ai and syncgtm.com analyses, loopster.ai/vs/clay; third-party and vendor claims]
- **Likely objections:** migrating live client tables is risky; Clay has 150+ providers under one contract; the data may not be as good; sending already lives elsewhere. Answers are in [positioning](positioning.md).

## 3. Campaign thesis
**Point of view.** An outbound agency's margin is decided by what each booked meeting costs to produce, and metered data makes that cost unknowable until the invoice arrives. Loopster turns the biggest unknown into a flat line: contact data and enrichment come in the monthly fee, vendors are billed at cost and shown in dollars before a run, and everything is reachable by API and MCP, so a GTM engineer builds in code and not in a UI.

**Economic story (illustration, not a customer result).** Take Clay's published Growth plan at $495 a month and Loopster's Unlimited plan at $1,299 a month (client workspaces, data included, no per-seat charge).
- If every client account needs its own Clay Growth plan (a claim from one third-party analysis; unverified), N clients cost $495 x N a month before overages: 2 clients $990, 3 clients $1,485, 5 clients $2,475. Loopster Unlimited stays $1,299, so the break-even is about three clients, and five clients is roughly $1,176 a month less, before premium vendor lookups billed at cost on top of Loopster's fee.
- If an agency runs every client in one Clay account, the plan-fee comparison disappears, and the pitch rests on forecasting (one fixed fee) and build speed, not on a lower price. Be explicit about which case applies before quoting a number.
- Agencies price meetings at roughly $100-$500+ each, or $2K-$25K a month retainers (vendor guides, unaudited), and vendors claim 30-40% bounce rates waste the same share of volume. Data cost is a real line in that margin. [source: [signals-alpha](signals-alpha.md)]

**Proof we can honestly use.** Five attributed testimonials (quotes, not metrics): Workflows says it is "the first tool that works to protect and even increase our margins"; Prospeqt says build speed is "up at least 2x without being stuck in the UI". G2 shows 4.9 of 5 from 5 reviews (snapshot, unverified here). Loopster states it is 57% cheaper than Clay on typical lookups, as its own median over 36 lookups. Every one of these needs the customer's approval before it goes in an email, and the pilot emails use none of them. [source: [case-studies](case-studies.md), [positioning](positioning.md)]

**What we do not have:** customer revenue, time-saved or win-rate figures. Say so when asked.

## Message map (first touch, very short, buyer-focused)
| Reader | One outcome | One easy ask |
|---|---|---|
| Founder or owner | Data cost per client stops moving the bill; contact data is in the flat fee, premium vendors at cost on top | "Interested in how it works?" |
| GTM engineer | Build the tables from Claude Code or Cursor through the REST API and hosted MCP | "Want the docs?" |
| RevOps lead | One enrichment source that syncs to HubSpot, Salesforce or Attio | A question about a real RevOps concern, never an assumed problem |
