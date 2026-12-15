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
    return shortcut([ta, ra], 59783, 4251333119)


# ---------------- Phone agent (15 Dec 2026) ----------------

def act(ident, params):
    u = params.setdefault("UUID", uid())
    return u, {"WFWorkflowActionIdentifier": "is.workflow.actions." + ident, "WFWorkflowActionParameters": params}


def var_input(name, u):
    return {"Type": "Variable", "Variable": token_attachment(name, u)}


def cond(group, mode, inp=None, op=None, value=None):
    p = {"GroupingIdentifier": group, "WFControlFlowMode": mode}
    if mode == 0:
        p["WFInput"] = inp
        p["WFCondition"] = op
        if value is not None:
            p["WFConditionalActionString"] = value
    return act("conditional", p)[1]


def dict_value(dict_uuid, key):
    return act("getvalueforkey", {"WFDictionaryKey": key, "WFInput": token_attachment("Dictionary", dict_uuid)})


def handle_reply(send_uuid):
    """Speak the reply and do its one safe action. Returns (actions, listen_value_uuid)."""
    acts = []
    d, a = act("detect.dictionary", {"WFInput": token_attachment("Shortcut Result", send_uuid)}); acts.append(a)
    say, a = dict_value(d, "say"); acts.append(a)
    g = uid(); acts.append(cond(g, 0, var_input("Dictionary Value", say), 100))
    acts.append(act("speaktext", {"WFText": token_string("Dictionary Value", say), "WFSpeakTextWait": True})[1])
    acts.append(cond(g, 2))
    url, a = dict_value(d, "open_url"); acts.append(a)
    g = uid(); acts.append(cond(g, 0, var_input("Dictionary Value", url), 100))
    acts.append(act("openurl", {"WFInput": token_attachment("Dictionary Value", url)})[1])
    acts.append(cond(g, 2))
    body, a = dict_value(d, "msg_body"); acts.append(a)
    g = uid(); acts.append(cond(g, 0, var_input("Dictionary Value", body), 100))
    to, a = dict_value(d, "msg_to"); acts.append(a)
    acts.append(act("sendmessage", {"WFSendMessageContent": token_string("Dictionary Value", body),
                                    "WFSendMessageActionRecipients": token_attachment("Dictionary Value", to),
                                    "ShowWhenRun": True})[1])
    acts.append(cond(g, 2))
    rem, a = dict_value(d, "reminder"); acts.append(a)
    g = uid(); acts.append(cond(g, 0, var_input("Dictionary Value", rem), 100))
    acts.append(act("addnewreminder", {"WFCalendarItemTitle": token_string("Dictionary Value", rem)})[1])
    acts.append(cond(g, 2))
    listen, a = dict_value(d, "listen"); acts.append(a)
    return acts, listen


def nudge_agent():
    """'Hey Siri, Nudge Agent': listen -> server thinks -> speak -> act, until the server says listen=no."""
    acts = []
    rep = uid()
    acts.append(act("repeat.count", {"GroupingIdentifier": rep, "WFControlFlowMode": 0, "WFRepeatCount": 20.0})[1])
    d, a = act("dictatetext", {"WFDictateTextStopListening": "After Pause"}); acts.append(a)
    t, a = act("gettext", {"WFTextActionText": token_string("Dictated Text", d, prefix="agent: ")}); acts.append(a)
    r, a = run_send("Text", t); acts.append(a)
    more, listen = handle_reply(r); acts += more
    g = uid(); acts.append(cond(g, 0, var_input("Dictionary Value", listen), 4, "no"))
    acts.append(act("exit", {})[1])
    acts.append(cond(g, 2))
    acts.append(act("repeat.count", {"GroupingIdentifier": rep, "WFControlFlowMode": 2})[1])
    return shortcut(acts, 59658, 4271458815)


def nudge_brief():
    """Driving Focus on: ask the server; morning commute = brief, later = offer saved links, else silence."""
    t, ta = text_action("brief")
    r, ra = run_send("Text", t)
    acts = [ta, ra]
    more, listen = handle_reply(r); acts += more
    g = uid(); acts.append(cond(g, 0, var_input("Dictionary Value", listen), 4, "yes"))
    acts.append(act("runworkflow", {"WFWorkflowName": "Nudge Agent", "WFWorkflow": {"workflowName": "Nudge Agent", "isSelf": False},
                                    "WFShowWorkflow": False})[1])
    acts.append(cond(g, 2))
    return shortcut(acts, 59783, 4251333119)


