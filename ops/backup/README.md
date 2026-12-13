# Studio backup

Made on 1 Dec 2026 for [JAY-16](/JAY/issues/JAY-16), after the user chose "a folder on the E: drive".
Plan §4.3 step 5 asks for the character assets (reference images, LoRAs, voice assets) to be versioned with checksums and backed up nightly.

## What it is
- **Tool:** `restic` (installed with winget; it is on PATH). It saves snapshots, stores each unique piece of data once, and can check itself.
- **Where:** `E:\jaya_studio_backup\restic-repo`. This is a new folder made for the studio. Nothing else on E: is touched.
- **What is saved:** everything in `D:\youtube_channel` (code, registers, writers' room, character files, approved picks, model sheets), except `__pycache__`, `*.pyc` and `.claude` (see `backup_excludes.txt`).
- **Not saved:** `D:\studio_media` (models, renders, environments). They are large and can be downloaded again. LoRAs and voice assets will live there once they exist: **add their folders to `backup_paths.txt` the day the first one is created.**
- **Password:** none, on purpose (`--insecure-no-password`). There is no credential to store. The contents are character art and plain-text registers on the user's own drive. If the studio ever backs up anything private (accounts, tokens, contracts), switch to a password kept in a Paperclip secret.
- **What it does not protect against:** losing the whole PC, a fire, or theft. E: is another drive in the same machine. An off-site or cloud copy is a separate decision (it needs the user's account and approval).

## Run it
```
powershell -NoProfile -ExecutionPolicy Bypass -File D:\youtube_channel\ops\backup\backup_studio.ps1
```
Each run: saves a snapshot, restores one file (`asset_register.csv`) into a temp folder and compares its SHA-256, reads back 10 percent of the stored data (`restic check`), keeps 30 daily, 12 weekly and 12 monthly snapshots, and writes `D:\studio_media\logs\backup\last_backup.json`. It exits with 2 if the restore test or the check fails.

After a backup, record it in the asset register (only rows whose file is really in the snapshot, with the registered checksum, are marked):
```
D:\studio_media\envs\comfy\python.exe -I -X utf8 D:\youtube_channel\characters\tools\mark_backed_up.py
```

## Nightly
`register_nightly_task.ps1` (JAY-16) was never run and is **replaced by `register_nightly_backup.ps1`** (JAY-4). See the next section.

## Nightly backup (JAY-4)
Approved by the owner on [JAY-4](/JAY/issues/JAY-4) on 7 Dec 2026. Results are in the `backup-report` document on JAY-4.
- **Scheduled task:** "Jaya Studio Nightly Backup", daily at 02:30, for the owner's Windows user, only while logged on, normal rights, 1 hour limit, runs late if the PC was off. Created with `register_nightly_backup.ps1`; remove it with `register_nightly_backup.ps1 -Remove`; run it now with `Start-ScheduledTask -TaskName 'Jaya Studio Nightly Backup'`.
- **Script:** `backup_nightly.ps1`. Each run:
  1. makes a fresh Paperclip database dump with `paperclipai db:backup` into Paperclip's own `data\backups` folder (Paperclip keeps 30 days there);
  2. saves a snapshot tagged `paperclip`: `paperclip_paths.txt` minus `paperclip_excludes.txt` (dumps, agent instructions, skills, attachments, run logs, config, agent memory notes; never the live database files, keys or per-run token files);
  3. saves a snapshot tagged `studio` of `D:\youtube_channel`, as before;
  4. streams the new dump and `asset_register.csv` back out of the repository and compares their SHA-256 with the files on disk, then runs `restic check` on 5 percent of the data;
  5. reports whether Paperclip's key files changed since the last key backup;
  6. writes `D:\studio_media\logs\backup\last_nightly.json` and `nightly_<time>.log`.
- **Retention:** none. The owner chose to keep every snapshot for now (about 30 MB a night). `-Prune` exists but is not used by the task.
- **Paperclip's keys** (`secrets\`, `.env`) are in a **separate password-protected repository**, `E:\jaya_studio_backup\paperclip-keys-repo`, made by the owner with `backup_keys.ps1`. The password is typed by the owner, is never stored on this PC, and must be kept outside it.
- **Full restore test:** `restore_test.ps1` restores the latest `paperclip` and `studio` snapshots into a new empty folder under `D:\studio_media\tmp`, compares every file with the live copy, loads the dump into a throwaway Postgres (port 54399) with Paperclip's own restore code (`restore_test_db.mjs`), and, in an agent run, compares issues, comments and documents with live Paperclip. It leaves the restored folder in place.
- **Restore Paperclip after a disaster:** restore the `paperclip` snapshot to a new folder; reinstall Paperclip; restore the keys from the key repository into `secrets\`; load the newest `data\backups\*.sql.gz` with Paperclip's restore; copy back `companies\`, `skills\`, `data\storage\`.

## Restore
List: `restic -r E:\jaya_studio_backup\restic-repo --insecure-no-password snapshots`
One file or folder into a new empty folder (restic keeps paths as `/D/youtube_channel/...`):
```
restic -r E:\jaya_studio_backup\restic-repo --insecure-no-password restore latest --target D:\studio_media\tmp\restore_here --include /D/youtube_channel/characters/hollis/approved_pick
```
Never restore over the live folder. Restore to a new folder, compare, then copy what is needed.

## Traps
- Do not pipe restic into `Select-Object -First N`: it kills the process and leaves a stale lock. `restic ... unlock` removes stale locks only.
- Agent shells have no `LOCALAPPDATA`: the script sets it for restic and passes `--cache-dir D:\studio_media\tmp\restic-cache`.
