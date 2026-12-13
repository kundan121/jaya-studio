r"""JAY-9 card (9 Dec 2026): install the LTX-2 trainer in WSL studio-sp + download the bf16 training files; WSL RAM limit.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_ltx_install.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]


def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}


questions = [
    q("install", "Install for the LTX-2.5 LoRA trial (you chose 'try LTX in WSL across both cards'). Everything goes inside the existing "
      "WSL Linux system studio-sp; nothing on Windows changes. (1) uv, Astral's Python package manager: one program, Linux side only. "
      "(2) Lightricks' LTX-2 trainer: git clone of github.com/Lightricks/LTX-2 at a fixed commit into /opt/ltx2. "
      "(3) 'uv sync' builds its own Python environment with torch (CUDA 13.2 build), triton, bitsandbytes, optimum-quanto, accelerate "
      "and peft. The package also pulls in wandb, google-genai and openai; I leave them switched off and they make no calls. "
      "(4) Two downloads from the Lightricks/LTX-2.5 repo you already accepted, 63.6 GB in total, into D:\\studio_media\\models: "
      "ltx-2.5-22b-dev-transformer-bf16 (39.1 GB) and gemma4-12b-with-proj-ltx-2.5-bf16 (24.5 GB). Each is checked against its "
      "sha256 and added to the registers. D: then has about 60 GB free. Approve?", [
        ("install", "Yes, install and download (recommended)",
         "When the image LoRAs finish, I run the trial on both cards: int8 weights, 8-bit optimiser, gradient checkpointing, "
         "FSDP across the two 3090s, short low-resolution clips first. If it does not fit in 24 GB per card, I stop and report back; "
         "I delete nothing without asking you."),
        ("no", "No, don't install", "No LTX LoRA for now. The image LoRAs carry on, and I come back to you about the video LoRA."),
    ]),
    q("wsl_ram", "WSL memory limit. WSL may use at most 62 GB of the PC's 128 GB right now. While loading, each card's process "
      "holds part of the 39 GB model in RAM, and the earlier Wan split test failed for lack of RAM. To raise the limit I would write "
      "C:\\Users\\Admin\\.wslconfig with memory=110GB. That is a system setting: it also applies to Docker Desktop's WSL, and it takes "
      "effect after 'wsl --shutdown' (no reboot). Windows keeps at least 18 GB.", [
        ("if_needed", "Raise it only if the first try runs out of RAM (recommended)",
         "I try with 62 GB first. If loading fails for lack of RAM, I write .wslconfig, shut WSL down while nothing is using it, and retry."),
        ("now", "Raise it now", "I write .wslconfig before the first try."),
        ("no", "Don't change it", "If 62 GB isn't enough, the trial stops there and I report back."),
    ]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:ltx-wsl-install:v1",
        "title": "LTX-2.5 LoRA trial: install the trainer in WSL, and the WSL memory limit",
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
                                 headers={"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"],
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
            print("HTTP", r.status, json.dumps({k: res.get(k) for k in ("id", "kind", "status", "continuationPolicy")}))
    except urllib.error.HTTPError as e:
        sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")
