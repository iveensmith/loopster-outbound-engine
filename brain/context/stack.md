# GTM stack
## Pipeline tools
| Tool | Role | Connected |
|---|---|---|
| gtm-brain MCP (Supabase edge function) | Read-only company context, layers, motions | yes (saved environment credential) |
| Clay | Company and contact search, enrichment | yes |
| Sumble | Tech stack, hiring, priority signals | yes (500-credit guard) |
| Firecrawl | Web scrape/search, Alexandria providers (jobs, funding, people) | yes |
| Apollo | Contact data | needs sign-in |
| Apify | Discovery scrapes | not connected |
| Gmail / Google Sheets / Slack | Review and distribution | available, not used by the pipeline (drafts only) |

## Drata's own GTM stack (observed)
- Qualified AI chat agent "Jamie AI" on drata.com. [source: https://drata.com]
- Ashby for recruiting. [source: https://jobs.ashbyhq.com/drata]
- CRM and sequencer unknown. [assumption: Salesforce likely, since Drata sells a Salesforce integration] Confirm with the team before any export.
**System of record [assumption]:** CRM for accounts and contacts; this repo for ICP, signals and messaging; `runs/` for pipeline output (not committed).
