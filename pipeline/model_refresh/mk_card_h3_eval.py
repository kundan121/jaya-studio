r"""JAY-107 decision card (9 Dec 2026): which H3 route to test (custom node install or native-only).
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_h3_eval.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]

def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}

questions = [
    q("route", "H3 test route. ComfyUI on its own can't load the HyperFlow Flash build the brief names (GGUF or INT8): it needs "
      "Video-Rebirth's ComfyUI-HyperFlow-Flash custom node. Installing it means a git clone of commit 356649c (v1.1.1, GPL-3.0, "
      "4 Python files, only dependency gguf, which is already installed) into D:\\studio_media\\comfyui\\custom_nodes. No drivers, "
      "services, pip installs or system settings change. All weights stay evaluation-only in C:\\work. Which route should I test?", [
        ("flash_node", "Install the node and test Flash INT8 (recommended)",
         "The model your research pointed to, in the vendor's 24 GB setup. 16.4 GB more to download; the vendor measured "
         "about 400 s per 5 s clip on a 3090. 6 clips, about 1 GPU-hour."),
        ("native_only", "No install: test the native Comfy-Org pruned fp8 + 4-step turbo LoRA",
         "Built-in nodes only. 23 GB more to download. This is the pruned full model with an early (v0.1) speed LoRA, "
         "not Flash. Speed on a 3090 is unmeasured. I add the file to the licence-register row."),
        ("both", "Install the node and test both routes",
         "12 clips. Shows whether Flash's compression costs likeness. About 2–3 GPU-hours, the top of the budget."),
        ("stop", "Stop the H3 test", "I close the task with this finding. The shared files that are downloading stay in C:\\work "
         "until you approve a named deletion.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:h3-route:v1",
        "title": "MiniMax H3 test: one custom node needed for the Flash build",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "supersedeOnUserComment": False,
                    "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}
card["payload"]["questions"] = [{"id": x["id"], "prompt": x["prompt"], "selectionMode": "single", "allowOther": True,
                                 "options": [{"id": o["id"], "label": o["label"], "description": o["description"]} for o in x["options"]]
                                 + [{"id": "paperclip_custom_answer", "label": "Other", "freeText": True}]} for x in questions]
json.dump(card, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("card written:", sys.argv[1])
if "--post" in sys.argv:
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    req = urllib.request.Request(f"{base}/api/issues/{issue}/interactions", data=json.dumps(card).encode("utf-8"), method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
            print("HTTP", r.status, json.dumps({k: res.get(k) for k in ("id", "kind", "status", "continuationPolicy")}))
    except urllib.error.HTTPError as e:
        sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")
