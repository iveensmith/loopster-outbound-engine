# Loopster Outbound Engine
A multi-agent outbound pipeline for Loopster (loopster.ai): discovery, cleanup, signals, persona, scoring, outreach drafts, then a human review gate. Nothing is sent. Hackathon write-up (segment, buyer and problem, campaign thesis, targeting): [HACKATHON.md](HACKATHON.md). The company brain every agent reads first is in `brain/` (start at `brain/AGENTS.md`). This is an unaffiliated practice project.

## Pipeline
discovery → cleanup → signals → persona → scoring → outreach draft → human review.
Shared context lives in `brain/` (built with the brainstarter skill). See `CLAUDE.md` for rules and `pipeline-contract.md` for stage file schemas.

## Signal scoring with reply history

Stage 3 merges provider exports into the account evidence already gathered by the pipeline. Use a local CSV path or an HTTPS URL for each export.

```text
python scripts/signals/score_signals.py runs/pilot/03_signals_raw.csv runs/pilot/03_signals.csv --as-of 2026-12-02 --feed runs/pilot/hiring.csv --feed runs/pilot/funding.csv --feed runs/pilot/tech-changes.csv --feed runs/pilot/visits.csv --reply-history runs/pilot/replies.csv
```

- Each feed has headers `domain,signal_id,date,url,date_source`. Map qualifying hiring posts to `hire_gtm_engineer` or another existing hiring ID, Seed through Series B announcements to `funding`, and qualifying data, enrichment, or sending tool adoption or removal events to `tool_change`. Use the event date and the URL that supports the event. For `website_visit`, use the visiting company domain, first-party observation date, an internal analytics evidence URL, and `observed` as the date source. Visits count for 14 days and start at 3 points. They contribute to prioritization only.
- Reply history has headers `send_id,sent_date,reply_date,signal_ids`. Include every eligible delivered send in the same outreach cohort, including non-replies and sends with no signal. Use one stable ID per send, leave `reply_date` blank for no human reply, and use semicolon-separated IDs recorded at send time. Exclude bounces from the export and exclude automatic replies from `reply_date`.
- Use ISO dates. The scorer uses fully elapsed 14-day reply windows and counts a human reply within that window. Each send contributes once to the baseline and once to each of its recorded signals. The per-signal rate is smoothed with 20 baseline observations, then divided by the overall smoothed reply rate. The resulting multiplier is capped between 0.5× and 2×. Signals without history keep their default points. Existing freshness rules and the 30-point cap still apply.
- Keep `03_signals.weights.json` with the run. It records adjusted points, multipliers, and reply/send counts. The workbook uses it to display the same points the scorer used.

Provider exports must be configured upstream. Supply company-level visit records and keep raw visitor identifiers out of run files.

## Team workflow
- One agent = one file in `.claude/agents/`. Branch per agent (`agent/<name>`), PR into `main`.
- Don't change `pipeline-contract.md` columns without telling the team; other agents depend on them.
- Don't commit run data (`runs/` is gitignored; it contains prospect PII) or secrets.
