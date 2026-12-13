# JAY-6 work log, part 3 (7 Dec 2026): tabby restored

Owner chose `tabby_restore` on card 8f6d0c49 (6 Dec 20:39 UTC). Done:
- `tools\_jay6_restore_tabby.ps1`: 132 stripe-free files MOVED into `hollis\_archive_v2_nostripes\` (MOVE_LOG.csv + ARCHIVE_NOTE.md),
  181 tabby files COPIED back from `_archive_v1_tabby\` (still complete, 240 files). master_nostripes\ untouched.
- `tools\_jay6_register_tabby.py`: 54 rows -> `hollis-v2-nostripes:*` superseded; 53 new `hollis:*` rows "v1.0-draft rev 3 (tabby restored)", backed_up=no.
- New: review\palette_stats.json, review_silhouette\silhouette_test.jpg (+metrics), creative_pass README (`_jay6_tabby_kit.py`), KRITA_QUICKSTART,
  6 START_*.ora, .gpl, bible_draft\ 10/20/50/60/70/90 (tabby text written 7 Dec from the restored images).
- `tools\build_bible_v3.py` = wrapper around build_bible.py (JAY-6/JAY-5 links, no master_nostripes, rev 3, backup wording). USE IT for rebuilds.
- Docs: character-bible-hollis rev 68ce8680 (rev 3 tabby), character-bible-mosh rev f178c251 (new silhouette + banner). Links: hollis\model_sheet\links_JAY-6.json.
- Note on JAY-5 (comment fc0137b0): the Story Bible still says "no stripes"; needs the owner's OK + version bump there.
- JAY-6 marked done.

Open: the tabby palette.json still labels the iris colour "Pale lime" (Bible says lime green; not changed: an edit to a restored file).
Mosh kit README still names JAY-16. Backup marking waits for JAY-4 (backup_studio.ps1 prunes snapshots: needs the owner's OK).
Next for the art side: the owner's creative pass, then a v1.0 approval card per Bible (one card per issue at a time).
