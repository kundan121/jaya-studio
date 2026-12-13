r"""JAY-9 card (9 Dec 2026): owner asked to check Lakonik/pi-H3. Evaluation needs a node install + downloads -> owner decides.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_pih3.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]
questions = [{
    "id": "pih3_eval", "answerMode": "single_select", "required": True, "customAnswer": {"enabled": True},
    "prompt": "pi-H3 (2–4 step adapters on full MiniMax H3, video + audio) claims much less drift from the start image, "
              "which is the exact weakness H3 Flash showed. It has the same MiniMax H3 licence, so this is evaluation only "
              "until your licence covers worldwide display. Testing it needs one new ComfyUI node (ComfyUI-piFlow, "
              "Apache-2.0, commit f259c78) and about 22 GB of downloads to C:\\work\\studio_media_r2\\eval_h3. "
              "It runs on card 0 once the Hollis LoRA finishes (about 15 h). Shall I test it?",
    "options": [
        {"id": "test", "label": "Yes, install and test it, evaluation only (recommended)",
         "description": "Same 3 shots and seeds as H3 Flash/LTX, full Continuity QA, audio judged, 2–3 sample clips posted here. Nothing published or used as training data."},
        {"id": "after_licence", "label": "Wait until I have the licence",
         "description": "Nothing installed or downloaded now; I ask again when you share the licence."},
        {"id": "skip", "label": "Don't test it",
         "description": "Stay on LTX-2.5; no further H3 work."},
    ]}]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:pi-h3-eval:v1",
        "title": "Test pi-H3 (video + audio), evaluation only?",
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
