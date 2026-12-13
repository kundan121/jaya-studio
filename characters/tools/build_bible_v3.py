r"""Character Bible builder, JAY-6 version (7 Dec 2026). Wraps build_bible.py (unchanged) for the restart:
- links go to JAY-6 (this task) and JAY-5 (Story Bible); old lost tasks are named in plain text;
- Hollis is the TABBY design again (owner, 6 Dec 2026): the stripe-free master is not listed, refs are "made from the pick";
- the backup paragraph states what is known now instead of the 1 Dec wording.
    D:\studio_media\envs\comfy\python.exe -I -X utf8 build_bible_v3.py <hollis|mosh> --links <links.json> --out <file.md>
"""
import os, re, sys, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_bible as B

_glob = B.glob.glob
B.glob = types.SimpleNamespace(glob=lambda p, *a, **k: [] if "master_nostripes" in p else _glob(p, *a, **k))
_header = B.header


def header(who, D, pal):
    h = _header(who, D, pal)
    if who == "hollis":
        h = h.replace(", with the stripes removed on your decision (1 Dec 2026)", ", with its tabby markings (your decision, 6 Dec 2026)")
        h = re.sub(r"\(1\) look at the five model sheets in §5\..*?\(2\)",
                   "(1) look at the five model sheets in §5: the tabby set from 30 Nov, restored on your decision of 6 Dec 2026; (2)", h, flags=re.S)
        h = h.replace("v1.0 draft, rev 2,", "v1.0 draft, rev 3,")
    return h


B.header = header
LOST = "lost in the 6 Dec 2026 Paperclip history loss"
BACKUP = ("**Backup.** A restic backup to `E:\\jaya_studio_backup\\restic-repo` (the folder on E: you chose) was set up on 1 Dec 2026 with "
          "`ops\\backup\\backup_studio.ps1`; its last recorded run is snapshot `95bee704` (1 Dec 2026, restore test and check passed). "
          "Backups after the C: format are handled on JAY-4. Until a new snapshot is checked, the asset register marks these files as not backed up. "
          "The copy has no password on purpose: it holds character art and plain-text registers only.")


def fix(t):
    t = t.replace("[Plan §4](/JAY/issues/JAY-13#document-plan)", f"Plan §4 (JAY-13, {LOST}; being rebuilt on JAY-7)")
    t = t.replace("[Story Bible](/JAY/issues/JAY-15#document-story-bible)", "[Story Bible](/JAY/issues/JAY-5#document-story-bible)")
    t = t.replace("/JAY/issues/JAY-16#document-", "/JAY/issues/JAY-6#document-").replace("[JAY-16](/JAY/issues/JAY-16)", "[JAY-6](/JAY/issues/JAY-6)")
    t = t.replace("[JAY-15](/JAY/issues/JAY-15)", "[JAY-5](/JAY/issues/JAY-5#document-story-bible)")
    t = re.sub(r"\[(JAY-(?:13|20|21|70))\]\(/JAY/issues/JAY-\d+(?:#[^)]*)?\)", r"\1 (old task, lost)", t)
    t = re.sub(r"\*\*Backup\.\*\* In place since 1 Dec 2026.*?plain-text registers only\.", lambda m: BACKUP, t, flags=re.S)
    return t


def main():
    out = sys.argv[sys.argv.index("--out") + 1]
    B.main()
    t = fix(open(out, encoding="utf-8").read())
    open(out, "w", encoding="utf-8", newline="\n").write(t)
    left = re.findall(r"/JAY/issues/JAY-(?!6\b|5\b)\d+", t)
    print("fixed; links to other tasks left:", left)


if __name__ == "__main__":
    main()
