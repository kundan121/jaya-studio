r"""JAY-83 clean-up card (9 Dec 2026): which files in the C:\work test folder may be deleted, named file by file.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_cleanup_r2.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]
M = 'C:\\work\\studio_media_r2\\models\\'
DUP = ['diffusion_models\\ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors', 'text_encoders\\gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors',
       'vae\\ltx-2.5-video-vae-bf16.safetensors', 'vae\\ltx-2.5-audio-vae-bf16.safetensors', 'latent_upscale_models\\ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors',
       'diffusion_models\\Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf', 'diffusion_models\\Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf',
       'diffusion_models\\relayvsr_x4_int8_convrot.safetensors', 'vae\\relayvsr_flash_vae_x4_fp32.safetensors',
       'checkpoints\\sensenova_u1.6_8b_mot_bf16.safetensors', 'loras\\sensenova_u1.6_8b_mot_8step_lora_bf16.safetensors']
LOSE = ['diffusion_models\\ltx-2.5-22b-dev-transformer-comfy-int8-convrot.safetensors (LTX dev, 20.0 GB)',
        'loras\\ltx-2.5-22b-distilled-lora-450-bf16.safetensors (only used with LTX dev, 8.3 GB)',
        'loras\\ltx-2.5-22b-ic-lora-refine-details-1.0.safetensors (Refine-Details, 1.2 GB)',
        'diffusion_models\\qwen_image_2.1_bf16.safetensors, text_encoders\\qwen3vl_8b_bf16.safetensors, vae\\qwen_image_2.1_vae_bf16.safetensors (Qwen-Image-2.1, evaluation-only, 30.2 GB)',
        'diffusion_models\\seedvr2_7b_fp16.safetensors, diffusion_models\\seedvr2_7b_sharp_fp16.safetensors, vae\\seedvr2_ema_vae_fp16.safetensors (SeedVR2, 31.2 GB)',
        'qa\\dinov3-vitl16\\ (whole folder: model.safetensors, config.json, preprocessor_config.json; 1.1 GB)',
        'loras\\TEST_synthetic_wan22_rank8_q8check.safetensors (synthetic test LoRA, 0.05 GB)']
MARK = ' Each file\'s ".verified" marker file next to it goes too. Nothing outside C:\\work\\studio_media_r2\\models is touched; the logs folder stays.'

def q(id, prompt, options):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": True, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}
questions = [
    q("dup_winners", "The 11 winning files are now on D:\\studio_media\\models, sha256-verified, and ComfyUI reads them from there. "
      "May I delete their now-duplicate copies on C: (104.0 GB)? Files, all under " + M + ": " + "; ".join(DUP) + "." + MARK, [
        ("delete", "Yes, delete these 11 C: copies", "Frees 104 GB on C:. The verified D: copies stay."),
        ("keep", "No, keep them as a second copy", "Nothing is deleted.")]),
    q("losers", "Test files that lost in round 2 and are not in the line-up (92.1 GB). May I delete them? All under " + M + ": "
      + "; ".join(LOSE) + "." + MARK, [
        ("delete", "Yes, delete all of these", "Frees 92 GB on C:. Any of them can be downloaded again later (checksums are in model_checksums.csv)."),
        ("keep_dinov3", "Delete all except the DINOv3 folder", "DINOv3 stays for a later identity-metric re-test (1.1 GB)."),
        ("keep", "No, keep them all", "Nothing is deleted.")]),
    q("wan_fp8", "Wan 2.2 fp8_scaled experts (the CFG-split speed route you didn't pick, licence OK): " + M + "diffusion_models\\wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors and "
      + M + "diffusion_models\\wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors (26.6 GB). What should happen to them?" + MARK, [
        ("delete", "Delete both", "Frees 26.6 GB. They can be downloaded again if a one-clip rush on both cards is ever needed."),
        ("move_d", "Copy them to D: (verified) and then delete the C: copies", "Keeps the 30-min both-card route available on D: (26.6 GB of D:)."),
        ("keep", "Keep them on C:", "Nothing is deleted.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-r2-cleanup:v1",
        "title": "Round 2 clean-up: may I delete these named test files in C:\\work?",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "supersedeOnUserComment": False,
                    "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}
card["payload"]["questions"] = [{"id": x["id"], "prompt": x["prompt"], "selectionMode": "single", "allowOther": True,
                                 "options": [{"id": o["id"], "label": o["label"], "description": o["description"]} for o in x["options"]]
                                 + [{"id": "paperclip_custom_answer", "label": "Other", "freeText": True}]} for x in questions]
json.dump(card, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("card written:", sys.argv[1], "| questions:", [x["id"] for x in questions])
if "--post" in sys.argv:
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    req = urllib.request.Request(f"{base}/api/issues/{issue}/interactions", data=json.dumps(card).encode("utf-8"), method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"], "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
            print("HTTP", r.status, json.dumps({k: res.get(k) for k in ("id", "kind", "status", "continuationPolicy")}))
    except urllib.error.HTTPError as e:
        sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")
