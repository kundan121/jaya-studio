## 10. Human creative pass record

Purely AI-made art generally can't be copyrighted, and human creative work on it can. This section is the written record that shows the human contribution. **It is empty until the pass is done.** The how-to is in the [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide).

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

**Decisions.** You answered the review card on 1 Dec 2026. Each answer is recorded here.
1. **The model sheets.** You said they look right. The Hollis sheets were then rebuilt without stripes (item 2), so they need a second look.
2. **No stripes: follow the Story Bible (1 Dec 2026).** Story Bible §3.1 says "one warm single tone, with no stripes, patches or tuxedo markings". Your pick had tabby markings. I removed every stripe, spot, tail ring, dark tail tip and dark ear edge from your pick with the image-edit model, kept everything else (face, eyes, pose, outfit, cardigan colour to ΔE 0.8), and rebuilt all 41 views from that stripe-free master. The master is in `characters\hollis\master_nostripes\`. Your approved pick is untouched. Removing the markings also removed her seventh colour: she now has five colours and one accent. A side effect worth knowing: the old tail-ring count problem and the striped-feet defect are gone.
3. **Bare feet: decided by me, as you asked (1 Dec 2026).** Bare cat feet, smooth plain tan, five toes. My reasons:
   - The whole show is indoors in Apartment 4B, and Mosh is barefoot too, so there is one simple house rule: nobody wears shoes in 4B.
   - Bare feet keep her tall, narrow silhouette clean, and they cost no colour. She is at the six-colour limit, and shoes would add a colour and one more design to keep identical in every shot.
   - The adult tone of the show comes from the premises (rent, deposit, work) and the muted palette (Story Bible §4.6), not from footwear.
   - If you would rather have house slippers or shoes, it is a variant with its own sheet, and a change after v1.0 needs your approval and a version bump.
   Her legs, trouser hems and feet are an AI extension of your pick, which ends at the thighs, so they are the least certain part of the sheets.
4. **Who does the creative pass (1 Dec 2026).** You suggested Krita and its Python scripting. I read its documentation. Python inside Krita can build layers, read and write pixels, export and run as plugins, but it needs the Krita window and, more importantly, a script that paints or filters the AI image is machine work, not human authorship. So you do the drawing, and a small helper kit (starter files, locked palette, facts report, log) takes the busywork away. See the [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide).
5. **Backup (1 Dec 2026).** You chose a folder on E:. The first snapshot is in place (section 9).
6. **Painterly style.** You picked the painterly look, which replaces the "flat colours, one line weight" wording in plan §4.1. The palette lock is therefore the measured key-light tone, with shading derived from it, and QA scores that tone (§4 and §8). Recorded, nothing to decide.
7. **Originality.** The design comes from your own pick of AI-generated concepts. I have not run a reverse-image search for look-alikes. I recommend one before the first publication.

**Changelog.**
| Version | Date | Change |
|---|---|---|
| v1.0 draft | 30 Nov 2026 | First complete draft (tabby stripes, tail rings). Superseded. |
| v1.0 draft, rev 2 | 1 Dec 2026 | Stripes, spots, tail rings, dark tail tip and dark ear edges removed (Story Bible §3.1, your decision). Palette: five colours and one accent. All 41 views rebuilt from a stripe-free master. Bare feet decided and explained. Backup and creative-pass method updated. Not frozen. |

**Approval.** Pending. You approve this Bible on [JAY-16](/JAY/issues/JAY-16) after the creative pass. From then it is frozen at v1.0, and any change needs your approval and a version bump.
