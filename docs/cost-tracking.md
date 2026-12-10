# Cost tracking

Notion **Cost log** (Life Coach > Cost log, collection://432a7a44-e434-8158-88d1-000b3bd046da): one row per day.

| Column | Source | How it gets there |
|---|---|---|
| n8n total + per workflow | n8n executions | Pulled through the browser (n8n's public API is off on the trial). Run `n8n/cost-pull.js` in a logged-in n8n tab, then write the counts to the day's row. `n8n source` = Browser pull, or Pending until pulled. |
| Haiku runs / tokens in / tokens out / USD | Apps Script inbound agent | Every Haiku call logs Tokens in/out and Est cost USD on its Run log row; `dailyCostLog()` sums them at ~23:50 IST. |
| Opus runs | Scheduled tasks' own Run log rows | Counted by `dailyCostLog()`. Opus runs are on the Claude plan, so there's no per-token figure to log. |

Tokens were not logged before 10 Dec 2026. Backfill 6–10 Dec done from n8n history and Run log.
