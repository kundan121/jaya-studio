r"""JAY-83 decision card (8 Dec 2026): disk space, gated Hugging Face access, LTX custom nodes.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_r2.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]

def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}

questions = [
    q("hf_token", "Hugging Face token check. You chose 'both' on the earlier card (f0afafb6). As of 12:40 on 8 Dec, no HF_TOKEN reaches my runs, "
      "so LTX-2.5 (video tests and the Refine-Details upscale) and DINOv3 can't be downloaded. Everything else is done and in the document "
      "model-refresh-r2 (revision 3). Steps, only you can do them: on huggingface.co accept the terms on Lightricks/LTX-2.5 and "
      "Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details, request access on facebook/dinov3-vitl16-pretrain-lvd1689m, create a READ-only token "
      "and save it as the Paperclip secret HF_TOKEN available to the Studio Pipeline Engineer (never in a comment). Answering wakes me; "
      "the new run picks up the token, downloads about 50 GB (about 75 minutes) and runs the tests.", [
        ("done_all", "Done: token saved, LTX terms accepted, DINOv3 granted", "I download and test everything."),
        ("done_ltx", "Done for LTX-2.5; DINOv3 still waiting for Meta", "I test LTX-2.5 now and DINOv3 when access arrives."),
        ("skip_ltx", "Skip LTX-2.5; finish without it",
         "I recommend from the results so far: Wan 2.2 stays for video, RelayVSR becomes the upscaler, CLIP stays the identity metric."),
        ("later", "Not yet; I will do it later", "I keep the task blocked on this card; nothing else needs you meanwhile.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-r2-hftoken:v1",
        "title": "Model refresh round 2: Hugging Face token still missing",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "supersedeOnUserComment": False,
                    "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}
# legacy mirror of the same questions (Other = free text)
card["payload"]["questions"] = [{"id": x["id"], "prompt": x["prompt"], "selectionMode": "single", "allowOther": True,
                                 "options": [{"id": o["id"], "label": o["label"], "description": o["description"]} for o in x["options"]]
                                 + [{"id": "paperclip_custom_answer", "label": "Other", "freeText": True}]} for x in questions]
json.dump(card, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("card written:", sys.argv[1], "| questions:", [x["id"] for x in questions])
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
