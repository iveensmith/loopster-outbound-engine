---
description: Run the GTM pipeline stages 1-6, then stop at human review. Usage /gtm-run <run-id> <notes, e.g. target count>
---
Run id and notes: $ARGUMENTS

Orchestrate the pipeline by invoking these subagents ONE AT A TIME, in order, passing the run id (and any notes) to each. After each, confirm its output file exists and is non-empty before continuing; if not, stop and report.

0. Optional lookalike route: if `private/closed-won.csv` or `seeds/testimonial-customers.csv` exists, run gtm-lookalike first → 00_win_profile.json, lookalike_page.json, 01a_lookalikes.csv. It seeds from closed-won deals when present, otherwise from the agencies that give Loopster public testimonials. If neither exists, skip this step and say so in the final summary. Never block the run on it.
1. gtm-discovery → 01_candidates.csv (it merges lookalike_page.json when present)
2. gtm-cleanup → 02_clean.csv
3. gtm-signals → 03_signals.csv
4. gtm-persona → 04_personas.csv
5. gtm-scoring → 05_scored.csv
6. gtm-outreach → 06_drafts.csv, then run `python3 scripts/outreach/presend_check.py runs/<run-id>`, then gtm-copy-review → 06_scorecard.json (validate with `python3 scripts/outreach/score_review.py runs/<run-id>`). Send any draft whose verdict is "fix first", "rewrite" or "drop" back to gtm-outreach once before the gate.

First, check that `brain/AGENTS.md` exists. If not, stop and tell the user to build the brain first with the brainstarter skill. Then grep `brain/context/` for `TODO` in icp.md, signals.md, personas/, voice.md and positioning.md; if any remain, list them and refuse to start. Then count `[assumption]` tags across `brain/context/` and print the number as a warning (not a blocker); the team should confirm assumptions after the pilot.

Then create `runs/<run-id>/07_review.csv` from 06_drafts.csv (add blank `decision`, `edited_subject`, `edited_body`, `reviewer_notes`). 

**STOP HERE. This is the human review gate.** Print: counts per stage, tier breakdown, number of drafts, RESEARCH_HOLD count, and the path of 07_review.csv. Do not take any further action. Do not send anything.
