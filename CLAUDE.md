# GTM Agent Pipeline

**Outreach scope, user 2026-12-01:** automatically draft for every verified, relevant, non-excluded contact in all tiers. A/B/C remain prioritization scores, not a drafting gate. Missing why-now evidence must never become invented urgency; use a sourced role-relevant capability. Do-not-contact exclusions, provider email requirements and human approval remain mandatory.

Pipeline: discovery → cleanup → signals → persona → scoring → outreach draft → **HUMAN REVIEW**.

## Rules for every agent
1. Read `brain/AGENTS.md` FIRST (it routes you to the right `brain/context/` files). The brain (built with the brainstarter skill) is the single source of truth for ICP, personas, signals, scoring rubric, positioning and voice. Never invent criteria that contradict it. One fact lives in one file; follow links, don't restate.
2. Read input from, and write output to, `runs/<run-id>/` using the file names in `pipeline-contract.md`.
3. Every claim needs a source URL or tool name + date. No source = mark `unverified`.
4. Never send email, post to Slack, or write to a CRM. Drafts only. Only a human approves.
5. Learn Loop: if you learn something that should change the brain, add a dated note to `brain/knowledge/insights/` (status: emerging) and a line to `brain/knowledge/log.md`. Never edit `brain/context/` directly; the user promotes insights.
6. Stop and report if a required input file is missing.
7. **User correction, 2026-11-30: never invent facts.** Draft automatically during an authorized GTM/outreach run, applying the email skill without another invitation. Never fabricate recipient email addresses, people, employment, company facts, customer results, sender relationships, services, assets, pricing or delivery promises. Fictional examples require an explicit request and must be clearly labeled fictional, never mixed into real prospect records. For real outreach, missing evidence means omit the claim or return NO_DRAFT, not invent an offer and label it proposed. Read and apply the killer-cold-emails skill and references every time. Structural checks and reviewer scores do not establish truth or override the user's rejection.

## Run
`/gtm-run <run-id> <optional notes>` — runs stages 1–6, then stops at the review gate.
`/gtm-thesis <run-id> <notes>` — optional strategy step: chooses a segment, defines buyer and problem, writes the campaign thesis (00a_segment.md, 00b_thesis.md); sends nothing.
`/gtm-approve <run-id>` — only after you've edited `runs/<run-id>/07_review.csv`.

## Building the brain
Run the `brainstarter` skill from this folder and build INTO `brain/` (not a new repo). It needs company name + domain, researches, interviews you, then writes AGENTS.md, context/, knowledge/. For the GTM pipeline, make sure it captures: ICP tiers + a 0-100 scoring rubric with tier cutoffs in context/icp.md, anti-ICP and do-not-contact in icp.md, signals with weights and the tech-stack list in context/signals.md, one file per buyer role in context/personas/ with verification rules, and the observed-fact/gap/question message style in context/voice.md.

8. **Current email style, user 2026-11-30:** very short and buyer-focused; no minimum word count, no forced seller name, and no target-company recap. Use research internally to select a relevant supported outcome and pattern. This overrides earlier email-length and fact-recital rules; see .claude/agents/6-outreach.md.
