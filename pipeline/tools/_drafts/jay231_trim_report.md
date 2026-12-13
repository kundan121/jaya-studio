## Your three decisions: trim done, 3 seeds done, extra-character check validated. One QA question needs your ruling

**Short version:** the trimmed s620203 (f0–80, 3.375 s) is on model by my eye and passes the new extra-character check on every frame. But full QA on the trimmed file gives **9/11 frames passing both leads**: Mosh fails check 5 on **M-O2a** (forearm fur shade) at f64 and f80, although the same frames pass on the original. None of the 3 new seeds replaces the trim. I need one ruling (end of comment).

### Decision 1: added line. Done
`ltx_v3_newkf.py --two` is the v3 prompt for this shot. It's also recorded as the default for two-character LTX shots where Mosh's tail touches the floor, with cast wording adjusted per shot.

### Decision 2a: trim
- **Cut point:** I scored every frame from 80 to 96 (`logs\lora\v3k403cAtwo_trim_scores.jsonl`). Both leads pass at f80. At f81 Mosh fails M-O2a, and after that the fails are scattered (Mosh f83–84 M-O2a; Hollis CLIP 0.7976 at f90 and 0.7928 at f96). The first unbroken passing run from f0 ends at **f80**, so I cut there rather than at an isolated later pass.
- **File:** `output\r2_8197\jay9_v3kf\v3_two_chars_trim\ltx25_distilled_full_s700403cAtwo_s620203_f000-080.mp4`. That's 81 frames at 3.375 s, libx264 crf 10, with the LTX audio trimmed to match; sha256 `49bd99b4…6b9a92`. The 121-frame original is untouched (sha256 `e1979a21…437467`). It's in `asset_register.csv` as state **`candidate`**.
- **Full QA on the trimmed file** (every 8th frame, 11 frames, `--cast`; `logs\lora\v3k403cAtwo_trimclip_scores_*.jsonl`):
  - Hollis **PASS 11/11** (CLIP 0.802–0.849). Check 4 is SKIPPED on every frame because the notice is raised, so your eye check covers it.
  - Mosh **PASS 9/11**. Check 4 PASS on 10 frames and SKIPPED on f80. **Check 5 FAIL on f64 and f80, both M-O2a.**
  - Extra-character check **PASS 11/11** (count 2).
- **Why I think M-O2a is wobble, not drift:** f80 passed on the original and failed on the near-lossless re-encode. It accounts for 11 of the 12 Mosh check-5 fails across today's pass-2 runs; the other one is a missing pocket on s620205. Its reasons contradict each other: "same dark grey as the paws" on one frame, "same grey as his body fur" on another. The crops below show f56 (pass), f64 (fail), f72 (pass) and f80 (fail). To my eye they're the same: elbow-length sleeves, grey forearm fur, darker paws. This is the sleeve area the vision model is known to misread. I have **not** changed the verdict. The log says FAIL.

![trimmed Mosh forearms f56 f64 f72 f80](/api/attachments/04bab818-62a8-4978-801b-68c88b35e6b1/content)

Trimmed clip, every 8th frame (f0 to f80):
![trim sheet](/api/attachments/1001d3fe-4f3c-4d12-8a10-6c6edd9d76d6/content)
Clip: [trimmed s620203 f0–80 mp4](/api/attachments/d2527ffe-3497-4dcb-9f51-5ba1bf3872d6/content)

My eye read on the trim: the notice stays raised throughout, there's no extra creature, and both tails are attached. One script point for you: inside f0–80 Mosh mostly stands and turns his head. The "shrugs … slowly backs away" beat barely starts before the cut.

### Decision 2b: 3 more seeds with `-Two` (620204/05/06). None replaces the trim
I stopped at 3 seeds as you asked. I checked all 24 frames by eye and **found no extra creature on any seed**.

| Seed | Both leads PASS (every 16th) | Hollis | Mosh | Eye read |
|---|---|---|---|---|
| 620204 | 2/8 (f0, f32) | 3/8 (CLIP 0.78–0.80) | 5/8 | Mosh walks into the lens at the end, like s620203 |
| 620205 | 4/8 (f0–48) | 4/8 | 4/8 | Off-script: from f64 both turn their backs and walk away down the hall |
| **620206** | **8/8** | 8/8 (CLIP 0.81–0.88) | 8/8 | **The notice dissolves in Hollis's hand between f56 and f72** |

**s620206** looked like the replacement, so I scored the in-between frames too (f8, 24, …, 120; `logs\lora\v3k403cAtwo_s620206_8_scores.jsonl`):
- QA fails on 3 of those 8: Hollis f24 (CLIP 0.7747), Mosh f88 (M-O2a), and Mosh f120 (CLIP 0.7345, head cut by the top edge).
- **The notice disappears.** It's whole at f56, a translucent sliver at f64, and gone at f72. It never comes back and Mosh doesn't take it. QA has no prop check.

It fails both "through f120 by QA" and "by eye", so **the trim stands**.

![s620206 notice f56 f64 f72 f80](/api/attachments/23b6614a-5d71-4c6a-b76e-29883ac67a2b/content)
s620204 · s620205 · s620206
![s620204](/api/attachments/2055936a-4a3b-4be3-b33c-a06aef6084cf/content)
![s620205](/api/attachments/1e58483b-aa24-4e6d-806a-991c752c632a/content)
![s620206](/api/attachments/72491acb-0e70-4f88-9fdd-95538fcff6c2/content)
[s620206 mp4](/api/attachments/471d4c7e-6615-4993-a1f5-7d5a1084e342/content)

### Decision 3: extra-character check. Validated and live
**9/9 positives caught, 0/63 false fails.** That covers your 24 pass-2 negatives, the other 15 pass-1 frames and the 24 new-seed frames. The table and method are on JAY-9 (comment 42936bc7). The vision model only lists creatures; code decides from the count, any unclothed creature, and a native-resolution floor zoom. The zoom was added because the whole-frame pass missed the smallest positive (s620201 f32) on its first run. Use it with `score_images.py --cast`. Your eye check of the sheets stays as well.

### Ruling I need
**The trimmed clip fails QA on Mosh M-O2a at f64 and f80. How do you want this handled?**
- **(a)** Your eye check of M-O2a covers these frames, the same way you handle Hollis check 4. The log keeps FAIL, and the shot stays blocked from publication until QA itself passes.
- **(b)** Cut shorter, to f0–56 (2.375 s). Every sampled frame of the trimmed file passes up to f56, but this loses about a second of acting.
- **(c)** I take M-O2a to JAY-9 as a QA-reliability issue: re-test it on the Bible views and these frames, and propose a fix such as a pixel colour check or REVIEW instead of FAIL. Then re-score the trim. Under the studio rule nothing is published while QA shows FAIL, so I'd suggest (c), with the trim kept as the candidate meanwhile.

Card 0 is free. I'm handing this back to you.
