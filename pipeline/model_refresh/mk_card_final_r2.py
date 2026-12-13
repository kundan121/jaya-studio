r"""JAY-83 final approval card (9 Dec 2026): line-up per job after round 2, LTX-2.5 licence, Wan speed route, CLIP gate,
deletion of the two power-cut .part files, where production weights live.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_final_r2.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]

def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}

questions = [
    q("video", "Video engine (shot animation). Results are in the model-refresh-r2 document, section 1.8. LTX-2.5 distilled renders a 5 s 720p "
      "shot in about 2.5 min; Wan 2.2 Q8 + sage takes about 50 min. On Continuity QA LTX is at least as good: 16/72 frames pass over 3 seeds "
      "(57% with the tail check set aside), against 2/18 (39%) for Wan Q8 on one seed. No model passes two-character shots yet; that needs the "
      "character LoRAs. Using LTX-2.5 means accepting the LTX-2.x Community Licence: free commercial use while the company's annual revenue is "
      "under US$10M (a paid licence above that), Lightricks may restrict use remotely, and AI content must be disclosed where the law requires it. "
      "Which engine?", [
        ("ltx_main", "LTX-2.5 distilled as the main engine, Wan 2.2 Q8 kept as fallback (recommended)",
         "I record your acceptance in the licence register (commercial use: yes, under US$10M revenue), and character video "
         "LoRAs (JAY-9) are trained for LTX-2.5. Wan stays installed for shots LTX gets wrong."),
        ("wan_only", "Stay on Wan 2.2 Q8 only", "No LTX licence. About 20x slower: a 10-minute episode is about 50 h of rendering on two cards, against 2.5 h."),
        ("more_tests", "Run more Wan seeds first, then decide", "About 6 h more on both cards (2 more seeds per shot) to make the quality comparison firmer.")]),
    q("wan_route", "Wan 2.2 settings (used as fallback, or as main if you stay on Wan). Sage attention is quality-neutral on our test "
      "(frames 31.9 dB from no-sage, same QA). fp8 + CFG split does one clip on both cards in 30 min; two Q8 + sage lanes do two clips in 50 min, "
      "the same output per hour.", [
        ("q8_sage_lanes", "Q8 + sage attention, one clip per card (recommended)", "Model files already approved; just turns on sage."),
        ("fp8_split", "fp8 + sage + CFG split on both cards", "Fastest single clip (30 min); uses the fp8 files (already licence-checked)."),
        ("q8_plain", "Keep Q8 without sage", "70 min per clip.")]),
    q("other_jobs", "Other jobs (sections 1.1–1.3, 1.7, 1.9): keep Qwen-Image-Edit-2511 for keyframes (Qwen-Image-2.1 and SenseNova-U1.6 did "
      "not beat it); keep Qwen-Image-2512 for backgrounds; add SenseNova-U1.6 (Apache-2.0) for props with readable text only, never characters; "
      "use RelayVSR x4 (Apache-2.0) as the final upscaler (most faithful, 140 s per clip; LTX Refine-Details redraws faces and takes 15–85 min); "
      "keep CLIP as the identity metric (DINOv3 was no better). Approve these?", [
        ("approve_all", "Approve all of these (recommended)", "model_lineup.json and the licence register are updated to match."),
        ("approve_no_sensenova", "Approve, but no SenseNova-U1.6 for props", "Props stay on Qwen-Image-2512; sign text is fixed by hand.")]),
    q("clip_gate", "Identity gate (Continuity QA check 3). At the current CLIP gate of 0.80, 71% of known off-model crops still pass. "
      "A gate of about 0.88 would catch more of them but reject more good takes too. Changing it is a Character Bible change (version bump).", [
        ("keep_080", "Keep 0.80 for now", "Revisit when the character LoRAs are trained."),
        ("test_088", "Test 0.88 on the approved keyframes first, then ask me again (recommended)",
         "I measure how many approved takes 0.88 would reject and bring a Bible v1.3 proposal if it holds."),
        ("raise_088", "Raise to 0.88 now", "Bible bump to the next version with this change.")]),
    q("delete_bad", "Deletion request. The power cut corrupted two partial downloads; they were re-downloaded and verified, and the bad copies were "
      "set aside, not deleted. May I delete exactly these two files (35.8 GB together)? "
      "C:\\work\\studio_media_r2\\models\\diffusion_models\\ltx-2.5-22b-dev-transformer-comfy-int8-convrot.safetensors.part.bad_powercut_20261208 and "
      "C:\\work\\studio_media_r2\\models\\diffusion_models\\wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors.part.bad_powercut_20261208. "
      "Nothing else is removed.", [
        ("delete", "Yes, delete those two files", "Frees 35.8 GB on C:."),
        ("keep", "No, keep them", "They stay where they are.")]),
    q("weights_home", "Where production weights live. The LTX-2.5 files used (about 40 GB: distilled transformer, Gemma-4 text encoder, VAEs, "
      "upscaler) are in C:\\work\\studio_media_r2 under your test-only exception. D: has only 25 GB free, so they can't move to D: yet. "
      "The losing test files (SenseNova bf16 35 GB, SeedVR2 17 GB, LTX dev 22 GB, Qwen-2.1 30 GB) would stay where they are until you approve "
      "removing them by name.", [
        ("keep_c_work", "Keep the winners in C:\\work for now and run production from there (recommended)",
         "Extends your exception to production LTX weights until D: has room. I back up checksums as usual."),
        ("move_e", "Move the winners to E:\\studio_media", "E: has about 190 GB free; copy, verify sha256, then point ComfyUI there. The C: copies stay until you approve removing them."),
        ("free_d", "I will free space on D:, then move them there", "I wait for D: to have at least 60 GB free.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-r2-final:v1",
        "title": "Model refresh round 2 results: approve the line-up, LTX-2.5 licence, one deletion",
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
