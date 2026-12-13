# JAY-6 work log, part 2 (7 Dec 2026)

Owner answered card 5d1296f6 on 6 Dec 20:31 UTC: hollis_sheets = "Keep the stripes"; hollis_feet = "choose yourself or by the story";
delete_readme_rebuilding = delete.

Done this run:
- Deleted only `hollis\creative_pass\README_REBUILDING.txt` (approved).
- Feet: barefoot kept (my call; recorded in comment 3c0341ef).
- Conflict: the Story Bible approved on JAY-5 at 20:29 UTC says Hollis has NO stripes. So I asked to confirm, with card 8f6d0c49-6ec8-48e4-9f47-761e22015419
  (question `hollis_design`: `tabby_restore` | `no_stripes`). Uploaded the 5 archived tabby sheets to JAY-6 (titles "Hollis WITH stripes").
  Hollis Bible document now has an ON HOLD banner (revision b7a685d0).
- Tabby archive check: 41/41 chosen in `_archive_v1_tabby\sheets\selected.json`, 53 `hollis-v1-tabby:*` register rows, all checksums OK.
- Name clashes for a restore: sheets\{log.jsonl, palette_norm.jsonl, selected.json, selected_notes.jsonl}, all 4 refs, all model_sheet files.

If `tabby_restore`: do EXACTLY the move list in card2 (move current files into `hollis\_archive_v2_nostripes\`, copy tabby files from
`_archive_v1_tabby\`, keep that archive whole). Then: register (`register_supersede.py` pattern: 55 rows -> `hollis-v2-nostripes:*` superseded;
tabby files -> `hollis:*` rev 3 rows), rename "Pale lime" -> "Lime green" in the restored palette.json, rewrite bible_draft parts 10/20/50/70/90
for the tabby design (the 30 Nov tabby text is lost: tail = long dark tip block + 5 rings; forehead 3 stripes + spot above each eye; 2 cheek stripes per side;
QA accepts 4-6 rings), the kit (mk_creative_pass + cp_kit prep, tabby tail wording in DETAILS needs a new tool version), silhouette, build_bible
+ relink fixes (see JAY-6_WORKLOG.md), and re-post. Ask the Script Writer / owner on JAY-5 for the Story Bible line change (needs the owner's OK and a version bump).
If `no_stripes`: remove the hold banner (re-PUT the post-hollis text) and treat the sheets as reviewed.
