# Pipeline contract
All files in `runs/<run-id>/`. CSV, UTF-8, one row per company unless noted. Keep prior columns; each stage appends.

| Stage | File | Adds columns |
|---|---|---|
| S strategy (optional) | 00a_segment.md, 00b_thesis.md | markdown, no CSV columns; validated by `scripts/strategy/check_strategy.py` (candidate table with scored criteria and arithmetic, sourced numbers, proof limited to the positioning.md proof table). Run with `/gtm-thesis <run-id>`; stage 1 reads 00a_segment.md when present |
| 0 lookalike (optional) | 00_win_profile.json/.md, lookalike_page.json, 01a_lookalikes.csv | no change to stage 1 columns; lookalike_page.json is an extra candidate page (lane `lookalike`) that discovery merges, and its `source_ref` ends `lookalike of <won domain> (score N): <traits>`. Input is `private/closed-won.csv` (gitignored) |
| 1 discovery | 01_candidates.csv | company_name, domain, linkedin_url, industry, hq_location, employee_count, source, source_ref |
| 2 cleanup | 02_clean.csv + 02_dropped.csv | (02_dropped: domain, reason) ; dedupe_key=normalized domain; adds canonical_domain |
| 3 signals | 03_signals.csv | tech_stack, must_have_tech_hits, competitor_tech, own_product_tech, signal_list, signals_checked, signal_score, observed_fact, observed_fact_signal, observed_fact_url, evidence_notes |
| 4 persona | 04_personas.csv | persona_status (VERIFIED/UNVERIFIED/RESEARCH_HOLD), persona_role (PRIMARY/SECONDARY/blank), person_name, title, role_start, employment_sources, person_linkedin_url, email, email_source, email_status (FOUND/NOT_FOUND/SKIPPED_LOW_SIGNAL), verification_notes |
| 5 scoring | 05_scored.csv | fit_score, signal_points, persona_points, total, tier, tier_reason |
| 6 outreach | 06_drafts.csv | subject, body, fact_used, fact_url, draft_status (DRAFT/NO_DRAFT), no_draft_reason (Tier A only) |
| 7 review | 07_review.csv | decision (APPROVE/EDIT/REJECT, blank = pending), edited_subject, edited_body, reviewer_notes |

Run log: `runs/<run-id>/run.log.md` — each agent appends counts in/out, tools used, problems.

## Field formats (stages 3 and 4)
Lists are semicolon-separated. Dates are ISO `YYYY-MM-DD`. Empty means unknown, never a guess.

| Column | Format |
|---|---|
| tech_stack | `slug;slug` of all technologies detected |
| must_have_tech_hits | integer: count of technologies from the Positive list in `brain/context/signals.md` |
| competitor_tech | `slug;slug` from the Competitor tech list |
| own_product_tech | `slug;slug` of the company's own products detected (Loopster). Non-empty means an existing customer: cleanup and scoring should exclude the account |
| signal_list | `signal_id|YYYY-MM-DD|url|date_source;...` using the ids in the signals table; date_source is ats, page, press or observed (aggregator dates are rejected) |
| signals_checked | `id;id` of every signal id the agent actually checked, hits or not; unchecked ids are reported so scores are never silently understated |
| signal_score | integer 0-30, computed by `scripts/signals/score_signals.py`, never by hand |
| observed_fact / observed_fact_signal / observed_fact_url | one sentence / the signal id it comes from (must be among the scored signals) / the URL that proves it; all filled or all blank. The script clears a fact whose signal was dropped |
| evidence_notes | free text: arithmetic, dropped stale signals, tool failures for this company |
| persona_role | PRIMARY or SECONDARY from the "Role in deal" line of the matched persona file; blank for RESEARCH_HOLD |
| person_linkedin_url | the person's LinkedIn profile. Stage 1's `linkedin_url` is the company page; the two must never share a column |
| role_start | `YYYY-MM` the person started this role, from a provider or page; required for VERIFIED |
| employment_sources | integer count of independent sources showing the person in this role today (providers count separately; same provider twice counts once) |
| email_status | FOUND (provider returned it), NOT_FOUND, or SKIPPED_LOW_SIGNAL (signal_score below the gate) |
| email_source | provider name (clay, sumble, firecrawl:<provider>, treg:<provider>); required when email is filled. For Treg, name the underlying provider and record the endpoint, retrieval date and source evidence in verification_notes |

**Persona rules that scoring and outreach depend on:** VERIFIED means employment confirmed today by at least one source (two when `role_start` is under 6 months ago, because fresh job changes are where data lags), title matches a persona file, and the email came from a provider. Outreach uses VERIFIED rows only. Paid email lookups run only when `signal_score >= 8` (default gate, set in the persona agent).

**Why-now (2026-11-25, no column changes):** `signals.md` marks each signal `trigger` or `context`. Stage 3 weights triggers by age, stage 5 caps Tier A at B without a scored trigger, stage 6 requires `observed_fact_signal` to be a trigger. All derived from existing columns (`signal_list`, `observed_fact_signal`).

**Contacts (2026-11-25):** stage 4 also writes `04_contacts.csv`, up to 3 people per company: `contact_rank` (1-3), `domain`, `company_name`, `observed_fact_signal`, then the stage 4 person columns. Rank 1 is the lead and equals the row in `04_personas.csv`, so stages 5-7 are unchanged. Outreach drafts for ranks 2-3 are not generated yet.

**Messaging (2026-11-26):** stage 6 now writes one draft per prospect (each ranked contact in `04_contacts.csv` with a provider email), from the brain plus company research, validated by `scripts/outreach/author_copy.py`. `06_drafts.csv` adds two optional columns: `contact_rank` and `draft_notes` (pattern, angle, context read, claims needing human confirmation). Existing columns unchanged. An approved offer is no longer required to draft; a human still reviews every draft.
