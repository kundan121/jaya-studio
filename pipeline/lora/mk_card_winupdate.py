r"""JAY-9 card (9 Dec 2026): Windows Update restarts kill long training runs; system setting -> owner decides.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_winupdate.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]
questions = [{
    "id": "win_update", "answerMode": "single_select", "required": True, "customAnswer": {"enabled": True},
    "prompt": "Windows Update restarted the PC at 05:55 today (a planned OS upgrade, not a crash), which stopped both LoRA "
              "trainings. I restarted them at 11:58 from their epoch-2 weights, and they now save their full training state "
              "every 2 epochs, so another restart costs at most about 2.5 h per lead. The runs still need about 17 h "
              "(Hollis) and 21 h (Mosh), and the LTX trial after them several hours on both cards. How should restarts be "
              "handled? Changing update settings is a system setting, so it's your call.",
    "options": [
        {"id": "owner_pause", "label": "I'll pause Windows Update for 1 week myself (recommended)",
         "description": "Settings > Windows Update > Pause updates > 1 week. Nothing for me to change; updates resume by themselves."},
        {"id": "agent_pause", "label": "You pause it for 7 days",
         "description": "I set the same 7-day pause Settings uses (Windows Update UX pause keys in the registry), "
                        "record it on this task, and it ends by itself after 7 days."},
        {"id": "leave", "label": "Leave updates as they are",
         "description": "If Windows restarts again, I resume each run from its last saved state."},
    ]}]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:win-update-restarts:v1",
        "title": "Windows Update restarts stop long GPU runs",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "supersedeOnUserComment": False,
                    "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}
card["payload"]["questions"] = [{"id": x["id"], "prompt": x["prompt"], "selectionMode": "single", "allowOther": True,
                                 "options": [{"id": o["id"], "label": o["label"], "description": o["description"]} for o in x["options"]]
                                 + [{"id": "paperclip_custom_answer", "label": "Other", "freeText": True}]} for x in questions]
json.dump(card, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if "--post" in sys.argv:
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    req = urllib.request.Request(f"{base}/api/issues/{issue}/interactions", data=json.dumps(card).encode("utf-8"), method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"],
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
            print("HTTP", r.status, res.get("id"), res.get("status"))
    except urllib.error.HTTPError as e:
        sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")
