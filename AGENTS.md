# GTM agent pipeline: start here (Codex, Cursor, Claude Code)

Read these first, in order:
1. [CLAUDE.md](CLAUDE.md): rules every agent follows (it is the shared rulebook despite the name).
2. [pipeline-contract.md](pipeline-contract.md): input and output files and columns for each stage.
3. [brain/AGENTS.md](brain/AGENTS.md): routes you to the company context (ICP, signals, personas, voice).

## Pipeline
discovery -> cleanup -> signals -> persona -> scoring -> outreach draft -> human review.
Each stage reads the previous stage's file in `runs/<run-id>/` and writes its own (see the contract). Never rename files or columns without telling the team.

## Where the agents are
Each agent's instructions are a markdown file in `.claude/agents/`:
`1-discovery.md`, `2-cleanup.md`, `3-signals.md`, `4-persona.md`, `5-scoring.md`, `6-outreach.md`.
In Codex these are plain prompts: open the one you own and treat its body as your task spec. Ignore the `tools:` line in the header; that lists Claude Code tool names. Use whatever Clay, Sumble and Firecrawl access you have in your own setup.
The `/gtm-run` and `/gtm-approve` commands (`.claude/commands/`) are Claude Code slash commands; in Codex, read them as a description of the run order and review gate.

## Check any run
`python3 scripts/report/run_report.py runs/<run-id>` prints (and saves to `runs/<run-id>/report.md`) the funnel, signal coverage, persona validator results, tiers, draft checks and credit lines, with a Flags section for anything suspicious. Run it after every stage and read the Flags first. It reads files that exist, so it works on a partial run. Stages 5 and 6 are included, so your teammates can use it too.

## Team rules
- Push directly to `main`. Small commits, and run `git pull --rebase origin main` before every push. Use your own git name and email (the ones on your GitHub account) so you show up as a contributor.
- **Run once after cloning:** `git config core.hooksPath .githooks`. It blocks commits made under a tool identity (Codex, Claude) or an empty one, so every commit is credited to a real person. Codex can override your git config, so check `git log -1 --format='%an <%ae>'` after its first commit.
- Never rewrite another person's commits or authorship (`--reset-author`, force-push to `main`).
- Changes to `pipeline-contract.md` columns need a heads-up to the whole group first; other agents depend on them.
- Do not edit `brain/context/`. To suggest a change, add a dated note in `brain/knowledge/insights/`.
- Do not commit `runs/` or any `.env` (prospect data and secrets).
- Drafts only. Never send email or write to a CRM from an agent.
- This is an unaffiliated practice brain; see `brain/README.md`.
