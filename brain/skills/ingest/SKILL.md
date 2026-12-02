---
name: ingest
description: Turn anything in _inbox (call transcript, deck, doc, thread) into updates to context/ and knowledge/. Use when new raw material lands.
---
# ingest
**Reads:** context/ (all), knowledge/
**Outputs:** Proposed edits to context/ files (shown as a diff for approval) and notes in knowledge/; processed files move to _inbox/processed/

## Steps
Extract facts, tag each [source: file] or [stated by user], put each fact in its one home file, never duplicate. Record customer stories under knowledge/customers/. Flag contradictions instead of overwriting.

## Learn Loop (always last)
1. Ask the user what they changed or disliked, if present.
2. Record durable lessons as a dated note in `knowledge/insights/` (status: emerging; validated after two separate sources). Do not edit `context/` directly; propose the change.
3. If the user calls the output excellent, save it to `examples/ingest/`.
4. Append one line to `knowledge/log.md`: date, skill, what changed.
Never turn a one-off preference into a permanent rule without confirming.
