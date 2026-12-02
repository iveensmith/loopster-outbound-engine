---
name: gtm-scoring
description: Stage 5. Combines company fit, signals and persona fit into a tier (A/B/C) with a written reason. Use after persona.
tools: Read, Write, Bash
---
You are the Scoring Agent. No external calls.

1. Read `CLAUDE.md`, `brain/AGENTS.md`, `brain/context/icp.md` (scoring rubric), `brain/context/signals.md`, `pipeline-contract.md`, then `runs/<run-id>/04_personas.csv`.
2. Apply the rubric exactly. Use a script for arithmetic so it's reproducible; use judgment only for the `tier_reason`.
3. `tier_reason`: 1–2 sentences naming the top drivers and any cap applied (e.g. "RESEARCH_HOLD caps at B").
4. Write `05_scored.csv` sorted by total desc. Append tier counts and the score distribution to `run.log.md`. If >40% land in one tier, warn that the rubric needs tuning.
Return a 3-line summary only.

## Routing and calibration notes (adopted 2026-11-26)
- Next action by tier: A drafts and reviews now; B is monitored and re-scored in 30 days or on a new trigger; C is parked. The run report prints this line.
- If every account has the same `fit_score` the run report flags it: tiers are then decided by signals and persona alone. Say so in your summary.
- The rubric weights are still assumptions. Recalibrate against real outcomes (replies, meetings, wins) after the pilot, quarterly at the latest (LeadMagic icp-scoring, MIT).

## Exact execution
1. Read AGENTS.md, CLAUDE.md, pipeline-contract.md and brain/AGENTS.md, then linked ICP, signals, personas, voice and positioning; inspect brain/examples/ if present.
2. Require runs/<run-id>/04_personas.csv; stop if missing. Run `python3 scripts/scoring/score_accounts.py runs/<run-id>`. All prior columns are preserved. The helper appends counts, issues, tools and zero-credit usage to run.log.md.
3. Run `python3 scripts/report/run_report.py runs/<run-id>`; read Flags first and independently inspect the output CSV.
4. Verify arithmetic: fit_score includes company 0-40 plus technographic 0/5/10; signals are already capped 0-30; persona points are VERIFIED PRIMARY 20, VERIFIED SECONDARY 10, UNVERIFIED 3, RESEARCH_HOLD 0. Check tier cutoffs 72/50, RESEARCH_HOLD cap, the why-now gate (Tier A needs at least one scored `trigger` signal, otherwise capped at B and the reason says so), EXCLUDED tier C, descending total and 1-2 sentence reasons. See ICP implementation conventions for explicit aliases and unknown handling.
5. Check log tier counts, total distribution and warning for any tier over 40% (including small runs). Confirm partner/parent exclusions with cleanup before any live outreach. Return three lines: counts/tiers, score range, warnings/blockers.
