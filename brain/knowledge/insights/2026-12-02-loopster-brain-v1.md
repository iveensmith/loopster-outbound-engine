# Loopster brain v1 from public research
Status: emerging · 2026-12-02 · source: GTM Alpha Advisor research on loopster.ai and related pages

**What was added:** company, ICP, 19 signals, 4 personas, positioning, voice, 5 competitor notes and a ranked GTM alpha list, all from public pages. No customer data was available; all tiers, weights and windows are [assumption].
**Code that still assumes the previous (compliance) market and must be re-pointed before a real run:**
1. `scripts/scoring/score_accounts.py`: excludes industries matching "agency|agencies|staffing" and any company under 10 FTE, and hard-codes size bands (100-999 earns 15). Loopster's core ICP is agencies of 2-50 people.
2. `scripts/persona/persona_rules.py`: returns no match for titles containing gtm, go-to-market, sales, revenue or marketing unless the persona file is named `sales-revops-leader`, so GTM engineers, growth and RevOps leaders would be blocked.
3. `scripts/signals/ats.py` and `trust.py`: detect GRC and trust-center signals; the new signal ids (`hire_gtm_engineer`, `hiring_burst`, `credit_pain` and others) have no detector yet.
4. `.claude/agents/3-signals.md`, `2-cleanup.md`, `6-outreach.md`, `6b-copy-review.md`: instructions and exclusion URLs still describe the previous company.
5. Tests and fixtures assume the old brain and will fail until updated.
**Open questions for the owner:** real customer domain list, trial terms and API limits (Loopster's pages disagree), target segment mix and quota, sales-assisted motion, and whether the pipeline should use Loopster's own API for data.
