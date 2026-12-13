# Approved concept picks (user, 2026-11-30, JAY-16)

- Hollis (cat): concept c036, seed 1250669528 -> `hollis/approved_pick/` (forest-green cardigan, tabby head markings, ringed dark tail)
- Mosh (raccoon): concept c012, seed 1632937091 -> `mosh/approved_pick/` (muted mustard hoodie)
- Style: painterly 2D (user pick C, 2026-11-30).
- Checksums: SHA-256 in each `approved_pick/SHA256.txt` (Mosh: also `PICKS_SHA256.txt`). The picks are never modified; derived images go in `refs/`.

## Palettes: use `<lead>/palette.json`, not this file
The first draft of this file listed hex codes chosen by eye. They were wrong (for example Hollis's cardigan, Mosh's hoodie and fur) and
have been removed. The locked palettes are **measured from the approved picks** and live in `hollis/palette.json` and `mosh/palette.json`
(method: `tools/palette_regions.py` and `tools/palette_check.py` v2; garment hex = key-light tone). They are DRAFT until the user
approves each Character Bible.

## Known notes
- Hollis's tabby head markings and tail rings contradict Story Bible §3.1 ("no stripes"). The pick is kept; the markings are written
  down as locked, symmetric features in her Bible, and the contradiction is listed there as an open decision for the user.
- One-sided features are avoided (plan §4.1): both faces are drawn symmetric.
- Working state and lessons: `JAY-16_WORKLOG.md`.
