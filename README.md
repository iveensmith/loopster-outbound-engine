# GTM Agents
Multi-agent GTM pipeline: discovery → cleanup → signals → persona → scoring → outreach draft → human review.
Shared context lives in `brain/` (built with the brainstarter skill). See `CLAUDE.md` for rules and `pipeline-contract.md` for stage file schemas.

## Team workflow
- One agent = one file in `.claude/agents/`. Branch per agent (`agent/<name>`), PR into `main`.
- Don't change `pipeline-contract.md` columns without telling the team; other agents depend on them.
- Don't commit run data (`runs/` is gitignored; it contains prospect PII) or secrets.
