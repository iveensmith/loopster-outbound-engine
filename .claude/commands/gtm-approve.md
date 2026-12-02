---
description: After you've filled in decisions in 07_review.csv, produce the approved send-ready list. Usage /gtm-approve <run-id>
---
Run id: $ARGUMENTS

1. Read `runs/<run-id>/07_review.csv`. If any row has a blank `decision`, list those and stop — nothing moves forward until every row is decided.
2. APPROVE → use original subject/body. EDIT → use edited_subject/edited_body. REJECT → exclude; apply the brainstarter Learn Loop: record reviewer_notes as a dated note in `brain/knowledge/insights/` (emerging) and one line in `brain/knowledge/log.md`. Save any APPROVE-d draft the user calls excellent to `brain/examples/outreach/`. Never turn a one-off preference into a permanent rule without asking.
3. Write `runs/<run-id>/08_approved.csv` (company, person, email, subject, body, fact_url).
4. Do NOT send. Tell the user the file is ready for loading into their sequencer/CRM, which is a manual or separately-approved step.
