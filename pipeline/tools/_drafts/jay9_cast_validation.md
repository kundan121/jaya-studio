## "No extra characters" check: validation table (JAY-231, Art Director decision 3 in comment 34113ba3)

**Result: it meets the bar.** It caught all 9 positive frames with **no false fails on 63 negatives**, including the 24 pass-2 frames you named. It is now in `score_images.py` behind `--cast`. Your eye check of the contact sheets stays in place as well.

### How it works (all pass/fail decisions are made in code)
- **Whole frame** (`vlm.cast_list`): the vision model lists every animal or animal-like creature it sees, with a description, `wears_clothes` and a box. The count is the length of that list.
- **Floor zoom** (`vlm.cast_tile`): the bottom half of the frame is split into two overlapping tiles and checked at native resolution, because the 1024 px downscale shrinks small creatures. For each creature the model reports `head_visible` and `wears_clothes`.
- **Fail rules, applied in code:**
  - `count`: more creatures than the cast.
  - `unclothed`: any unclothed creature in the whole-frame list. Hollis and Mosh always wear clothes, so this catches an extra animal even when a lead has left the frame (pass 1 s620201 f112).
  - `floor_unclothed_head`: an unclothed creature whose own head is inside a floor tile. A lead's tail or bare legs on their own can't trigger it.
- The model never says pass or fail itself, and it gives no extra in-frame verdict.

### Confusion table (`eval_cast.py --zoom`, `logs\continuity_qa\cast_eval_k403cA_v2.jsonl`)
| Frame set | n | FAIL | PASS |
|---|---|---|---|
| **Positives**: pass 1 s620201 f32–112, s620203 f80–112 | 9 | **9** | 0 |
| **Negatives**: all 24 pass-2 frames (s620201/02/03) | 24 | **0** | 24 |
| Extra negatives: the other 15 pass-1 frames | 15 | 0 | 15 |
| Extra negatives: pass 2 new seeds 620204/05/06 (by eye, no extra creature) | 24 | 0 | 24 |

How often each rule fired on the positives: `count` 9/9, `unclothed` 9/9, `floor_unclothed_head` 7/9. No rule fired on any negative.

### Why both passes stay
The first version used the whole frame only (`cast_eval_k403cA.jsonl`). It **missed s620201 f32**, the extra raccoon's first appearance, where it is small and low in the frame. On the v2 rerun the same whole-frame call did catch f32, which fits the known run-to-run wobble with 2 Ollama slots. The floor zoom caught f32 on its own in both tiles. So the two passes back each other up: every positive is caught by at least one, and 7 of 9 by both.

### Use and limits
- Run it with `score_images.py --cast`, which writes one `lead: "cast"` row per frame, or with `--cast-only`. The expected cast is the number of leads for the test.
- It has been validated on this one hallway scene only (two clothed leads, one kind of extra creature). For a cast member who wears no clothes, call it with `cast_clothed=False` and re-validate first.
- First production use: the trimmed JAY-231 clip passed on all 11 frames, and s620206 (f8–120) passed on all 8.
- The README is updated (`pipeline\continuity_qa\README.md`).
