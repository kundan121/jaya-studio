r"""JAY-9 card (10 Dec 2026): owner asked whether GPU-Z helps find why card 1 throttles. Running it loads a driver -> owner decides.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_gpuz.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]
questions = [{
    "id": "gpuz", "answerMode": "single_select", "required": True, "customAnswer": {"enabled": True},
    "prompt": "GPU-Z can confirm the cause on card 1: memory temperature, power drawn through each cable, and PCIe link. "
              "Using it is an install decision, because GPU-Z loads a small hardware-monitoring driver while it is open. "
              "How do you want to do it?",
    "options": [
        {"id": "owner_runs", "label": "I'll run GPU-Z myself and post a screenshot",
         "description": "Sensors tab for the ASUS card while Mosh trains: Memory Junction Temperature, PerfCap Reason, "
                        "8-Pin #1/#2 Power, PCIe Slot Power. Graphics Card tab: Bus Interface."},
        {"id": "agent_portable", "label": "You download and run it (recommended)",
         "description": "Official GPU-Z from TechPowerUp, standalone mode (no installation). Saved in D:\\studio_media\\tools\\gpuz. "
                        "It logs sensors for 10 min while Mosh trains, then closes. I post the numbers here and add GPU-Z to the "
                        "tools list. Nothing else is changed."},
        {"id": "skip", "label": "Don't bother, I'll fix airflow/slot first",
         "description": "No software; I re-measure with nvidia-smi after your hardware change."},
    ]}]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:gpuz-card1:v1",
        "title": "Check card 1 with GPU-Z?",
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
