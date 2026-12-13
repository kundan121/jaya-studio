r"""JAY-62 decision card 1 (7 Dec 2026): disk space for the video round, WSL2 sequence-parallel test, Illustrious licence.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_decisions.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]

def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}

questions = [
    q("video_disk", "Disk space for the video test. D: has 148 GB free and the image test uses about 115 GB of it. "
      "The video candidates at full precision need about 160 GB more (Wan 2.2 fp16 57 GB + text encoder 11 GB, "
      "Bernini-R for two characters 57 GB, Wan Animate-2 35 GB). Most of D: is your own folders (D:\\work 229 GB, D:\\archive 175 GB, "
      "D:\\DockerWSL 275 GB); I will not touch them. How should I get the space?", [
        ("free_d", "I will free about 180 GB on D: myself", "When D: shows at least 180 GB free I download the video round to D:\\studio_media as normal."),
        ("e_test", "Use a test-only folder on E: (194 GB free)", "I put the video test weights in E:\\studio_media_test, as an exception to the 'large files on D:' rule. Winners are moved to D: after you approve the line-up; nothing is deleted without your OK."),
        ("fp8_only", "Test video at fp8 only, no full-precision video test", "Only after the image round, and only if you also approve removing one named file to make room (I would ask with the exact file).")]),
    q("wsl_sp", "Splitting one video across both cards (sequence parallel, e.g. xDiT/Ulysses) does not run on Windows: it needs NCCL, so it needs a Linux (WSL2) "
      "install. The cards have no NVLink bridge (PCIe only). It makes renders faster, not better: both cards still hold the whole model. "
      "ComfyUI's built-in 'CFG split' already gives 1.6x on Windows with an identical image (measured today: 160 s -> 102 s). Should I install it to measure?", [
        ("skip", "No, skip it (recommended)", "I record why in the model-refresh document and use the built-in Windows options."),
        ("install", "Yes, install a WSL2 Ubuntu with PyTorch + xDiT on D: (about 40 GB)", "A new WSL distribution, Python packages and NCCL. Nothing on Windows itself changes.")]),
    q("illustrious", "Licence finding on Illustrious-XL v0.1 (our approved B/C keyframe model). Its card licence is FAIPL-1.0-SD: images it makes are fine to use, "
      "but any LoRA trained on it must be published openly, and the card forbids monetising a closed fine-tune. So we cannot keep a private character LoRA "
      "on it. I marked it 'conditional' in the licence register (nothing deleted). What do you want?", [
        ("no_lora", "Do not train LoRAs on it; test other anime bases (recommended)", "I test Animagine XL 4.0 (OpenRAIL++-M, commercial OK) and Z-Image (Apache-2.0) for Channels B and C."),
        ("open_lora", "It is fine to publish our B/C character LoRAs openly", "We keep Illustrious and publish each LoRA under FAIPL. Anyone could then use our characters' LoRAs."),
        ("keep", "Keep it, decide later", "No change until the Channel B/C characters exist.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-decisions:v1",
        "title": "Model refresh: disk space, multi-GPU install, Illustrious licence",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}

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
