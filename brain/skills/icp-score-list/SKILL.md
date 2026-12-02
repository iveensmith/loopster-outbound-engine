---
name: icp-score-list
description: Score a CSV of companies against the ICP rubric. Use for ad hoc lists outside the full pipeline.
---
# icp-score-list
**Reads:** context/icp.md, context/signals.md
**Outputs:** Scored CSV in outputs/scored/ with tier and a 1-2 sentence reason per row

## Steps
Apply the 0-100 rubric exactly with a script. Warn if more than 40% land in one tier.

## Learn Loop (always last)
1. Ask the user what they changed or disliked, if present.
2. Record durable lessons as a dated note in `knowledge/insights/` (status: emerging; validated after two separate sources). Do not edit `context/` directly; propose the change.
3. If the user calls the output excellent, save it to `examples/icp-score-list/`.
4. Append one line to `knowledge/log.md`: date, skill, what changed.
Never turn a one-off preference into a permanent rule without confirming.
