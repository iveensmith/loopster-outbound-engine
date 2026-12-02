---
description: Choose a segment, define its buyer and problem, and write the campaign thesis. Usage /gtm-thesis <run-id> <notes, e.g. "agencies only">
---
Run id and notes: $ARGUMENTS

This is the strategy half of the pipeline. It writes no outreach and sends nothing. Invoke these subagents ONE AT A TIME, passing the run id and any notes:

1. gtm-segment -> `runs/<run-id>/00a_segment.md`
2. gtm-thesis -> `runs/<run-id>/00b_thesis.md` (only after step 1 passes the check)

After each step run `python3 scripts/strategy/check_strategy.py runs/<run-id>`. If it reports problems, send the file back to the same agent once with the exact problem list; if it still fails, stop and report. Check first that `brain/AGENTS.md` exists and that `icp.md`, `positioning.md` and `case-studies.md` have no `TODO`; if any remain, list them and stop.

**STOP HERE.** Print: the chosen segment and its Total with the runner-up, the buyer, the point of view, the economic claim and its label, what proof is missing, and the two file paths. Then say that `/gtm-run <run-id> <target>` builds the lead list for the chosen segment (stage 1 reads `00a_segment.md` when it exists). Do not start the outbound stages yourself.
