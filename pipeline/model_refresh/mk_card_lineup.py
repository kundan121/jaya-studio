r"""JAY-62 line-up approval card (7 Dec 2026). One card; the earlier decisions card (0efd026e) is already answered.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_lineup.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]


def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}


questions = [
    q("lineup", "Approve the model line-up in the 'model-refresh' document on this task (sample sheets attached there)? In short: "
      "keyframes = Qwen-Image-Edit-2511 from the approved sheets (bf16 for finals), plus HiDream-O1 for Hollis-only full-body shots; "
      "prompt-only images = Qwen-Image-2512; video = Wan 2.2 I2V/FLF2V at fp16; two characters = Qwen-Edit two-character keyframe then Wan I2V "
      "(Bernini-R as fallback); motion transfer = Wan Animate-2; frame rate = RIFE 4.26. All Apache-2.0 or MIT. Nothing open has replaced Wan 2.2.", [
        ("approve", "Approve the line-up as written", "I mark the chosen rows 'approved' in the licence register and switch the pipeline defaults. Rejected candidates stay on disk until you approve removing named files."),
        ("approve_no_hidream", "Approve, but without HiDream-O1", "Same, Qwen-Image-Edit only for character keyframes."),
        ("hold", "Hold: I want to review first / more tests", "Nothing changes; tell me which test in the answer.")]),
    q("anime_base", "Channels B/C anime base for our private character LoRAs (Illustrious is out, per your answer). Which base(s)?", [
        ("zimage", "Z-Image (base) only (recommended)", "Official Tongyi model, Apache-2.0, clear provenance. Train B/C LoRAs on it."),
        ("zimage_zanime", "Z-Image, plus Z-Anime for style", "Z-Anime gave the best anime look but its maker does not disclose the 15K training images (provenance risk)."),
        ("animagine", "Animagine XL 4.0 (SDXL)", "Older and weaker on prompt detail, but fast (16 s per image) and OpenRAIL++-M.")]),
    q("multigpu", "Default way to use both 3090s (no NVLink; WSL sequence-parallel did not fit in RAM, see document §2)?", [
        ("both", "Batches: one take per card; single urgent shots: CFG split (recommended)", "1.76x throughput for batches (two servers 8188/8189); 1.6x faster single takes on the dual server 8190. Same output quality."),
        ("cfg_only", "Always CFG split on one dual server", "Simpler: one server, 1.6x per take, but no gain for CFG-1 models such as Animate-2."),
        ("per_card", "Always one take per card", "Best throughput, no fast single-shot mode.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-lineup:v1",
        "title": "Approve the model line-up (JAY-62 model refresh)",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}

json.dump(card, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("card written:", sys.argv[1], "| questions:", [x["id"] for x in questions])
if "--post" in sys.argv:
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    req = urllib.request.Request(f"{base}/api/issues/{issue}/interactions", data=json.dumps(card, ensure_ascii=False).encode("utf-8"), method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"],
                                          "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
            print("HTTP", r.status, json.dumps({k: res.get(k) for k in ("id", "kind", "status", "continuationPolicy")}))
    except urllib.error.HTTPError as e:
        sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")
