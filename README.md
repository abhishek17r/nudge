# Nudge — v1 (6 Dec 2026)

Nudge is a personal AI coach. Opus plans on a schedule, Haiku (in Google Apps Script) handles email replies and phone events in real time, and Notion is the shared memory.

![Nudge email workflow in n8n](docs/nudge-n8n-workflow.png)

Write-up: https://claude.ai/artifact/4C8vwB88CB758z93ogUvp6 (tech blog + LinkedIn article tabs)

## What v1 does

| Part | Runs on | Schedule / trigger |
|---|---|---|
| Night list + morning check-in | Claude scheduled task (Opus 5.5) | 22:55 and 07:55 IST daily |
| Midday nudge (only when slipping) | Claude scheduled task (Opus 5.5) | 14:25 IST daily |
| Sunday weekly review + self-review | Claude scheduled task (Opus 5.5) | Sun 09:25 IST |
| Monthly report | Claude scheduled task (Opus 5.5) | 1st of month, 10:07 IST |
| Email replies, `Todo:` emails | Apps Script `pollInbox` + Claude Haiku 5.5 | every 5 min |
| Gym check-in | iPhone Shortcuts → Apps Script `gymEvent_` (10 min dwell = a visit, then the day's workout; leave logs Done/Partial). `gymCheck` nudges at 15:15 weekdays / 11:00 weekends on planned days with no visit | on arrival / leave |
| LinkedIn inbox (abhishek0288r) | Gmail filter in abhishek0288r forwards linkedin.com mail (minus job alerts, news, promos, invitations, notifications) to abhishek17r; a filter there skips the inbox and labels it `coach-inbox/linkedin` → Apps Script `linkedinDaily` (skips alerts/promos, Haiku on the rest, max 10/day) | once a day, 19:20 |
| Evening job digest + application packs | Claude scheduled task (Opus 5.5) | 19:37 IST daily |
| Error alerts | Apps Script `failureDigest` (day-thread note if any run failed) + Google's trigger-failure emails | 07:30 daily |

Email: one thread per day, subject `Nudge: <Day, D Mon>`, opened by the morning run with the plan and workout; the night run replies in it with a short wrap-up. Weekly and monthly reports get fresh threads. Every Nudge email ends with `[nudge]`.

## Repo layout

- `n8n/` — the five live workflows (inbound email agent, error alerts, health push, gym check-in, LinkedIn inbox), exported from n8n (no credential secrets; credential references by id only).
  - `inbound.json` — Nudge: Gmail push inbound (id `MSgRucHysxzrjeDb`)
  - `error.json` — Nudge: error alerts (id `lKCTxe1FaBowq2kV`)
  - `health.json` — Nudge: health data push (id `sIUFHpun96HYEPf1`)
- `scheduled-tasks/` — prompts of the four Claude scheduled tasks, as of v1.
- `notion/` — database map and the Coach rules (guardrails) text.

## Infra

- n8n cloud: `abhishek01r.app.n8n.cloud` (retired 18 Dec 2026; exports kept in `n8n/` for reference)
- Gmail: abhishek17r@gmail.com. Labels: `coach-inbox` (Label_12, watched), `coach-processed` (Label_11), `coach-inbox/cult` (Label_13), `coach-inbox/linkedin` (Label_14).
- Gmail watch → Pub/Sub topic `projects/life-coach-516909/topics/coach-gmail`, renewed daily at 03:00 by the inbound workflow.
- Notion: "Life Coach" page with Coach brain, Coach rules, and seven databases (see `notion/databases.md`).

## Key design decisions

- Thinking vs talking split: Opus in scheduled tasks (Claude plan, no API cost); Haiku in Apps Script (~$0.01/run).
- Duplicate Gmail pushes handled by a Notion claim-row lock (lowest Run ID wins after 3 s).
- On agent failure: remove both coach labels (no re-push loop), alert, log; scheduled runs are the safety net.
- Memory lines tagged stated / observed / inferred; Playbook tactics scored weekly from Run log outcomes.
- Budget cap $15/month for API-billed triggers; short mode at $12.
- Dropped in v1: AMP email (Gmail needs DKIM aligned to the sender domain; sandbox can't), Cult email events (Cult shares no attendance data), daily Apple Health push (no Apple Watch).

## Pending for v2

- LinkedIn: n8n Gmail credential for abhishek0288r + "Nudge: LinkedIn inbox" polling workflow (read-only), coach agent as a shared sub-workflow.
- Resume tailoring: FlowCV export → "Resume master" in Notion; `Tailor:` emails.
- Gym arrival Shortcut on the iPhone.

## Secrets note

Webhook tokens are replaced with placeholders (`<GMAIL_PUSH_TOKEN>`, `<HEALTH_WEBHOOK_TOKEN>`, `<GYM_WEBHOOK_TOKEN>`) in `n8n/*.json`. The live values sit only in n8n. When restoring a workflow, put the real token back in the "Check secret" / "Check and clean" / "Check token" nodes. n8n credentials are referenced by id only; no secrets are exported.
