# Nudge v2 architecture

Phone signals land in Notion, and Claude plans from there.

```mermaid
flowchart TB
  subgraph Phone["iPhone"]
    Siri["Siri / Action Button<br/>Tell Nudge"]
    SC["Shortcuts automations<br/>alarm stopped · 11:30 pm · car Bluetooth<br/>DexCare Wi-Fi · Instagram/X · gym arrival"]
    Watch["Apple Watch<br/>sleep, HRV, RHR, steps"]
  end
  Watch --> SC
  Siri -- note --> AS
  SC -- events, health, social --> AS
  SC -- gym arrival --> N8N
  AS["Google Apps Script (free)<br/>phone endpoint · Haiku email agent<br/>car brief · nightly social + cost roll-up"]
  N8N["n8n (trial)<br/>gym check-in · 3:15 nudge<br/>LinkedIn daily · error alerts"]
  Notion[("Notion<br/>Health data · Events · To-do · Activity<br/>Memory · Playbook · Run log · Cost log")]
  Opus["Claude scheduled runs (Opus)<br/>morning 7:55 · night 10:55<br/>midday · Sunday review · job digest"]
  AS <--> Notion
  N8N --> Notion
  Opus <--> Notion
  Opus --> Gmail["Gmail: one thread a day"]
  AS --> Gmail
  Opus --> Cal["Google Calendar<br/>real commitments only"]
```

The gym check-in workflow, the last big job still on n8n:

![n8n gym check-in workflow](n8n-gym-workflow.jpg)

Write-ups: Tech blog v2 and LinkedIn update v2 tabs in the Nudge write-up doc.
