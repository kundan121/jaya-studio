# JAY-6 work log (Art Director)

Continues `JAY-16_WORKLOG.md` (JAY-16 was lost on 6 Dec 2026; JAY-6 replaces it). Nothing is approved or frozen.

## 7 Dec 2026: done
- Hollis: 41/41 views were already final on 1 Dec (re-rolls c/b chosen for surprised, laughing, embarrassed); sheets, palette stats, silhouette, manifest and register rows were all built then.
- Built Hollis kit: `mk_creative_pass.py hollis` + `cp_kit.py prep hollis` (new files only; 6 sources, 6 START_*.ora, .gpl, QUICKSTART, README.txt pointing at JAY-6).
  `README_REBUILDING.txt` still there: deletion asked on the card (`delete_readme_rebuilding`).
- Register: 55 `hollis:*` rows, all SHA-256 re-verified 7 Dec. backed_up = no (restic gone from PATH after the C: format; snapshot 95bee704 from 1 Dec 12:14 IST not verified).
- Uploaded 11 images to JAY-6; links in NEW files `<lead>/model_sheet/links_JAY-6.json` (old `links.json` point at lost attachments, left as is).
- Documents on JAY-6: `character-bible-mosh`, `creative-pass-guide`, `character-bible-hollis`. Built with `build_bible.py` into run scratch, then a scratch `relink.py` replaced links to lost tasks (JAY-13/15/16/20/21/70), rewrote the backup paragraph and added a re-post banner. build_bible.py itself still hard-codes JAY-16: re-apply the same fixes on any rebuild (or make a new tool version).
- Card `5d1296f6-6fbf-4e11-b18a-8d2fd248d5f7` (hollis_sheets required; hollis_feet, delete_readme_rebuilding optional). Issue in_review.

## Next
- hollis_sheets = changes: re-roll only the named views (pass2.py, needs ComfyUI up: check with the Pipeline Engineer after the format), rebuild sheets, re-upload, re-post the Hollis Bible.
- delete_readme_rebuilding = delete: delete only that one file.
- Mosh kit README.txt still says the guide is on JAY-16 (not changed).
- After the creative pass: same path as JAY-16 worklog step 4 (masters checked, checksums, request_confirmation per Bible revision, freeze).
