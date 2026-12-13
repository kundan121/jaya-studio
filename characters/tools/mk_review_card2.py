r"""Build (and optionally post) the JAY-16 review card, round 2 (1 Dec 2026): the stripe-free Hollis sheets and the nightly backup.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 mk_review_card2.py <out.json> [--post]
Question ids: hollis_sheets (required), backup_schedule (required), hollis_feet (optional).
Needs PAPERCLIP_TASK_ID (and, for --post, PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID).
Round 1 (mk_review_card.py) was answered on 1 Dec 2026 03:59 UTC; do not reuse its idempotency key.
"""
import json
import os
import sys
import urllib.error
import urllib.request

issue = os.environ["PAPERCLIP_TASK_ID"]


def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}


questions = [
    q("hollis_sheets", "Do the new Hollis sheets (no stripes) look right to you? Look at the turnaround first, then the expressions and poses.", [
        ("ok", "Yes, they look right", "I build her creative-pass kit next, and you can start the pass on her too."),
        ("changes", "I want changes", "Write what to change in the box below: a face, a pose, a colour, a view.")]),
    q("backup_schedule", "Nightly backup. The first backup to E: is done and tested. To run it every night I need to create one Windows scheduled task (02:30, only while you are logged in, runs backup_studio.ps1, changes nothing else). May I create it?", [
        ("yes_nightly", "Yes, create the nightly task", "I create it, run it once to prove it works, and tell you how to switch it off."),
        ("manual", "No, I will run it myself when I want", "Nothing is created. The script stays in D:\\youtube_channel\\ops\\backup.")]),
    q("hollis_feet", "You left Hollis's feet to me. I chose bare feet (smooth tan, five toes): the show is indoors, Mosh is barefoot too, and shoes would add a colour and one more thing to keep identical. Keep that?", [
        ("barefoot", "Yes, bare feet", "Nothing changes."),
        ("slippers", "House slippers instead", "I make it a variant with its own sheet."),
        ("shoes", "Shoes instead", "I make it a variant with its own sheet.")], required=False),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:review-hollis-rev2:v1", "title": "Look at the new Hollis sheets (no stripes)",
        "resolverPolicy": "human_only", "continuationPolicy": "wake_assignee",
        "payload": {"version": 1, "questionSet": {"schema": "paperclip.question_set.v1", "questions": questions}}}


def main():
    json.dump(card, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("card written:", sys.argv[1], "| questions:", len(questions), "| required:", [x["id"] for x in questions if x["required"]])
    if "--post" not in sys.argv:
        return
    base = os.environ["PAPERCLIP_API_URL"].rstrip("/")
    base = base[:-4] if base.endswith("/api") else base
    req = urllib.request.Request(f"{base}/api/issues/{issue}/interactions", data=json.dumps(card).encode("utf-8"), method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"], "X-Paperclip-Run-Id": os.environ["PAPERCLIP_RUN_ID"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
            print("HTTP", r.status, json.dumps({k: res.get(k) for k in ("id", "kind", "status", "effectiveResolverPolicy", "continuationPolicy")}))
    except urllib.error.HTTPError as e:
        sys.exit(f"POST failed: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:500]}")


if __name__ == "__main__":
    main()
