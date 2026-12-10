# Health workflow v2: one row per day (upsert), watch + phone fields

Status: applied and live 10 Dec (Notion credential allowed for api.notion.com only in HTTP Request nodes). Tested: dry runs for morning and night; real create on 10 Dec (placeholder steps=1, overwritten by the 11:30 pm post). Charger (lights_out) automation skipped for now.
Workflow: "Nudge: health data push" (id sIUFHpun96HYEPf1), webhook path `coach-health`.

New node chain:

Health push (webhook) → Check and clean (v2) → Valid → Find day row (HTTP) → Build upsert (code) → Row exists? (IF) → Update row (HTTP PATCH) / Create row (HTTP POST)

The two HTTP nodes and the query use the existing Notion credential (predefined type `notionOAuth2Api`), Notion-Version 2022-06-28.

## Shortcut parameters (query string; body also accepted, query wins)

| param | from | goes to |
|---|---|---|
| token | all | auth |
| kind | `morning`, `night`, `lights_out` | which day the row is |
| sleep_hours | morning, watch: sum of Sleep Analysis durations that are not In Bed/Awake | Sleep hours |
| inbed_hours | morning, watch: In Bed duration | In bed hours |
| deep, rem | morning, watch: durations | Deep min, REM min |
| bedtime, wake | morning, watch: first sample start / last sample end, HH:mm | Bedtime, Wake time |
| phone_wake | morning: time the alarm was stopped, HH:mm | Wake time only if no watch sleep |
| hrv, resting_hr, resp_rate | morning, watch | HRV ms, Resting HR, Resp rate |
| steps, active_kcal, exercise_min, workout_minutes, vo2max | night | Steps, Active kcal, Exercise min, Workout minutes, VO2 max |
| workouts | night: workout names | Workouts |
| time | lights_out: HH:mm | Lights out (phone) |

Durations: the Shortcut divides to hours (sleep) and minutes (deep, rem) so the CURRENT workflow already stores sleep_hours, hrv, resting_hr, steps, active_kcal, workout_minutes, workouts correctly; if it sends seconds, minutes or hours; the code normalises (> 1440 = seconds, > 24 = minutes, else hours). Empty or 0 = no data, never written.

Day of the row: `morning` and `night` = today; `lights_out` at 18:00 or later = tomorrow (the night ends tomorrow morning), before 18:00 = today.

## Check and clean (v2)

```js
const SECRET = '<HEALTH_WEBHOOK_TOKEN>';
const w = $('Health push').first().json;
const q = w.query || {}, b = w.body || {};
const p = { ...b };
for (const [k, v] of Object.entries(q)) if (String(v ?? '').trim() !== '') p[k] = v;
if (p.token !== SECRET) return [{ json: { ok: false } }];
const tz = 'Asia/Kolkata';
const now = DateTime.now().setZone(tz);
const num = (v) => { const n = parseFloat(String(v ?? '').replace(/[^0-9.\-]/g, '')); return Number.isFinite(n) && n > 0 ? Math.round(n * 10) / 10 : null; };
const hours = (v) => { const n = num(v); if (n === null) return null; const h = n > 1440 ? n / 3600 : n > 24 ? n / 60 : n; return Math.round(h * 100) / 100; };
const mins = (v) => { const n = num(v); if (n === null) return null; const m = n > 1440 ? n / 60 : n < 24 && String(v).includes('.') ? n * 60 : n; return Math.round(m); };
const hhmm = (v) => { const m = String(v ?? '').match(/(\d{1,2})[:.](\d{2})\s*(am|pm)?/i); if (!m) return null; let h = +m[1]; if (m[3]) { h = h % 12 + (/pm/i.test(m[3]) ? 12 : 0); } return `${String(h).padStart(2,'0')}:${m[2]}`; };
const text = (v, n) => { const s = String(v ?? '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n); return s || null; };
const kind = ['morning', 'night', 'lights_out'].includes(p.kind) ? p.kind : (p.steps ? 'night' : 'morning');
let day = now.startOf('day');
const t = hhmm(p.time) || now.toFormat('HH:mm');
if (kind === 'lights_out' && +t.slice(0, 2) >= 18) day = day.plus({ days: 1 });
const f = {};
if (kind === 'morning') {
  const asleep = hours(p.sleep_hours);
  Object.assign(f, { 'Sleep hours': asleep, 'In bed hours': hours(p.inbed_hours), 'Deep min': mins(p.deep), 'REM min': mins(p.rem),
    'HRV ms': num(p.hrv), 'Resting HR': num(p.resting_hr), 'Resp rate': num(p.resp_rate) });
  if (asleep) Object.assign(f, { 'Bedtime': hhmm(p.bedtime), 'Wake time': hhmm(p.wake) || hhmm(p.phone_wake) || now.toFormat('HH:mm'), 'Sleep source': 'Watch' });
  else f['Phone wake'] = hhmm(p.phone_wake) || now.toFormat('HH:mm');
} else if (kind === 'night') {
  Object.assign(f, { 'Steps': num(p.steps), 'Active kcal': num(p.active_kcal), 'Exercise min': num(p.exercise_min),
    'Workout minutes': num(p.workout_minutes), 'Workouts': text(p.workouts, 500), 'VO2 max': num(p.vo2max) });
} else {
  f['Lights out (phone)'] = t;
}
for (const k of Object.keys(f)) if (f[k] === null || f[k] === undefined) delete f[k];
return [{ json: { ok: true, kind, date: day.toISODate(), label: day.toFormat('ccc d LLL'), fields: f } }];
```

