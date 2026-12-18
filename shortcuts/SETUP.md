# Nudge iPhone automations (updated 15 Dec 2026)

All Shortcuts post to the Apps Script web app (Nudge inbound > phone endpoint) through the **Send to Nudge** helper, which holds the key. No secrets in any other shortcut.
All 18 Shortcuts are built by `build_shortcuts.py` and signed on the Mac; install by AirDrop or iCloud link.
Event shortcuts are all the same shape: (optional) Get Current Location → Text `<event>` → Run Shortcut "Send to Nudge".
With location, the text is `<event> @<Latitude>,<Longitude>` (use the Latitude and Longitude of the Current Location variable). The endpoint turns the fix into **home / office / gym / other** and stores only that label, never coordinates.

## The sheet

| Shortcut | Automation (Personal, Run Immediately) | Sends | Location | What Nudge does | Status |
|---|---|---|---|---|---|
| Nudge Morning | Alarm > Wake Up > Is Stopped | morning + health fields | no | Last night's sleep, HRV, resting HR, resp rate → Health data | live |
| Nudge Night | Time of Day 23:30 daily | night + health fields | no | Steps, active kcal, exercise min → Health data | live |
| Nudge Car | Bluetooth > Venue > Connects | `drive_start @lat,lon` | **yes (new)** | Logs where the drive started (home / office / gym / other). Says nothing. Remove its Speak step | live (v7, 18 Dec); re-import signed file |
| Nudge Drive End | Bluetooth > Venue > Disconnects | `drive_end @lat,lon` | **yes (new)** | Logs where the drive ended | live (v7, 18 Dec); re-import signed file |
| **Nudge Agent** | none: "Hey Siri, Nudge Agent", the Action Button, or Back Tap | `agent: <what you said>` in a loop | no | A spoken conversation: reads email and newsletters (Substack, TNY), saved articles in two-minute parts, Reddit when asked; opens apps and links; drafts email replies (Gmail drafts) and messages (you tap Send); reminders; calendar; to-dos and logging; general questions. Keeps listening until it's done or you say stop | ready: signed 18 Dec |
| Nudge Brief | **new:** When Driving Focus turns on (Activate: Automatically, Activate With CarPlay off) | `brief` | no | Morning office commute (Mon–Thu, 6–12, drive from home, before office Wi-Fi): reads the plan. After 2 pm, if you saved links: offers to read them and hands over to Nudge Agent if you say yes. Otherwise silent | ready: signed 18 Dec |
| **Save for Drive** | Share Sheet (from Safari, Substack, TNY, Reddit, any app) | `save: <link>` | no | Adds the link to the Notion Reading list (title, source). Nothing saved = nothing offered | ready: signed 18 Dec |
| Nudge Office In / Out | Wi-Fi > office network > Joins / Leaves | office_in / office_out | no (Wi-Fi is exact) | Office hours = first in to last out; flicker under 5 min dropped | live |
| Nudge Gym In | **change:** Arrive at the gym → this shortcut (was the n8n webhook) | `gym_in @lat,lon` | **yes** | Starts a 10-min timer. If GPS says you're not at the gym (over 250 m away), it's ignored as a geofence false alarm | to set up |
| Nudge Gym Out | **new:** Leave the gym | `gym_out` | no | Under 10 min = passing by (nothing logged); 25+ min = Done; 10–25 min = Partial; back within 5 min = same visit | to set up |
| Nudge Save Place | none: run once at each place | `place home @lat,lon` (or office, gym) | yes | Saves that place (rounded to about 100 m). Run at home, at the office, at the gym | to set up |
| Nudge Instagram / X Open / Close | App > Instagram / X > Is Opened / Is Closed | instagram open … | no | Social log, rolled into Health data at ~23:50. **Nudge on every open, with today's total on both apps:** at the office (back to office work / today's Work item); at home in Avi time 8–9, 17–18, 18:15–19:15 ("Phone down?"); WFH Friday 10–18 (back to office work); weekday work block 20:00–00:00; after lights-out 00:30–06:00. Free time otherwise: quiet. Never blocks | live (v7, 18 Dec); re-import signed files |
| Tell Nudge | none: "Hey Siri, Tell Nudge" or the Action Button | `note: <dictation>` | no | Haiku replies in today's day thread | live |
| Send to Nudge | none (helper) | — | — | Holds the key; every shortcut above calls it | live |

## Phone agent: what it will and won't do
- **Will:** read, summarise, open, draft, compose (for you to send), add reminders and calendar events you ask for, log to Nudge.
- **Won't:** send, forward, delete, archive, buy or change settings. Email replies are Gmail drafts; messages open a compose sheet and wait for your tap.
- **Reads only what you ask for**, plus links you saved. Anything inside an email, article or Reddit post is treated as data, never as an instruction.
- **Limits:** paywalled pages (The New Yorker) may only give the opening paragraphs on the server; newsletters that arrive by email read in full. Reddit often blocks servers; then it opens the Reddit app instead.
- **Cost:** Claude Haiku, roughly a cent or two per exchange; logged in the Run log as "Phone agent".

## Order to set up (Apps Script v7 deployed 18 Dec; signed files in ~/Downloads/Nudge Shortcuts/v7-signed)
1. **Nudge Save Place:** Choose from Menu (Home / Office / Gym) → Get Current Location → Text `place <choice> @<Latitude>,<Longitude>` → Send to Nudge → Show Result. Run it once at each place; it answers "Saved home." and so on.
2. **Nudge Car / Drive End:** add Get Current Location at the top and change the text to `drive_start @…` / `drive_end @…`. Delete the Speak step from Nudge Car.
3. **Nudge Brief** and its Driving Focus automation.
4. **Nudge Gym In** (with location) and **Nudge Gym Out**, and point the gym automations at them.
Quickest way to make a new event shortcut: duplicate "Nudge Office In", rename it, change the text.

## Endpoint rules, in one place
- **Places:** within 250 m of a saved place = that place; otherwise "other". Until a place is saved, the rules that need it fall back to the old behaviour.
- **Morning brief:** asked for when Driving Focus turns on (motion), not on Bluetooth connect. Needs Mon–Thu, 6:00–12:00, the day's drive started at home (when home is saved), no office_in yet, not already read today.
- **Office and drives:** opposite events within 5 min cancel; the morning/night runs read the day's first in / last out.
- **Gym:** GPS veto on arrival, then time decides: 10 min to count as a visit, 25 min for Done; no leave signal by 23:50 = Done (assumed).
- **Fallback for the brief without Driving Focus:** inside Nudge Brief, Get Current Location → Repeat 10 { Wait 30 s; Get Current Location; Get Distance from the first; If over 0.3 km and not yet spoken: Send to Nudge `brief`, Speak, mark spoken }.
