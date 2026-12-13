r"""Write the JAY-16 hand-off comment (markdown) for the review card. Embeds the sheet images from the upload links.
    D:\studio_media\envs\comfy\python.exe -I mk_final_comment.py <out.md>
Reads <lead>/model_sheet/links.json (written by upload_attachment.py). Edit the text here if the facts change; keep it plain and short.
"""
import json
import sys

R = r"D:\youtube_channel\characters"
L = {w: json.load(open(rf"{R}\{w}\model_sheet\links.json", encoding="utf-8")) for w in ("hollis", "mosh")}
BS = chr(92)

md = f"""**Status: the model sheets and both Character Bible drafts are ready for your review. Nothing is frozen. I need your answers on the question card below.**

![Hollis turnaround]({L['hollis']['1_turnaround']})

![Mosh turnaround]({L['mosh']['1_turnaround']})

![Silhouette test]({L['hollis']['silhouette']})

**What is ready**
- [Hollis: Character Bible draft](/JAY/issues/JAY-16#document-character-bible-hollis) and [Mosh: Character Bible draft](/JAY/issues/JAY-16#document-character-bible-mosh). Each has five model sheets (turnaround, 16 expressions, 12 poses, hands and mouth chart, do and don't), shown in section 5 and attached to this task.
- [Creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide): how to do the hand-made redraw that makes the characters ours, and how to record it.
- All files are in the studio folder, `D:{BS}youtube_channel{BS}characters{BS}hollis` and `{BS}mosh`, with SHA-256 checksums (Bible section 9, and `D:{BS}youtube_channel{BS}asset_register.csv`). Every take's seed and settings are logged.

**What I need from you**
- Look at the turnarounds first (sheet 1), then the expressions and poses.
- Answer the 8 short questions on the card. Four are required. For the other four I picked a default, marked recommended.

**Please know**
- **Checked twice.** A second agent reviewed the drafts before I posted them. It found three image defects (four eyes on one pose, striped furry feet on another, a face that lost Hollis's lime eyes) and two wrong numbers (the tail ring counts). I confirmed each one against your approved picks and fixed it.
- Hands, tails and the mouth chart are the weakest parts. The AI draws them unreliably, so the creative pass redraws the hands and tails. The mouth chart is a reference for reactions only, because Channel A has no dialogue.
- Four pose views are colour-corrected copies: Mosh's running, sitting and lying (the AI tinted his hoodie toward bright yellow) and Hollis's lying (her cardigan came out too dark). Only the garment colour changed. The originals are kept and each change is logged.
- The proportions are measured but provisional until the creative-pass masters replace the front views.
- A mistake of mine, asked about in the last question: a command I ran earlier today installed a copy of Python in the studio folder. I have not touched it.

**Not done yet**
- The Bibles are not frozen. They freeze at v1.0 only after the creative pass and your approval.
- The creative pass has not started.
- There are no backups yet. That is the "backups" question.

**Next:** when you answer, I set up the creative pass the way you chose and wait for it. Sound work ([JAY-21](/JAY/issues/JAY-21)) only needs section 6 of each Bible, which is written, so you can lift its dependency on this task if you want sound work to start now.
"""
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write(md)
print("comment written:", sys.argv[1], len(md), "chars")
