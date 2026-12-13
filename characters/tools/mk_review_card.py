r"""Build (and optionally post) the JAY-16 review card: one ask_user_questions interaction with the decisions for the user.
    D:\studio_media\envs\comfy\python.exe -I mk_review_card.py <out.json> [--post]
--post then POSTs it to /api/issues/{PAPERCLIP_TASK_ID}/interactions and prints the interaction id and status.
Needs PAPERCLIP_TASK_ID (and, for --post, PAPERCLIP_API_URL, PAPERCLIP_API_KEY, PAPERCLIP_RUN_ID) in the environment.
Question ids: sheets, creative_pass, tabby, hollis_feet, mosh_legs, backup, stray_python. Required: sheets, creative_pass, backup, stray_python.
Read the answers from the wake payload (humanResponses / interactionOutcomes) and act on them; see JAY-16_WORKLOG.md.
"""
import json
import os
import sys
import urllib.error
import urllib.request

BS = chr(92)
issue = os.environ["PAPERCLIP_TASK_ID"]


def q(id, prompt, options, required=True):
    return {"id": id, "prompt": prompt, "answerMode": "single_select", "required": required, "customAnswer": {"enabled": True},
            "options": [{"id": i, "label": lab, "description": d} for i, lab, d in options]}


questions = [
    q("sheets", "Do the model sheets for Hollis and Mosh look right to you?", [
        ("ok", "Yes, they look right", "I will set up the creative pass and wait for it."),
        ("changes", "I want changes", "Write what to change in the box below: a face, a pose, a colour, a view.")]),
    q("creative_pass", "Who does the human creative pass? This is the hand-made redraw of the faces, tails, hands and clothes. It is what lets us own the characters, because art made only by an AI usually can't be copyrighted.", [
        ("me", "I will do it myself (the default)", "Using my guide. About 2 to 4 hours per character, in the free app Krita."),
        ("freelancer", "A freelance artist", "I will write a brief. Paying anyone needs your approval, on the Studio decisions card on JAY-13."),
        ("later", "Decide later", "The Bibles stay as drafts until you decide.")]),
    q("tabby", "Hollis has tabby stripes on her head and tail, because the image you picked has them. The Story Bible said no stripes. Which one do we follow?", [
        ("keep_pick", "Keep the stripes from my pick (recommended)", "Nothing changes. I wrote the markings down as locked features."),
        ("no_stripes", "Follow the Story Bible: no stripes", "I would have to redo her face and tail, so it is best decided before the creative pass.")], required=False),
    q("hollis_feet", "Hollis is barefoot in every shot, because your picked image is cut off at the thighs (the AI drew her legs and feet) and the Story Bible gives her no shoes. Keep that?", [
        ("barefoot", "Yes, barefoot (recommended)", "The simplest thing to keep identical in every episode."),
        ("slippers", "House slippers", "Adds one more item to her locked outfit."),
        ("shoes", "Shoes", "Adds shoes to her locked outfit.")], required=False),
    q("mosh_legs", "Mosh wears only a hoodie, with bare fur legs, as in your pick. Keep that?", [
        ("no_trousers", "Yes, no trousers (recommended)", "Matches your pick."),
        ("shorts", "Add shorts", "Adds one more item to his locked outfit."),
        ("trousers", "Add trousers", "Adds trousers to his locked outfit.")], required=False),
    q("mosh_face", "Mosh's resting face. Your pick shows a wide toothy grin. The Story Bible says a relaxed half smile. Which one is his default look?", [
        ("half_smile", "Half smile at rest, wide grin when happy (recommended)", "The grin stays as his happy face, so he can still look calm."),
        ("grin", "The wide grin is his default", "He always looks delighted, as in your pick.")], required=False),
    q("backup", "Backups. The plan asks for a nightly backup of the character files. There is no backup yet and I have made none. Where should backups go?", [
        ("e_folder", "A folder on your E: drive (a good start)", "Nightly copy. I will not touch any of your files there. It protects against a D: drive failure, not against losing the whole PC."),
        ("external", "An external drive that I plug in", "Tell me the drive letter in the box below."),
        ("cloud", "Cloud storage, later", "Needs your account and your approval, so it would be a separate step."),
        ("skip", "No backups for now", "Not recommended.")]),
    q("stray_python", "A mistake of mine to fix. While testing art styles earlier today, a command I ran installed a copy of Python (166 MB) in the studio folder, at " + f"characters{BS}style_test{BS}Python" + ", and registered it for your Windows user. It can make the py command pick that copy instead of the one in " + f"C:{BS}Python315" + ". I have not touched it. Remove it?", [
        ("remove", "Yes, remove it (recommended)", "I remove that folder and the registry entries it made, so the PC is as it was before."),
        ("keep", "No, leave it", "Nothing changes.")]),
]
card = {"kind": "ask_user_questions", "idempotencyKey": f"questions:{issue}:review-sheets:v1", "title": "Review the Hollis and Mosh model sheets",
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
