## 10. Human creative pass record

Purely AI-made art generally can't be copyrighted, and human creative work on it can. This section is the written record that shows the human contribution. **It is empty until the pass is done** (checked 7 Dec 2026: no masters and no log entries yet). If you choose the recommended way in §5, the pass is recorded here as v1.1, and it is needed before the first video is published. The how-to is in the [creative pass guide](/JAY/issues/JAY-6#document-creative-pass-guide), and the starter files are in `creative_pass\kra\`.

| Field | Entry |
|---|---|
| Done by | _(you, as you chose on 1 Dec 2026. A freelancer would need your approval to be paid.)_ |
| Dates | |
| Views reworked | _(front, three-quarter, side, back, face, hands, tail, outfit)_ |
| Master files | _(file names and SHA-256, added by the Art Director after checking them against §2 to §4)_ |
| Process evidence | _(layered .kra files, screen recording or timestamped screenshots, and `creative_pass_log.csv`)_ |
| Sign-off | _"I made the creative changes listed in the log myself. Name, date."_ |

## 11. Variants, open decisions, changelog and approval

**Variants, not part of v1.0.** Each needs its own reference sheet and your approval. They are built from the frozen v1.0 sheet, after it is approved.
- Five damage states: soot-faced, flattened, frazzled, soaked, dizzy (Story Bible §2.4 rule 3).
- Pyjamas, for the 2 a.m. and 3 a.m. premises E09, E13, E19 and E27 (Story Bible §3.6).

**Decisions.** You answered the review card on 1 Dec 2026. Each answer is recorded here.
1. **The model sheets.** You said they look right. Nothing changed on Mosh's sheets because of that answer.
2. **No trousers: confirmed (1 Dec 2026).** Your pick shows bare fur legs under the hoodie, so that is locked. Shorts or trousers would add a clothing item to this Bible.
3. **Resting face: confirmed (1 Dec 2026).** A relaxed half smile at rest (mouth closed, the corners lifted a little, no teeth), and the wide toothy grin from your pick as his happy face. The turnaround views already show the half smile. The grin is on the "happy", "excited" and "laughing" expressions.
4. **Who does the creative pass (1 Dec 2026).** You suggested Krita and its Python scripting. I read its documentation: a script can set up, check and record the work, but it cannot be the creative part, so you do the drawing and a small helper kit handles the rest. See the [creative pass guide](/JAY/issues/JAY-6#document-creative-pass-guide).
5. **Backup (1 Dec 2026).** You chose a folder on E:. The first snapshot is in place (section 9).
6. **Hoodie colour.** Left alone, the AI drifts to a bright yellow in about one view in four. The lock is the muted mustard measured from your pick, and any drifted view is colour-corrected on the hoodie only, with the original kept. Nothing to decide, but this is the drift QA watches most closely.
7. **Tail: 3 rings and a dark tip.** Counted on your pick, where the whole tail is in view. The Story Bible suggested 4 rings; I follow your pick. AI renders of the other views vary, so the creative pass draws the locked count. Nothing to decide unless you want a different count.
8. **Painterly style.** You picked the painterly look, which replaces the "flat colours, one line weight" wording in plan §4.1. The palette lock is therefore the measured key-light tone, with shading derived from it, and QA scores that tone (§4 and §8). Recorded, nothing to decide.
9. **Originality.** The design comes from your own pick of AI-generated concepts. I have not run a reverse-image search for look-alikes. I recommend one before the first publication.
10. **Open point for the writers, not for you.** The premise registry has Mosh sliding "in socks" and a "hoodie zip" in E21. This Bible locks bare paws and a pullover hoodie with no zip, so E21 needs a rewrite, or a sock variant with its own reference sheet. I have asked the Script Writer to fix it in JAY-70 (old task, lost).

**Changelog.**
| Version | Date | Change |
|---|---|---|
| v1.0 draft | 30 Nov 2026 | First complete draft: identity, design lock, measured proportions and palette, model sheets, QA, voice and sound brief, prompt block. Not frozen. |
| v1.0 draft, rev 2 | 1 Dec 2026 | Your answers recorded (sheets look right; no trousers; half smile at rest, grin when happy). Backup and creative-pass method updated. No design change. Not frozen. |
| v1.0 draft, rev 3 | 7 Dec 2026 | Prepared for your v1.0 review ([JAY-74](/JAY/issues/JAY-74)). No design change, and no file in the studio folder changed. §7: your "use the block where it works" rule (edited keyframes use the plain instruction), the block's test result (fails the palette check in edits, JAY-9) and the JAY-62 model line-up. §5: the v1.0 masters choice and the side-view sleeve. §3 and §8: the check-4 target rule and crop drift, the JAY-61 check-4 gates, and the proposed identity threshold (CLIP ≥ 0.80). The three v1.0 review proposals on JAY-6: "five digits", the dark tip checked whenever the end of the tail is in frame, and "short ears with rounded tips" (§2, §7 block, §8). §9: training set checked, backup snapshot updated. Not frozen. |
| **v1.0** | 7 Dec 2026 | **Frozen on your approval** (card 59413413 on JAY-74): the text of document revision 4, unchanged. Masters: the four AI turnaround views in §5 (your choice); the creative pass follows as v1.1, before the first publication. Identity threshold CLIP ≥ 0.80 approved. |

**Approval.** **Approved and frozen at v1.0 on 7 Dec 2026** (your card 59413413 on [JAY-74](/JAY/issues/JAY-74)). Any change from now on needs your approval and a version bump.
