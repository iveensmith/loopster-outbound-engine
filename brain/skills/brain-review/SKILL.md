---
name: brain-review
description: Weekly health check of the brain. Use weekly or before a pipeline run.
---
# brain-review
**Reads:** everything
**Outputs:** Report in outputs/brain-review/YYYY-MM-DD.md

## Steps
Find stale files, TODOs, broken links, orphaned notes, facts duplicated across files, contradictions, and claims with no source tag. Propose fixes; do not apply them unasked.

## Learn Loop (always last)
1. Ask the user what they changed or disliked, if present.
2. Record durable lessons as a dated note in `knowledge/insights/` (status: emerging; validated after two separate sources). Do not edit `context/` directly; propose the change.
3. If the user calls the output excellent, save it to `examples/brain-review/`.
4. Append one line to `knowledge/log.md`: date, skill, what changed.
Never turn a one-off preference into a permanent rule without confirming.
