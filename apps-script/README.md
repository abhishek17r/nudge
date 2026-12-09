# Apps Script (replacing n8n)

## inbound/ — Nudge inbound email agent
Project "Nudge inbound" in script.google.com (abhishek17r@gmail.com).
Every 5 min: Gmail search for unprocessed replies to Nudge → Claude Haiku agent with Notion tools → reply in thread → Run log row.
Replaces n8n "Nudge: Gmail push inbound" (Pub/Sub push ran ~120×/day, 85% with nothing to do).

Setup: Script properties ANTHROPIC_API_KEY and NOTION_TOKEN (Notion internal integration with access to the Life Coach page), then run `setup()` once and authorise.
`system_prompt.txt` is the agent prompt, inlined in Code.gs.
