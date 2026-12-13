#!/usr/bin/env python3
"""Build the Nudge Shortcuts as .shortcut plists (unsigned). No secrets inside.

Usage: python3 build_shortcuts.py OUTDIR
Sign on a Mac: shortcuts sign --mode anyone -i in.shortcut -o out.shortcut

Everything posts to the Apps Script web app ("Nudge inbound" phone endpoint).
The key is NOT in the files: Send to Nudge, Nudge Morning and Nudge Night ask for it
once, when they're added (an import question), so it never leaves the user's devices.
Apps Script does the maths (sleep stages, sums, averages) and writes Notion.
"""
import os, plistlib, sys, uuid

EVENT_URL = "https://script.google.com/macros/s/AKfycbzrkcyvXBQYUIn9guRrBSPA_xD8KVnZqqk09UzGluB3nsQwHojXW2E8GsIynMsvAojPQw/exec"
OBJ = "￼"
KEY_QUESTION = "Paste your Nudge key (Apps Script > Project Settings > Script properties > EVENT_KEY)"


def uid():
    return str(uuid.uuid4()).upper()


def out_ref(name, u):
    return {"OutputName": name, "OutputUUID": u, "Type": "ActionOutput"}


def token_attachment(name, u):
    return {"Value": out_ref(name, u), "WFSerializationType": "WFTextTokenAttachment"}


def token_string(name, u, prefix="", suffix=""):
    return {"Value": {"attachmentsByRange": {"{%d, 1}" % len(prefix): out_ref(name, u)}, "string": prefix + OBJ + suffix},
            "WFSerializationType": "WFTextTokenString"}


def var_string(var):
    return {"Value": {"attachmentsByRange": {"{0, 1}": var}, "string": OBJ}, "WFSerializationType": "WFTextTokenString"}


def plain(s):
    return {"Value": {"string": s}, "WFSerializationType": "WFTextTokenString"}


def text_action(s):
    u = uid()
    return u, {"WFWorkflowActionIdentifier": "is.workflow.actions.gettext",
               "WFWorkflowActionParameters": {"UUID": u, "WFTextActionText": plain(s)}}


def key_action():
    """Action 0 of a keyed Shortcut: a Text action the import question fills with the key."""
    return text_action("")


def keyed_url(key_uuid):
    return token_string("Text", key_uuid, prefix=EVENT_URL + "?key=")


def post_json(key_uuid, fields):
    u = uid()
    items = [{"WFItemType": 0, "WFKey": plain(k), "WFValue": v} for k, v in fields.items()]
    return u, {"WFWorkflowActionIdentifier": "is.workflow.actions.downloadurl", "WFWorkflowActionParameters": {
        "UUID": u, "Advanced": True, "ShowHeaders": False, "WFURL": keyed_url(key_uuid),
        "WFHTTPMethod": "POST", "WFHTTPBodyType": "JSON",
        "WFJSONValues": {"Value": {"WFDictionaryFieldValueItems": items}, "WFSerializationType": "WFDictionaryFieldValue"}}}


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


def run_send(input_name, input_uuid):
    u = uid()
    return u, {"WFWorkflowActionIdentifier": "is.workflow.actions.runworkflow", "WFWorkflowActionParameters": {
        "UUID": u, "WFWorkflowName": "Send to Nudge", "WFWorkflow": {"workflowName": "Send to Nudge", "isSelf": False},
        "WFInput": token_attachment(input_name, input_uuid), "WFShowWorkflow": False}}


def shortcut(actions, glyph, color, key_question=False):
    sc = {"WFWorkflowActions": actions, "WFWorkflowClientVersion": "1306.1", "WFWorkflowHasOutputFallback": False,
          "WFWorkflowHasShortcutInputVariables": False,
          "WFWorkflowIcon": {"WFWorkflowIconGlyphNumber": glyph, "WFWorkflowIconStartColor": color},
          "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowMinimumClientVersion": 900,
          "WFWorkflowMinimumClientVersionString": "900", "WFWorkflowOutputContentItemClasses": [],
          "WFWorkflowTypes": [], "WFQuickActionSurfaces": []}
    if key_question:
        sc["WFWorkflowImportQuestions"] = [{"ActionIndex": 0, "Category": "Parameter", "DefaultValue": "",
                                            "ParameterKey": "WFTextActionText", "Text": KEY_QUESTION}]
    return sc


