# Nudge iPhone automations (13 Dec 2026)

Signed Shortcuts are in ~/Downloads/Nudge Shortcuts on the Mac (built by build_shortcuts.py, signed with `shortcuts sign --mode anyone`).
All of them post to the Apps Script web app (Nudge inbound > phone endpoint). No secrets in the files: Send to Nudge, Nudge Morning
and Nudge Night ask for the key (Script properties > EVENT_KEY) once when added.

| Shortcut | Automation (Personal, Run Immediately) | What it does |
|---|---|---|
| Nudge Morning | Alarm > Wake Up > Is Stopped | Last night's watch sleep, HRV, resting HR, resp rate → Health data |
| Nudge Night | Time of Day 23:30 daily | Steps, active kcal, exercise min → Health data |
| Nudge Car | Bluetooth > the Venue > Connects | Logs drive_start and reads today's plan (before 2 pm) or the evening recap aloud |
| Nudge Drive End | Bluetooth > the Venue > Disconnects | drive_end |
| Nudge Office In / Out | Wi-Fi > DexCare network > Joins / Leaves | office_in / office_out |
| Nudge Instagram Open / Close, Nudge X Open / Close | App > Instagram / X > Is Opened / Is Closed | Social log, rolled into Health data at ~23:50 |
| Tell Nudge | none: "Hey Siri, Tell Nudge" or the Action Button | Dictate a note; Haiku replies in today's day thread |
| Send to Nudge | none (helper the event Shortcuts call) | Holds the key |


## Gym In / Gym Out (15 Dec 2026)
Gym check-ins moved from the n8n webhook to the Apps Script endpoint, so a pass-by isn't logged as a workout.
- **Nudge Gym In:** Text `gym_in` → Run Shortcut "Send to Nudge". Automation: *Arrive* at the gym → Run Immediately.
- **Nudge Gym Out:** Text `gym_out` → Run Shortcut "Send to Nudge". Automation: *Leave* the gym → Run Immediately.
Quickest way to make them: duplicate "Nudge Office In", rename it and change the text.
Endpoint rules: leave within 10 min = pass-by (nothing logged); still there at 10 min = visit (Activity row "In progress" + workout email); leave after 25+ min = Done, earlier = Partial; back within 5 min = same visit; no leave by 23:50 = Done (assumed).


## Morning brief once you're moving (15 Dec 2026, needs Apps Script v7)
Bluetooth connect only logs drive_start now; it no longer speaks. The brief is asked for separately:
- **Nudge Brief:** Text `brief` → Run Shortcut "Send to Nudge" → Speak "Shortcut Result". The endpoint returns text only on the morning office drive (Mon–Thu, 6:00–12:00, before office_in, once a day), otherwise empty, so nothing is said.
- **Trigger (recommended): Driving Focus.** Settings → Focus → Driving → Turn on automatically → **Activate: Automatically** (iOS detects driving from motion). Automation: *When Driving turns on* → Nudge Brief → Run Immediately. Driving Focus mutes notifications while driving; add allowed people/apps there if needed.
- **Fallback (no Focus): location loop** inside Nudge Brief: Get Current Location → Repeat 10 times { Wait 30 s; Get Current Location; Get Distance from the first location; If distance > 0.3 km and not spoken: Send to Nudge "brief", Speak, set spoken }. Starts within ~30 s of leaving 300 m behind, gives up after 5 min.
- The existing car-Bluetooth automation stays (it logs drive_start/drive_end); remove the Speak step from Nudge Car, or leave it: the endpoint now returns nothing for drive_start.
