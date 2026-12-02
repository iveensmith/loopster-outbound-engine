# IGNITE S2: acting as Loopster's GTM team
Challenge: choose a segment, define the buyer and problem, build a campaign thesis, show the targeting. This repo is a working multi-agent outbound engine for Loopster (loopster.ai). It drafts emails and stops at a human review gate; nothing is sent. It is an unaffiliated practice project built from public information, and every claim is tagged with a source or marked as an assumption.

## 1. Choose a segment
GTM, outbound and lead-generation agencies of 5-50 people that run Clay tables for several clients and send with HeyReach, Instantly or Smartlead. Why: Loopster is built for them, all five public testimonials come from agency or GTM-engineering seats, and Clay's March 2026 pricing change gives them a live reason to look. Full reasoning and what is out of scope: [campaign thesis](brain/context/campaign-thesis.md) and [ICP](brain/context/icp.md).

## 2. Define the buyer and the problem
The founder or owner signs; the GTM engineer builds and champions. What they care about: margin per client, predictable cost, build speed. What is broken: usage metered on two meters, per-lookup data costs, row caps, UI-bound builds. Personas with verification rules: [brain/context/personas/](brain/context/personas/).

## 3. Build a campaign thesis
- **Point of view:** an agency's margin is decided by what a booked meeting costs, and metered data makes that cost unknowable. A flat fee with included contact data and an API/MCP turns the biggest unknown into a fixed line.
- **Economic story (labelled as an illustration):** Clay Growth at $495 a month per client account versus Loopster Unlimited at $1,299 flat: break-even at about three client accounts if each client needs its own Clay plan; if all clients share one Clay account, the case rests on forecasting and build speed, not price.
- **Proof:** five attributed testimonials and a G2 snapshot, all marked as quotes, not metrics; none is used in the emails without the customer's approval. We state plainly that no customer revenue or time-saved figures exist.
Detail and sources: [campaign thesis](brain/context/campaign-thesis.md), [positioning](brain/context/positioning.md), [case studies](brain/context/case-studies.md).

## 4. Show your targeting: a lead list built from real-world signals
Every stage is an agent whose output is checked by a script, and every signal has a date, a public source and points.

1. **Find:** Clay company search in four lanes (open GTM roles, Clay/HeyReach/Instantly stack, buyer titles, agency language). Ranking puts the company's own description first ("outbound", "lead generation", "agency", "done-for-you") and drops staffing firms and partners.
2. **Clean:** dedupe, exclude competitors, customers and partners read from Loopster's own pages.
3. **Signals:** 24 dated signals in [signals.md](brain/context/signals.md), 14 of them triggers (a GTM-engineer hire, a hiring burst, a public Clay cost complaint, a post about being stuck on a legacy Clay plan, a Clay community question, a competitor pricing change, a new agency or service, funding) and 10 context signals (a Clay partner badge, a HeyReach or Instantly sending stack, Python next to Clay in a job post, pay-per-meeting pricing with a quality promise). Free scripts read job boards and company pages; agents search for the rest. Triggers score full points for 30 days, half after that. Tier A needs a dated trigger, so a good-fit company with no reason to talk now is capped at B and never gets invented urgency.
4. **People:** up to three contacts per company, matched to persona files, verified against a provider, email from a provider only.
5. **Score:** fit 40, stack 10, signals 30, persona 20. **Write:** three-email sequence from the brain, independent reviewer, pre-send checks. **Stop:** a human approves.
How the signals were chosen: [signals-alpha](brain/context/signals-alpha.md) (GTM Alpha research on Loopster's market).

### What the pilot showed (20 companies, run `loopster-4`)
| Stage | Result |
|---|---|
| Discovery to cleanup | 20 found, 19 kept |
| Signals | 3 of 19 companies score above 0; none has a dated trigger |
| Contacts | 30 found, 10 verified with a provider email |
| Tiers | 9 in B, 10 in C, none in A (no trigger) |
| Drafts | 5 sequences; independent review scores them 24 to 25 of 30 (one send-level, four one fix away: vague "interested?" asks); one contact flagged as a possible wrong person; 3 verified contacts judged not a fit |
Honest read: the targeting finds the right kind of company (agencies, Clay partners), but small agencies leave few dated public footprints, so the trigger checks mostly came back empty and the emails rely on published capabilities, not on company-specific news. The next improvement is richer seed sources (Clay's partner directory, HeyReach partner pages, public Clay community threads) and more dated evidence per account.

## Run it
```bash
python3 -m unittest discover -s tests        # 157 tests
/gtm-run <run-id> 20                         # Claude Code command: runs stages 1-6 and stops at review
```
Run data lives in `runs/` and is never committed. Rules every agent follows: [CLAUDE.md](CLAUDE.md). File contract: [pipeline-contract.md](pipeline-contract.md).