def save_for_drive():
    """Share Sheet: send a link to the Reading list."""
    t, a1 = act("gettext", {"WFTextActionText": token_string("Shortcut Input", None, prefix="save: ")})
    a1["WFWorkflowActionParameters"]["WFTextActionText"] = {"Value": {"attachmentsByRange": {"{6, 1}": {"Type": "ExtensionInput"}},
                                                                      "string": "save: " + OBJ}, "WFSerializationType": "WFTextTokenString"}
    r, a2 = run_send("Text", t)
    _, a3 = act("notification", {"WFNotificationActionTitle": plain("Nudge"), "WFNotificationActionBody": token_string("Shortcut Result", r),
                                 "WFNotificationActionSound": False})
    sc = shortcut([a1, a2, a3], 59511, 4292093695)
    sc["WFWorkflowHasShortcutInputVariables"] = True
    sc["WFWorkflowInputContentItemClasses"] = ["WFURLContentItem", "WFSafariWebPageContentItem", "WFStringContentItem"]
    sc["WFWorkflowTypes"] = ["ActionExtension"]
    return sc


def loc_prop(u, prop):
    return {"Type": "ActionOutput", "OutputName": "Current Location", "OutputUUID": u,
            "Aggrandizements": [{"Type": "WFPropertyVariableAggrandizement", "PropertyName": prop}]}


def located_text(prefix_parts, loc_uuid):
    """Text '<prefix> @<lat>,<lon>'; prefix_parts is a list of str or attachment dicts."""
    string, att = "", {}
    for part in prefix_parts:
        if isinstance(part, str):
            string += part
        else:
            att["{%d, 1}" % len(string)] = part; string += OBJ
    string += " @"; att["{%d, 1}" % len(string)] = loc_prop(loc_uuid, "Latitude"); string += OBJ
    string += ","; att["{%d, 1}" % len(string)] = loc_prop(loc_uuid, "Longitude"); string += OBJ
    return act("gettext", {"WFTextActionText": {"Value": {"attachmentsByRange": att, "string": string}, "WFSerializationType": "WFTextTokenString"}})


def located_event(event):
    l, la = act("getcurrentlocation", {})
    t, ta = located_text([event], l)
    _, ra = run_send("Text", t)
    return shortcut([la, ta, ra], 59446, 4282601983)


def save_place():
    lst, a1 = act("list", {"WFItems": ["home", "office", "gym"]})
    ch, a2 = act("choosefromlist", {"WFInput": token_attachment("List", lst), "WFChooseFromListActionPrompt": "Which place is this?"})
    l, a3 = act("getcurrentlocation", {})
    t, a4 = located_text(["place ", out_ref("Chosen Item", ch)], l)
    r, a5 = run_send("Text", t)
    _, a6 = act("showresult", {"Text": token_string("Shortcut Result", r)})
    return shortcut([a1, a2, a3, a4, a5, a6], 59511, 4292093695)


def social_shortcut(event):
    """App open/close: log it; during office hours the reply is a short nudge, shown as a notification."""
    t, ta = text_action(event)
    r, ra = run_send("Text", t)
    g = uid()
    acts = [ta, ra, cond(g, 0, var_input("Shortcut Result", r), 100),
            act("notification", {"WFNotificationActionTitle": plain("Nudge"),
                                 "WFNotificationActionBody": token_string("Shortcut Result", r),
                                 "WFNotificationActionSound": False})[1],
            cond(g, 2)]
    return shortcut(acts, 59446, 4282601983)


EVENTS = {
    "Nudge Office In": "office_in",
    "Nudge Office Out": "office_out",
    "Nudge Instagram Open": "instagram open",
    "Nudge Instagram Close": "instagram close",
    "Nudge X Open": "x open",
    "Nudge X Close": "x close",
}


def all_shortcuts():
    return [("Send to Nudge", send_to_nudge()), ("Nudge Morning", morning()), ("Nudge Night", night()),
            ("Tell Nudge", tell_nudge()), ("Nudge Car", located_event("drive_start")), ("Nudge Drive End", located_event("drive_end")),
            ("Nudge Gym In", located_event("gym_in")), ("Nudge Gym Out", event_shortcut("gym_out")), ("Nudge Save Place", save_place()),
            ("Nudge Agent", nudge_agent()), ("Nudge Brief", nudge_brief()), ("Save for Drive", save_for_drive())] + [(n, social_shortcut(e) if ("open" in e or "close" in e) else event_shortcut(e)) for n, e in EVENTS.items()]


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for name, sc in all_shortcuts():
        with open(os.path.join(out, f"{name} (unsigned).shortcut"), "wb") as fh:
            plistlib.dump(sc, fh, fmt=plistlib.FMT_BINARY)
        print("built", name, len(sc["WFWorkflowActions"]), "actions")
