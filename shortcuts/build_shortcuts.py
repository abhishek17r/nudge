#!/usr/bin/env python3
"""Build the Nudge Health Shortcuts as .shortcut plists (unsigned).

Usage: HEALTH_TOKEN=... python3 build_shortcuts.py OUTDIR
Sign on a Mac: shortcuts sign --mode anyone -i in.shortcut -o out.shortcut

The Shortcuts only collect raw values; the n8n health workflow does the maths
(sums, averages, sleep stages, duration parsing).
"""
import os, plistlib, sys, uuid

BASE = "https://abhishek01r.app.n8n.cloud/webhook/coach-health"
TOKEN = os.environ.get("HEALTH_TOKEN", "<HEALTH_WEBHOOK_TOKEN>")
OBJ = "￼"


def uid():
    return str(uuid.uuid4()).upper()


def out_ref(name, u):
    return {"OutputName": name, "OutputUUID": u, "Type": "ActionOutput"}


def token_attachment(name, u):
    return {"Value": out_ref(name, u), "WFSerializationType": "WFTextTokenAttachment"}


def token_string(name, u):
    return {"Value": {"attachmentsByRange": {"{0, 1}": out_ref(name, u)}, "string": OBJ},
            "WFSerializationType": "WFTextTokenString"}


def plain(s):
    return {"Value": {"string": s}, "WFSerializationType": "WFTextTokenString"}


def type_row(label):
    return {"Bounded": True, "Operator": 4, "Property": "Type", "Removable": False,
            "Values": {"Enumeration": {"Value": label, "WFSerializationType": "WFStringSubstitutableState"}}}


def today_row(prop):
    return {"Bounded": True, "Operator": 1002, "Property": prop, "Removable": True, "Values": {}}


def find(label, date_prop=None, latest_one=False):
    u = uid()
    rows = [type_row(label)] + ([today_row(date_prop)] if date_prop else [])
    p = {"UUID": u, "WFContentItemFilter": {"Value": {"WFActionParameterFilterPrefix": 1,
         "WFContentPredicateBoundedDate": False, "WFActionParameterFilterTemplates": rows},
         "WFSerializationType": "WFContentPredicateTableTemplate"}}
    if latest_one:
        p.update({"WFContentItemSortProperty": "Start Date", "WFContentItemSortOrder": "Latest First",
                  "WFContentItemLimitEnabled": True, "WFContentItemLimitNumber": 1.0})
    return u, {"WFWorkflowActionIdentifier": "is.workflow.actions.filter.health.quantity", "WFWorkflowActionParameters": p}


def details(src_uuid, prop):
    u = uid()
    return u, {"WFWorkflowActionIdentifier": "is.workflow.actions.properties.health.quantity",
               "WFWorkflowActionParameters": {"UUID": u, "WFContentItemPropertyName": prop,
                                              "WFInput": token_attachment("Health Samples", src_uuid)}}


def post(kind, fields):
    items = [{"WFItemType": 0, "WFKey": plain(k), "WFValue": token_string(name, u)} for k, (name, u) in fields.items()]
    return {"WFWorkflowActionIdentifier": "is.workflow.actions.downloadurl", "WFWorkflowActionParameters": {
        "UUID": uid(), "Advanced": True, "ShowHeaders": False,
        "WFURL": plain(f"{BASE}?token={TOKEN}&kind={kind}&src=shortcut-v1"),
        "WFHTTPMethod": "POST", "WFHTTPBodyType": "JSON",
        "WFJSONValues": {"Value": {"WFDictionaryFieldValueItems": items}, "WFSerializationType": "WFDictionaryFieldValue"}}}


def shortcut(actions, glyph, color):
    return {"WFWorkflowActions": actions, "WFWorkflowClientVersion": "1306.1", "WFWorkflowHasOutputFallback": False,
            "WFWorkflowHasShortcutInputVariables": False,
            "WFWorkflowIcon": {"WFWorkflowIconGlyphNumber": glyph, "WFWorkflowIconStartColor": color},
            "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowMinimumClientVersion": 900,
            "WFWorkflowMinimumClientVersionString": "900", "WFWorkflowOutputContentItemClasses": [],
            "WFWorkflowTypes": [], "WFQuickActionSurfaces": []}


def morning():
    acts, f = [], {}
    s, a = find("Sleep", "End Date"); acts.append(a)
    v, a = details(s, "Value"); acts.append(a); f["sleep_values"] = ("Value", v)
    d, a = details(s, "Duration"); acts.append(a); f["sleep_durations"] = ("Duration", d)
    for key, label, latest in [("hrv", "Heart Rate Variability", False), ("resting_hr", "Resting Heart Rate", True),
                               ("resp_rate", "Respiratory Rate", False)]:
        h, a = find(label, None if latest else "End Date", latest_one=latest); acts.append(a)
        x, a = details(h, "Value"); acts.append(a); f[key] = ("Value", x)
    acts.append(post("morning", f))
    return shortcut(acts, 59511, 1440408063)


def night():
    acts, f = [], {}
    for key, label in [("steps", "Steps"), ("active_kcal", "Active Calories"), ("exercise_min", "Exercise Minutes")]:
        h, a = find(label, "Start Date"); acts.append(a)
        x, a = details(h, "Value"); acts.append(a); f[key] = ("Value", x)
    acts.append(post("night", f))
    return shortcut(acts, 59511, 463140863)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for name, sc in [("Nudge Morning", morning()), ("Nudge Night", night())]:
        with open(os.path.join(out, f"{name} (unsigned).shortcut"), "wb") as fh:
            plistlib.dump(sc, fh, fmt=plistlib.FMT_BINARY)
        print("built", name, len(sc["WFWorkflowActions"]), "actions")