def morning():
    k, ka = key_action(); acts = [ka]; f = {"event": plain("morning")}
    s, a = find("Sleep", "End Date"); acts.append(a)
    v, a = details(s, "Value"); acts.append(a); f["sleep_values"] = token_string("Value", v)
    d, a = details(s, "Duration"); acts.append(a); f["sleep_durations"] = token_string("Duration", d)
    for key, label, latest in [("hrv", "Heart Rate Variability", False), ("resting_hr", "Resting Heart Rate", True),
                               ("resp_rate", "Respiratory Rate", False)]:
        h, a = find(label, None if latest else "End Date", latest_one=latest); acts.append(a)
        x, a = details(h, "Value"); acts.append(a); f[key] = token_string("Value", x)
    _, a = post_json(k, f); acts.append(a)
    return shortcut(acts, 59511, 1440408063, key_question=True)


def night():
    k, ka = key_action(); acts = [ka]; f = {"event": plain("night")}
    for key, label in [("steps", "Steps"), ("active_kcal", "Active Calories"), ("exercise_min", "Exercise Minutes")]:
        h, a = find(label, "Start Date"); acts.append(a)
        x, a = details(h, "Value"); acts.append(a); f[key] = token_string("Value", x)
    _, a = post_json(k, f); acts.append(a)
    return shortcut(acts, 59511, 463140863, key_question=True)


def send_to_nudge():
    """Helper every event Shortcut calls: posts its input text as the event and outputs the reply."""
    k, ka = key_action()
    p, pa = post_json(k, {"event": var_string({"Type": "ExtensionInput"})})
    out = {"WFWorkflowActionIdentifier": "is.workflow.actions.output",
           "WFWorkflowActionParameters": {"UUID": uid(), "WFOutput": token_string("Contents of URL", p)}}
    sc = shortcut([ka, pa, out], 59446, 4282601983, key_question=True)
    sc["WFWorkflowHasShortcutInputVariables"] = True
    sc["WFWorkflowInputContentItemClasses"] = ["WFStringContentItem"]
    sc["WFWorkflowOutputContentItemClasses"] = ["WFStringContentItem"]
    return sc


def event_shortcut(event):
    t, ta = text_action(event)
    _, ra = run_send("Text", t)
    return shortcut([ta, ra], 59446, 4282601983)


def tell_nudge():
    d = uid()
    dictate = {"WFWorkflowActionIdentifier": "is.workflow.actions.dictatetext",
               "WFWorkflowActionParameters": {"UUID": d, "WFDictateTextStopListening": "After Pause"}}
    t = uid()
    txt = {"WFWorkflowActionIdentifier": "is.workflow.actions.gettext",
           "WFWorkflowActionParameters": {"UUID": t, "WFTextActionText": token_string("Dictated Text", d, prefix="note: ")}}
    _, ra = run_send("Text", t)
    note = {"WFWorkflowActionIdentifier": "is.workflow.actions.notification",
            "WFWorkflowActionParameters": {"UUID": uid(), "WFNotificationActionTitle": plain("Nudge"),
                                           "WFNotificationActionBody": plain("Got it. Reply coming in today's thread."),
                                           "WFNotificationActionSound": False}}
    return shortcut([dictate, txt, ra, note], 59658, 4271458815)


def car():
    """Car connects: log drive_start; the endpoint replies with the brief, which is read aloud."""
    t, ta = text_action("drive_start")
    r, ra = run_send("Text", t)
    speak = {"WFWorkflowActionIdentifier": "is.workflow.actions.speaktext", "WFWorkflowActionParameters": {
        "UUID": uid(), "WFText": token_string("Shortcut Result", r), "WFSpeakTextWait": True}}
    return shortcut([ta, ra, speak], 59783, 4251333119)


EVENTS = {
    "Nudge Drive End": "drive_end",
    "Nudge Office In": "office_in",
    "Nudge Office Out": "office_out",
    "Nudge Instagram Open": "instagram open",
    "Nudge Instagram Close": "instagram close",
    "Nudge X Open": "x open",
    "Nudge X Close": "x close",
}


def all_shortcuts():
    return [("Send to Nudge", send_to_nudge()), ("Nudge Morning", morning()), ("Nudge Night", night()),
            ("Tell Nudge", tell_nudge()), ("Nudge Car", car())] + [(n, event_shortcut(e)) for n, e in EVENTS.items()]


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for name, sc in all_shortcuts():
        with open(os.path.join(out, f"{name} (unsigned).shortcut"), "wb") as fh:
            plistlib.dump(sc, fh, fmt=plistlib.FMT_BINARY)
        print("built", name, len(sc["WFWorkflowActions"]), "actions")