## Find day row (HTTP Request)

POST `https://api.notion.com/v1/databases/42ea7a44e434814dbce9d887ec7e6c72/query`, header `Notion-Version: 2022-06-28`, body:

```json
{ "filter": { "property": "Date", "date": { "equals": "{{ $json.date }}" } }, "page_size": 5 }
```

## Build upsert (code)

```js
const c = $('Check and clean').first().json;
const rows = ($input.first().json.results || []).filter(r => !/test/i.test(r.properties?.Day?.title?.[0]?.plain_text || ''));
const page = rows[0] || null;
const prop = (name) => page?.properties?.[name];
const has = (name) => { const v = prop(name); return !!(v && ((v.number ?? null) !== null || (v.rich_text || []).length || v.select)); };
const f = { ...c.fields };
// Phone fallback: only fill Wake time / Sleep source when the watch hasn't already.
if ('Phone wake' in f) {
  const pw = f['Phone wake']; delete f['Phone wake'];
  if (!(prop('Sleep source')?.select?.name === 'Watch')) { f['Wake time'] = pw; f['Sleep source'] = 'Phone'; }
}
const NUM = ['Sleep hours','In bed hours','Deep min','REM min','HRV ms','Resting HR','Resp rate','Steps','Active kcal','Exercise min','Workout minutes','VO2 max'];
const TXT = ['Bedtime','Wake time','Lights out (phone)','Workouts'];
const properties = {};
for (const [k, v] of Object.entries(f)) {
  if (NUM.includes(k)) properties[k] = { number: v };
  else if (TXT.includes(k)) properties[k] = { rich_text: [{ text: { content: String(v) } }] };
  else if (k === 'Sleep source') properties[k] = { select: { name: v } };
}
if (!page) {
  properties['Day'] = { title: [{ text: { content: c.label } }] };
  properties['Date'] = { date: { start: c.date } };
  properties['Source'] = { select: { name: 'Apple Health' } };
}
return [{ json: { exists: !!page, pageId: page?.id || null, body: page ? { properties } : { parent: { database_id: '42ea7a44e434814dbce9d887ec7e6c72' }, properties } } }];
```

## Row exists? → Update row / Create row (HTTP Request)

- Update: PATCH `https://api.notion.com/v1/pages/{{ $json.pageId }}`, JSON body `{{ JSON.stringify($json.body) }}`
- Create: POST `https://api.notion.com/v1/pages`, JSON body `{{ JSON.stringify($json.body) }}`

Same workflow run count as today: one run per Shortcut post (3 a day max).

## Minimal Shortcuts (10 Dec)

He wants the fewest actions. The server does the rest: wake time = time the post arrives (alarm stopped), durations auto-converted to hours, kind=night inferred when steps are present.

- Morning (Alarm: Wake-Up is stopped): Find Health Samples Sleep Analysis (not In Bed, not Awake, last 1 day) → Get Details Duration → Calculate Statistics Sum; Find HRV (last 12 h) → Calculate Statistics Average; Find Resting Heart Rate (last 1 day) → Calculate Statistics Average; Get Contents of URL `...&kind=morning&sleep_hours=&hrv=&resting_hr=`.
- Night: existing steps Shortcut unchanged; optional Find Active Energy (today) → Sum → `&active_kcal=`.

## Final scope (10 Dec, his call)
Dropped: deep/REM sleep, bedtime, VO2 max, lights-out. Kept: sleep hours, HRV, resting HR, breathing rate, wake time (post time), steps, active kcal (optional), exercise minutes, workouts (type + minutes). workout_minutes > 400 is treated as seconds.
