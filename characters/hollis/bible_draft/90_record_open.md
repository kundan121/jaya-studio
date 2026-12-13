## 10. Human creative pass record

Purely AI-made art generally can't be copyrighted, and human creative work on it can. This section is the written record that shows the human contribution. **It is empty until the pass is done** (checked 7 Dec 2026: no masters and no log entries yet). If you choose the recommended way in §5, the pass is recorded here as v1.1, and it is needed before the first video is published. The how-to is in the [creative pass guide](/JAY/issues/JAY-6#document-creative-pass-guide), and the starter files are in `creative_pass\kra\`.

| Field | Entry |
|---|---|
| Done by | _(you, as you chose on 1 Dec 2026. A freelancer would need your approval to be paid.)_ |
| Dates | |
| Views reworked | _(front, three-quarter, side, back, face, hands and feet, tail, outfit)_ |
| Master files | _(file names and SHA-256, added by the Art Director after checking them against §2 to §4)_ |
| Process evidence | _(layered .kra files, screen recording or timestamped screenshots, `creative_pass_log.csv`, and the facts report from `cp_kit.py check`)_ |
| Sign-off | _"I made the creative changes listed in the log myself. Name, date."_ |

## 11. Variants, decisions, changelog and approval

**Variants, not part of v1.0.** Each needs its own reference sheet and your approval. They are built from the frozen v1.0 sheet, after it is approved.
- Five damage states: soot-faced, flattened, frazzled, soaked, dizzy (Story Bible §2.4 rule 3).
- Pyjamas, for the 2 a.m. and 3 a.m. premises E09, E13, E19 and E27 (Story Bible §3.6).

**Decisions.** Nothing before 6 Dec 2026 counts as approved (the Paperclip history was lost). Your answers on JAY-6 are recorded here.
1. **Stripes: kept (6 Dec 2026).** On 1 Dec you chose a plain coat, and the sheets were rebuilt without stripes. On 6 Dec you answered "Keep the stripes", and when I asked you to confirm, you chose to restore the tabby set. The 30 Nov tabby set is the design again: the same 41 chosen views, copied back unchanged from `characters\hollis\_archive_v1_tabby\` (checksums verified). The stripe-free drafts are archived in `characters\hollis\_archive_v2_nostripes\`; nothing was deleted.
   **Knock-on:** the approved Story Bible on [JAY-5](/JAY/issues/JAY-5#document-story-bible) still says her fur has no stripes. That line needs your OK and a version bump on JAY-5, so the two documents agree.
2. **The model sheets.** These are the sheets made on 30 Nov. You saw them before the stripe-free rebuild and again side by side on 6 Dec. They still need your review as part of approving this Bible.
3. **Bare feet: decided by me, as you asked (1 Dec and 6 Dec 2026).** Bare cat feet, smooth plain oatmeal, five toes, no stripes. My reasons:
   - The whole show is indoors in Apartment 4B, and Mosh is barefoot too, so there is one simple house rule: nobody wears shoes in 4B.
   - Bare feet keep her tall, narrow silhouette clean, and they cost no colour. With the tabby brown she is at the six-colour limit, and shoes would add a colour and one more design to keep identical in every shot.
   - The adult tone of the show comes from the premises (rent, deposit, work) and the muted palette (Story Bible §4.6), not from footwear.
   - If you would rather have house slippers or shoes, it is a variant with its own sheet, and a change after v1.0 needs your approval and a version bump.
   Her legs, trouser hems and feet are an AI extension of your pick, which ends at the thighs, so they are the least certain part of the sheets.
4. **Who does the creative pass (1 Dec 2026).** You suggested Krita and its Python scripting. I read its documentation. Python inside Krita can build layers, read and write pixels, export and run as plugins, but it needs the Krita window and, more importantly, a script that paints or filters the AI image is machine work, not human authorship. So you do the drawing, and a small helper kit (starter files, locked palette, facts report, log) takes the busywork away. See the [creative pass guide](/JAY/issues/JAY-6#document-creative-pass-guide). With the tabby markings her pass is longer than the stripe-free one: the face markings and the tail rings are redrawn by hand.
5. **Painterly style.** You picked the painterly look, which replaces the "flat colours, one line weight" wording in plan §4.1. The palette lock is therefore the measured key-light tone, with shading derived from it, and QA scores that tone (§4 and §8). Recorded, nothing to decide.
6. **Originality.** The design comes from your own pick of AI-generated concepts. A tabby cat is a common, generic look, which is fine; what makes her ours is the whole combination. I have not run a reverse-image search for look-alikes. I recommend one before the first publication.

**Changelog.**
| Version | Date | Change |
|---|---|---|
| v1.0 draft | 30 Nov 2026 | First complete draft (tabby stripes, tail rings). |
| v1.0 draft, rev 2 | 1 Dec 2026 | Stripe-free redesign. Superseded on 6 Dec 2026 and archived. |
| v1.0 draft, rev 3 | 7 Dec 2026 | Tabby design restored on your decision (6 Dec 2026): the 30 Nov views and sheets, unchanged. Text rewritten for the tabby markings (design lock, prompt block, QA). Bare feet kept. Not frozen. |
| v1.0 draft, rev 4 | 7 Dec 2026 | Prepared for your v1.0 review ([JAY-74](/JAY/issues/JAY-74)). No design change, and no file in the studio folder changed. §7: your "use the block where it works" rule, the block's test result (pass, JAY-9) and the JAY-62 model line-up. §5: the v1.0 masters choice and known differences. §3 and §8: the check-4 target rule and crop drift, the JAY-61 check-4 gates, and the proposed identity threshold (CLIP ≥ 0.80). §2 and §8: "five digits (four fingers and a thumb)" (proposal 1 of the v1.0 review proposals on JAY-6). §9: training set checked, backup snapshot updated. Not frozen. |
| **v1.0** | 7 Dec 2026 | **Frozen on your approval** (card 59413413 on JAY-74): the text of document revision 5, unchanged. Masters: the four AI turnaround views in §5 (your choice); the creative pass follows as v1.1, before the first publication. Identity threshold CLIP ≥ 0.80 approved. |

**Approval.** **Approved and frozen at v1.0 on 7 Dec 2026** (your card 59413413 on [JAY-74](/JAY/issues/JAY-74)). Any change from now on needs your approval and a version bump.

**Still open, outside this Bible.** The approved Story Bible on [JAY-5](/JAY/issues/JAY-5#document-story-bible) still says her fur has no stripes (decision 1 above). It needs your OK and a version bump on JAY-5. It does not block v1.0 of this Bible.
