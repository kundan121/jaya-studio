r"""JAY-83 decision card (8 Dec 2026): disk space, gated Hugging Face access, LTX custom nodes.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_r2.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]

def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}

questions = [
    q("disk", "Disk space. Round 2 needs about 105 GB of model files plus ~15 GB of test output (SenseNova-U1.6 bf16 35 GB, "
      "LTX-2.5 int8 model + distilled LoRA + text encoder + VAEs + Refine-Details LoRA 50 GB, SeedVR2 7B 17 GB, DINOv3 1.2 GB). "
      "D: has only 25 GB free (your own folders on D: are untouched). E: has 193 GB free. How should I get the space?", [
        ("e_test", "Use a test-only folder on E: (recommended)",
         "I put round-2 weights in E:\\studio_media_r2 as an exception to the 'large files on D:' rule. After you approve the line-up, "
         "winners move to D:; I ask you before removing anything."),
        ("free_d", "I will free about 120 GB on D: myself", "When D: shows at least 120 GB free I download to D:\\studio_media as normal."),
        ("delete_named", "Delete three unused files on D: (46 GB) and test the rest at int8 only",
         "D:\\studio_media\\models\\wan_official (umt5 .pth + Wan2.1 VAE .pth, 11.1 GB, only used by the failed sequence-parallel test), "
         "text_encoders\\umt5_xxl_fp8_e4m3fn_scaled.safetensors (6.3 GB, fp16 is used), and the two Bernini-R fp8 files (29.0 GB, fallback only). "
         "Not enough for full-precision tests of everything.")]),
    q("hf_gated", "Gated downloads. LTX-2.5 (and its Refine-Details LoRA) and DINOv3 are gated on Hugging Face, and we have no token. "
      "This is an account action only you can do: (1) signed in on huggingface.co, accept the terms on Lightricks/LTX-2.5 and "
      "Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details (accepting = agreeing to the LTX-2.x Community Licence; free under US$10M revenue), "
      "and request access on facebook/dinov3-vitl16-pretrain-lvd1689m (Meta reviews it by hand); (2) create a READ-only token and save it as a "
      "Paperclip secret named HF_TOKEN available to the Studio Pipeline Engineer. Never paste it in a comment. Which do you want?", [
        ("both", "Both: I will do the steps for LTX-2.5 and DINOv3", "I test everything on the task."),
        ("ltx_only", "LTX-2.5 only", "DINOv3 is skipped; check 3 stays on CLIP ViT-L-14 (DINOv2 compared as a stand-in)."),
        ("dino_only", "DINOv3 only", "No LTX-2.5 tests; SeedVR2 is the only upscaler tested."),
        ("neither", "Neither", "I test SenseNova-U1.6 and SeedVR2 only and finish the survey.")]),
    q("ltx_nodes", "Software install. The Refine-Details LoRA's recommended tiled 4K upscale needs Lightricks' ComfyUI-LTXVideo custom nodes "
      "(not built in). Install = git clone at commit ced6bad (12 Nov 2026) into the ComfyUI custom_nodes folder and add colour-science, "
      "openimageio, ninja and diffusers to the ComfyUI Python env (kornia, einops, transformers are already there; I save the package list first). "
      "No drivers, services or system settings change. Code licence: LTX-2 Community Licence. Approve?", [
        ("install", "Yes, install it", "Full test of Refine-Details as Lightricks recommends it."),
        ("native_only", "No; test with built-in nodes only", "One untiled pass; the card says results are weaker, so the comparison favours SeedVR2."),
        ("skip", "No; skip the Refine-Details test", "SeedVR2 is benchmarked alone.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-r2-setup:v1",
        "title": "Model refresh round 2: disk space, gated downloads, one software install",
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
