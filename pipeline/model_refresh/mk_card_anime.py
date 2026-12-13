r"""JAY-62 anime-base card after the Hugging Face search the owner asked for (card 520f2e42, 7 Dec 2026).
One card; 520f2e42 is already answered.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_card_anime.py <out.json> [--post]
"""
import json, os, sys, urllib.error, urllib.request
issue = os.environ["PAPERCLIP_TASK_ID"]


def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}


questions = [
    q("anime_base", "Channels B/C anime base for our private character LoRAs. I searched Hugging Face for the newest models "
      "(document 'model-refresh' §4, sheets attached). The newest commercially usable one is MOSS-Image (OpenMOSS, Oct 2026, Apache-2.0). "
      "It gave the best images on both test prompts. Which base?", [
        ("moss", "MOSS-Image (recommended)", "Train our LoRAs on MOSS-Image-Base (official recipe), render on MOSS-Image-SFT. ~120 s per image on one 3090. "
         "I download MOSS-Image-Base (~10 GB) only when LoRA training starts."),
        ("zimage", "Z-Image (base)", "Official Tongyi, Apache-2.0, ~77 s per image. Follows prompts well but flatter, more semi-real anime look."),
        ("moss_zimage", "MOSS-Image, with Z-Image kept as backup", "Same as the first option; Z-Image stays installed as a second base if MOSS LoRA training goes badly.")]),
    q("style_aids", "Community style add-ons whose training images are not disclosed (provenance risk): the MOSS anime style LoRA and Z-Anime. Use them?", [
        ("no", "No, official bases only (recommended)", "Cleanest provenance for a monetised channel. Files stay on disk until you approve removing named files."),
        ("explore_only", "Only for style exploration, never in published shots", "We can look at them for ideas; every published shot comes from the official base plus our own LoRA."),
        ("yes", "Yes, allowed in published shots", "Accept the provenance risk for a stronger anime look.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:model-refresh-anime-base:v1",
        "title": "Choose the B/C anime base (JAY-62, Hugging Face search)",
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
