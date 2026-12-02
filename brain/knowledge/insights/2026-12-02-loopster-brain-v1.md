# Loopster brain v1 from public research
Status: emerging · 2026-12-02 · source: GTM Alpha Advisor research on loopster.ai and related pages

**What was added:** company, ICP, 19 signals, 4 personas, positioning, voice, 5 competitor notes and a ranked GTM alpha list, all from public pages. No customer data was available; all tiers, weights and windows are [assumption].
**Code re-pointed to this brain (2026-12-02):**
1. `scripts/scoring/score_accounts.py` now reads the size bands, the minimum-FTE floor and the excluded industry words from `icp.md` (agencies of 2-50 people are no longer excluded).
2. `scripts/persona/persona_rules.py` no longer has market-specific rules; a persona file can list `**Exclude title words:**` instead. GTM, growth and RevOps titles now match.
3. `scripts/signals/ats.py` detects `hire_gtm_engineer`, `hiring_burst`, `tool_in_job`, `sender_stack` and `mcp_builder`; the trust-center script was replaced by `stack_mentions.py` (`clay_user`, `sender_stack`, `mcp_builder`) and a small `web.py`. Signals that need a search or an agent read (`credit_pain`, `client_growth`, `new_offering`, `multi_client`, `data_margin`, `directory_listing`, `gtm_content`, `competitor_change`) are checked by the signals agent with Firecrawl, not by a script.
4. `scripts/cleanup/cleanup.py` reads excluded industry words from `icp.md` and uses the reason `partner` instead of a company-specific one.
5. The signals and cleanup agent prompts, the contract and the old template drafter's angles were rewritten for this market; the tests and fixtures were updated (146 tests pass).
**Open questions for the owner:** real customer domain list, trial terms and API limits (Loopster's pages disagree), target segment mix and quota, sales-assisted motion, and whether the pipeline should use Loopster's own API for data.
