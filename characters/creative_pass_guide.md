# Human creative pass: guide for the Channel A leads (Hollis and Mosh), revision 2

**For:** [JAY-16](/JAY/issues/JAY-16) · **Author:** Art Director · **Status:** draft for your review · **Plan:** [JAY-13 plan](/JAY/issues/JAY-13#document-plan) §4.3 step 2 and §12 · **Revision 2:** 1 Dec 2026, after your answer about Krita

## The short answer to your Krita question
You asked whether Krita's Python scripting could do the creative pass, and told me to read its documentation first. I did. **Scripting can do the busywork around the pass. It cannot be the creative part. You still do the drawing, and I have made the drawing smaller.**

**What the documentation confirms** (docs.krita.org, the Krita API pages at api.kde.org, and the features page at krita.org):
- Krita has a real Python 3 scripting system. You can run small scripts in a built-in console (Tools > Scripts > Scripter), or write plugins and dockers (panels) that live in Krita's `pykrita` folder.
- A script can create and open documents, build layer stacks, lock or hide layers, change opacity and blend modes, read and write the raw pixels of a layer, apply Krita's own filters, and export files. The features page calls it a "powerful API for creating your own widgets and extending Krita".
- It is not a new idea to automate boring jobs with it: the docs say scripts can "perform menial tasks on a lot of different files".
- You wrote "release 3.5". The current stable line I found is **Krita 5.3** (and a 6.0 line built on a newer toolkit). I took that to be what you meant.

**What the documentation does not give us:**
- A way to run a script **without the Krita window**. The command line only does export, templates and start-up options. "Batch mode" only hides pop-up dialogs. So a script cannot run quietly in the background on its own.
- A working palette save from Python. The Palette class page says its `save()` is not implemented.

**Why a script cannot do the creative part.** The point of this pass is human authorship. Art made only by an AI generally can't be copyrighted, and human creative work on it can. A script that paints, traces, filters or "cleans up" the AI image is still machine output. A script I write is not you either. That is why the guide has always said that a straight trace or a single filter does not count. As I understand the US Copyright Office's published position (2023 to 2025), protection covers what a person actually authored, for example hand-drawn changes, not what a tool or a prompt produced. Other countries differ. This is practical advice, not legal advice. If you want certainty, ask a lawyer once, before the first publication.

**So what is scripting good for here?** Everything that is not drawing. I built that as a small kit that runs **outside Krita**, so you install nothing into Krita and it works with any Krita version:
- **Starter files:** one layered file per view, with the AI image locked at the bottom and empty, named layers for you to draw on.
- **Locked palette:** a palette file you load into Krita once, so every colour you pick is the locked one.
- **Facts report:** after you save, one command tells you whether the AI layer is untouched, how many pixels you painted, how much of the figure differs from the AI image, and how far your colours are from the locked palette. It makes your work easy to prove. It does not judge quality.
- **Log:** one command adds the row to the log and records the file fingerprints (SHA-256).

I could not run Krita itself: it is not installed on this PC, and installing programs is your call. The kit's files follow Krita's documented formats (OpenRaster `.ora` for layers, GIMP `.gpl` for the palette), and I tested the starter files, the report and the log on test copies with ordinary tools. **The first thing to check when you open a starter file is that the layers show up.** If they do not, tell me and I will change the format.

## Who does it
By default **you**, as you said: "if someone is still needed for creativity, I will do it". If you would rather not paint, choose a freelance artist on the Studio decisions card on [JAY-13](/JAY/issues/JAY-13); paying one needs your approval. The jobs and the record are the same either way.

## How long
With the kit and the simpler Hollis, a light pass is about **1.5 to 3 hours for Hollis** (no stripes, no tail rings) and **2 to 4 hours for Mosh**. Start with Mosh: his sheets are final and his kit is ready now. Hollis's kit is built after you approve her stripe-free sheets.

## Everything is set up for you
For each lead there is a folder `D:\youtube_channel\characters\<name>\creative_pass\` (`hollis` or `mosh`; it is on the studio media drive, not C:):

| Folder or file | What it is |
|---|---|
| `KRITA_QUICKSTART.txt` | The click path in plain words. Read this first. |
| `kra\START_<name>_<view>.ora` | The starter files: front, three_quarter, side, back, face_closeup, hands. The AI image is the bottom layer. Lock it, then draw on the named layers above it. Save your work as `.kra`. |
| `<name>_locked_palette.gpl` | The locked colours. Import it once in Krita's Palette docker. |
| `sources\` | **Copies** of the six AI images, with their SHA-256 in `SHA256.txt`. The originals stay untouched in `sheets\`. |
| `masters\` | Your final PNG exports go here. |
| `evidence\` | A screen recording or dated screenshots, and the facts reports. |
| `creative_pass_log.csv` | The log. One row per view. |

Krita (krita.org) is free and open source, has layers, and has no built-in generative AI. Installing it is your call; I have not installed anything.

## The jobs, per lead
Work on the named layer over the locked AI image, and make real choices (shape, spacing, size). The target for each job is in the lead's Bible, §2 (design lock).

1. **Redraw the face** on `face_closeup` and `front`. Paint the eyes, brows, nose and mouth yourself until the face is yours, and keep it **symmetric** (the Bible explains why).
   - *Hollis:* lime-green eyes (not pale) with a vertical slit pupil and the short black wing at each outer corner, a small pink nose, a small closed "w" mouth. **No stripes, spots or markings anywhere.**
   - *Mosh:* the black bandit mask outlined in cream, the cream brow patch above each eye, the cream muzzle and the black nose. At rest a relaxed half smile (mouth closed); the wide grin is for "happy".
2. **Draw the tail.**
   - *Hollis:* plain oatmeal tan from base to tip. No rings and no dark tip. Draw a clean, slender, graceful shape.
   - *Mosh:* 3 dark rings and a dark tip cap. The tip is not counted as a ring. AI gets ring counts wrong, so this job helps consistency most.
3. **Redraw both hands, and the bare feet**: four fingers and a thumb on the hands, five toes on the feet, simple shapes, in the colours each Bible gives in §2 (*Hollis* smooth plain tan, no claws; *Mosh* dark brown-black paws with small claws). AI hands and feet are the weakest part of every sheet.
4. **Tidy the outfit** so it matches in the front, three-quarter, side and back views: *Hollis* the open cardigan's hem, ribbed cuffs and collar; *Mosh* the pocket, drawstrings and sleeve cuffs.

## Rules while you work
- **Keep the design.** Don't change the palette, proportions or outfit. If you want a change, tell me first: I update the measurements and you re-approve, because the Bible freezes at v1.0.
- **No other AI tools:** no generative fill, no "AI upscale", no auto-trace. The studio uses open-weight models only, and AI edits don't count as your work.
- **Never copy another character.** Don't reference or trace anyone's characters, even for inspiration.
- **Keep the originals.** Never overwrite a file in `sources\` or `sheets\`.

## How to record it
1. **Layered file per view:** `kra\YYYYMMDD_<view>_v1.kra` (keep the layers).
2. **Final export:** `masters\YYYYMMDD_<view>_master.png`. If you also export `kra\YYYYMMDD_<view>_v1.ora`, the facts report can read your layers.
3. **Process evidence:** a screen recording or timestamped screenshots of the main steps, in `evidence\`.
4. **Facts report (optional, one command).** `D:\studio_media\envs\comfy\python.exe -I -X utf8 D:\youtube_channel\characters\tools\cp_kit.py check <name> <the .ora or .png>`.
5. **Log (one command per view).** `... cp_kit.py log <name> --view front --source <name>_front_AI.png --master masters\<file>.png --changes "what and why" --minutes 90 --name "Your name"`. It writes the row in `creative_pass_log.csv` and the SHA-256 fingerprints.
6. **Sign-off line** at the end of the log: "I made the creative changes listed above myself. Name, date."

Then tell me the lead is done. I will check the masters against the Bible, add their SHA-256 checksums to the asset register, use them as the primary references, re-read the proportions on them, and fill in the "Human creative pass record" in §10 of the Bible.

## Order of work
1. **Done:** Mosh's sheets and kit. Hollis's stripe-free sheets are rebuilt and posted for your look.
2. You look at the new Hollis sheets. If they are right, I build her kit. You do the creative pass (Mosh can start now).
3. I update the sheets and the Bibles with the masters.
4. You approve each Bible, and it is frozen at v1.0.

Nothing is frozen until step 4.
