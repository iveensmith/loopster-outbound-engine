# Retargeting this pipeline for a new company

This repo is a copy of a working multi-agent GTM pipeline. The **machinery is generic**: the stage order, the file contract, the validators, the independent copy review, the pre-send checks, the lookalike step and the human review gate. The **market logic is not**: it was tuned to a compliance-software company, and its brain is kept here only as a worked example to overwrite. Expect real rewriting in step 4, not a find-and-replace.

## 1. Set up
- `git config core.hooksPath .githooks`, then set your own `git config user.name` and `user.email` (the hook refuses tool identities).
- Connect Clay, Sumble and Firecrawl in Claude Code. Never commit `.env`, `runs/` or `private/`.
- `python3 -m unittest discover -s tests` should pass before you change anything.

## 2. Name the new company
Edit `brain/company.json` (`{"brand": "<Company>"}`). The outreach validator requires every email's value sentence to name this brand.

## 3. Rebuild the brain
Run the `brainstarter` skill from this folder and build INTO `brain/`. Give it the company name and domain. Per `CLAUDE.md`, make sure it captures: ICP tiers and a 0-100 scoring rubric with cutoffs in `context/icp.md`; anti-ICP and do-not-contact; signals with weights and the tech-stack list in `context/signals.md`; one file per buyer role in `context/personas/`; the message style in `context/voice.md`; positioning with a one-sentence value statement. Replace `brain/context/competitors/`. Remove every `TODO` (`/gtm-run` refuses to start while any remain).
The scripts parse some brain lines by format, so keep these shapes while you rewrite: the `- Competitors:` and `- Existing customers, public logos:` lines and the `Lane \`name\` (weight n)` lines in `icp.md`, and the signals table columns in `signals.md`.

## 4. Re-point the code and prompts (run `python3 scripts/template_check.py`)
| File | What is specific to the original market |
|---|---|
| `scripts/persona/persona_rules.py` and `brain/context/personas/` | title matching for security, GRC and compliance buyers |
| `scripts/signals/ats.py` | job-posting patterns (GRC, compliance and questionnaire roles) behind the `hire_grc`, `questionnaire_pain`, `framework_in_progress` signals |
| `scripts/signals/trust.py` | trust-center vendor detection (SafeBase, Vanta and similar) |
| `.claude/agents/3-signals.md` | signal-by-signal search instructions |
| `.claude/agents/2-cleanup.md` and `scripts/cleanup/` | the original company's customer and partner pages used for exclusions |
| `.claude/agents/6-outreach.md`, `6b-copy-review.md` | examples and wording tied to the original product |
| `brain/context/signals.md` | the 19 signal ids; the code reads the ids and weights, so a new market needs its own signals (add them to `ats.py` or the agent search steps) |
Change the signal ids and their detection together, or the scorer will ignore them.

## 5. Tests and fixtures
Run the tests. Failures show which fixtures and expectations still assume the old company. Update them to your new brain, keeping the checks.

## 6. First run
Add `brain/examples/` samples of messaging you want to match. Run `/gtm-run first 20` and read `runs/first/report.md` Flags before trusting any score. Optional: put real closed-won deals in `private/closed-won.csv` to turn on the lookalike agent.

## Rules that carry over
Drafts only, never send. A person approves everything. Every claim needs a source and date. Never invent customers, metrics or quotes. Keep prospect data out of Git.
