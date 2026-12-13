# Character Bible: Hollis, the Planner

| | |
|---|---|
| **Show** | *Lease Enemies*, Channel A |
| **Character** | Hollis: cat, 29, she/her |
| **Status** | **DRAFT. Not frozen.** It freezes at v1.0 when you approve it, after the human creative pass |
| **Version** | v1.0 draft, 30 Nov 2026 |
| **Owner** | Art Director |
| **Built from** | [Plan §4](/JAY/issues/JAY-13#document-plan), [Story Bible](/JAY/issues/JAY-15#document-story-bible), your approved concept pick (30 Nov 2026) |
| **Task** | [JAY-16](/JAY/issues/JAY-16) |

**Read this first.**
- This is the one reference for how Hollis looks, sounds and is prompted, for every future shot. Nobody re-describes Hollis freehand.
- **What I need from you:** (1) look at the five model sheets in §5; (2) answer the open decisions in §11; (3) do the human creative pass, or choose a freelancer (guide: [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide)); then (4) approve. Nothing is frozen until step 4.
- **Contents:** 1 Identity · 2 Design lock · 3 Proportions · 4 Palette · 5 Model sheet · 6 Voice and sound brief · 7 Canonical prompt block · 8 Continuity QA · 9 Assets and checksums · 10 Human creative pass record · 11 Variants, open decisions, changelog, approval.

## 1. Identity (from the Channel A Story Bible, [JAY-15](/JAY/issues/JAY-15) §3.1)

| | |
|---|---|
| **Name** | Hollis |
| **Show** | *Lease Enemies*, Channel A |
| **Species and age** | Cat (anthropomorphic, walks upright), 29. An adult. she/her |
| **Role** | "The Planner" |
| **Day job** | Insurance claims auditor, working from her desk in Apartment 4B |
| **Personality** | A neat-freak who over-plans everything. Her spices are alphabetised and her drawers have dividers. She has read the lease twice. |
| **Wants** | A calm, orderly home. Her deposit back (her life's quiet obsession). To be proven right about Mosh. |
| **Fears** | Chaos she can't control. Losing the deposit. Secretly: being the "difficult" roommate. |
| **Comedic role** | The schemer. Her over-engineered plans (sticky-note diagrams, perfect timing) collapse at step three. |
| **Signature prop** | The label maker, in her hand or on her desk in most episodes. |

**Behaviour rules (canon).**
1. She always over-plans: at least three steps, and step three is where it breaks.
2. She never wins cleanly. Every win costs her something.
3. She never breaks a House Rule she wrote, except on camera, once, as the episode's big moment.
4. She straightens things even mid-disaster (a crooked frame as she slides past). This is her signature tic, once per Short.
5. **Her tail tip flicks twice before she snaps.** This is the anticipation tell viewers learn to read.

**What this means for the look (animator notes).**
- Tall, upright, economical movement. Her shapes are verticals and triangles.
- In any "snap" shot the tail tip must be in frame, so the double flick can be seen.
- Her face is calm by default. Anger reads through brows, eyes and the tail, not through big mouth shapes.

## 2. Design lock: what must never change

**Look.** Painterly 2D feature-animation style (your pick "C", 30 Nov 2026): soft painted shading and rim light, no hard black outline, low detail. There is no line weight to lock because forms are held by painted edges. What is locked is the palette (§4), the shapes and proportions (§2 and §3) and the features below.

**Shape language: verticals and triangles.** A tall, narrow figure. Two tall, pointed, triangular ears. Long straight sleeves and trouser legs. A long slender tail. She has to read as a tall narrow solid shape, clearly different from Mosh's wide round one (silhouette test, sheet 1).

**Face (drawn symmetric).**
- Large pale-lime eyes with a vertical slit pupil and a short black wing at each outer corner. The gap between the eyes is one eye width.
- Small blush-pink nose, a small closed "w" mouth at rest, long fine white whiskers.
- Calm by default. Anger reads through the brows, the eyes and the tail, not through big mouth shapes.

**Markings (locked and symmetric; one-sided or extra markings are rejected).**
- **Forehead:** three short dark-brown stripes fanning up from between the eyes (the middle one longest), and one small dark spot above each eye.
- **Cheeks:** two dark-brown stripes per side, running outward and tapering into the cheek ruff.
- **Neck:** two short dark-brown stripes per side, partly hidden by the collar.
- **Ears:** dark-brown outer rim and back; blush-pink inner ear with a few pale tufts.
- **Body, arms and legs:** no stripes. Only the face, neck and tail carry markings.
- **Tail:** long and slender, alternating soft dark-brown rings, ending in a solid dark-brown tip block (the last third). Locked at **6 rings plus the tip**. AI renders vary between 4 and 8, so QA accepts 5 to 7 whenever the whole tail is in frame, and the human creative pass draws it at exactly 6.

**Outfit: a uniform, identical in every episode.**
- **Shirt:** warm-white, collared, pointed collar worn open at the neck, tucked in. No pattern, no drawn button detail.
- **Cardigan:** oversized forest green, open front, dropped shoulders, long balloon sleeves gathered into ribbed cuffs, ribbed front band and ribbed hem. It always hangs open. No buttons.
- **Trousers:** high-waisted, straight-leg, ink black, ankle length.
- **Feet:** **barefoot**, bare cat feet with toes. No shoes, no socks. (A design choice of mine: the Story Bible gives no footwear. See the open decisions in §11.)
- **Accessories:** none on the body: no glasses, jewellery or watch. The label maker is a prop she holds, never part of the outfit.

**Hands.** Slender, fur-coloured, four fingers and a thumb, claws not shown. Hands are the weakest part of every AI image, so the creative pass redraws them.

**Never.** Shoes or socks. Stripes or patches on the body. Patterned or logoed clothing. A fifth colour on her clothes. Neon or saturated colour (Story Bible §4.6). Chibi proportions or a big head: she is an adult. A closed or different cardigan. Any one-sided mark, scar or torn ear.

## 3. Proportions (measured and written)

Measured on the front view `hollis_turn_front__v2_s89796454.png` with `tools/measure_proportions.py`, from landmarks read off the image (every reading is in `proportions.json`). **These are provisional:** I re-read them on the creative-pass master before v1.0 is frozen, because the master replaces the AI front view. The Continuity QA proportion check (§8) uses these ratios with a **±10 % tolerance**, on full-body, roughly upright frames only.

| What | Value | How it reads |
|---|---|---|
| Figure height | **7.8 heads** | ear tip to sole, where one head = ear tip to chin |
| Head width ÷ skull height | **1.61** | cheek tuft to cheek tuft, over top of skull to chin |
| Ear height ÷ head height | **0.27** | ear tip to top of skull, over ear tip to chin |
| Eye line above the chin ÷ skull height | **0.55** | how high the eyes sit in the skull |
| Gap between the eyes ÷ eye width | **0.98** | 1.0 = the eyes are one eye width apart |
| Shoulder width ÷ head width | **1.38** | garment width at the shoulder line |
| Widest garment width ÷ head width | **2.32** | sleeves and belly included |
| Widest garment width ÷ figure height | **0.35** | the body's bulk; the tail is not counted |
| Waistband, measured down from the ear tip | **0.39 of height** | 0.00 is the ear tip, 1.00 the sole |
| Garment hem, measured down from the ear tip | **0.58 of height** | bottom of the cardigan or hoodie |
| Leg length ÷ figure height | **0.39** | leg split (or hem, if hidden) down to the sole |

**Guide lines on sheet 1** (each is a fraction of figure height, measured down from the ear tip at 0.00 to the sole at 1.00): skull top 0.03, eye line 0.08, chin 0.13, shoulder 0.20, waist 0.39, hem 0.58, crotch 0.61.

The other three views are scaled to the same height and stand on the same ground line, so these lines show at a glance if a view drifts. A figure that is 7.8 heads tall (1380 px on the measured image) is the written height for Hollis; shots are not allowed to stretch or squash it.

## 4. Palette (locked hex codes)

Measured from your approved pick (`hollis_c036_s1250669528.png`, SHA-256 `68878f0e40e44a2bd8ac7cbf79bae02578b2ae154f806bc91e328d583011522c`), not chosen by eye, using region and Lab-range masks (`tools/palette_regions.py`). At most six colours plus one accent.

| Colour | Hex | Where |
|---|---|---|
| Oatmeal fur | `#C2A07F` | face, neck, hands, feet |
| Tabby brown | `#4C3F32` | forehead and cheek stripes, tail rings and tip, ear rims |
| Forest green | `#4C7049` | open-front cardigan (key-light tone; shade is derived) |
| Forest green (shade) | `#2E4430` | derived by lighting; not a separate colour |
| Warm white | `#F7F0E7` | collared shirt |
| Ink black | `#20211C` | trousers |
| Pale lime | `#A5B868` | irises |
| Blush pink (accent) | `#BD8472` | nose and inner ears: a tint of the fur, under 2% of the figure |

**Why the garment hex is the key-light tone.** The art style is painterly, so a garment is shaded: its average colour is darker than its colour. The locked hex of a garment is its key-light tone (the lightest third of its pixels), and the palette check scores that tone, so shading cannot cause a false alarm. I learned this the hard way: quoting a garment's average colour in an edit prompt darkened Hollis's cardigan toward emerald. **Hex codes are for the palette check only. Prompts use colour words.**

**How well the check works.** I ran it on all 100 sheet images made so far for Hollis: 71 pass and 29 fail. The images that pass score ΔE up to 7.2; the images that fail start at 10.9 and reach 23. The limit of 8 sits in that gap. (Mosh's failures are the neon-yellow hoodie; Hollis's are the early re-rolls that drifted toward emerald.)

**Muted by design.** The palette follows Story Bible §4.6: muted, lived-in adult tones, with no saturated primaries and no candy or preschool colours.

## 5. Model sheet

The five sheets are attached to [JAY-16](/JAY/issues/JAY-16) as images and shown here. Each sheet is stamped DRAFT until you approve the Bible.

**Sheet 1: turnaround (front, three-quarter, side, back), common height and ground line, proportion guide lines, palette.** _(image link added when uploaded)_

**Sheet 2: 16 expressions, head and shoulders.** _(image link added when uploaded)_

**Sheet 3: 12 action poses.** _(image link added when uploaded)_

**Sheet 4: hands and the 8-shape mouth chart.** _(image link added when uploaded)_

**Sheet 5: do and don't, with real rejected takes and why.** _(image link added when uploaded)_

**Selected turnaround masters** (these are the files the human creative pass starts from):

| View | File | Seed |
|---|---|---|
| front | `hollis_turn_front__v2_s89796454.png` | 89796454 |
| 34 | `hollis_turn_34__v2_s430266070.png` | 430266070 |
| side | `hollis_turn_side__v2_s215823790.png` | 215823790 |
| back | `hollis_turn_back__v2_s89354299.png` | 89354299 |

**Do and don't.** Sheet 5 shows rejected takes with the reason, taken from this lead's own test runs, so the failures to avoid are real ones.

## 6. Voice profile and sound-library brief (feeds [JAY-21](/JAY/issues/JAY-21))

**Channel A has no dialogue.** Hollis "speaks" through a fixed library of non-verbal sounds, body language and music. This section is the brief; the sounds themselves are made and registered in JAY-21 and linked back here.

**Rules (studio rules and plan §4.6).**
- Designed synthetic voices only (for example VoxCPM2 or Qwen3-TTS voice design), or a consenting actor under a written contract. **Never clone a real person.**
- One locked recipe: the design text, model, seed and settings are recorded once and reused forever. Every clip gets a speaker-similarity check against the reference.
- Adult tone throughout. No sing-song, no baby voice (Story Bible §4.6).

**Voice profile.**

| | |
|---|---|
| **Timbre** | An adult woman in her late twenties: dry, precise, a little tight. Clipped, closed-mouth quality. |
| **Pitch range** | Mezzo. Vocal sounds mostly 190–260 Hz. The yowl glides far above this. |
| **Pace** | Short, controlled and economical. The one exception is the yowl, which is explosive. |
| **Accent** | None (no words). |
| **Voice-design text** | "A woman in her late twenties, dry and precise, slightly tense, clipped delivery, mezzo-soprano range. Closed-mouth nasal 'hm' sounds and sharp breaths. No words." |

**Sound list.**

| ID | Sound | Used for | Length | Brief |
|---|---|---|---|---|
| H01 | Label-maker *zzzip-click* | Her plan in motion | 0.35–0.5 s | A quick ratchet-zip of tape feeding, ending in one crisp mechanical click. A prop sound (Foley or licensed SFX), not a voice. |
| H02 | Tight closed-mouth "hm!" | Decision, disapproval | 0.2–0.3 s | Closed-mouth, clipped, rising a little (about 230 to 280 Hz). |
| H03 | Sharp intake hiss | Alarm, the instant before she snaps | 0.3–0.45 s | A breathy inhale through the teeth, bright noise (3–7 kHz) with a short rise. |
| H04 | Teacup-on-saucer *clink* | Her "I'm calm" sound (when she isn't) | 0.25–0.4 s | Ceramic on ceramic: a bright ring (2–4 kHz) with a short decay. |
| H05 | Full yowl | The snap. **At most once per Short.** | 0.8–1.3 s | An explosive pitch glide (about 350 to 900 to 450 Hz). A blend of cat vocal and adult woman, never cute. Peak limit −3 dBFS. |
| H06 | Tail-flick swish, twice | The anticipation tell | 0.12 s each, 0.25 s apart | A soft cloth whoosh. It must land exactly on the two visual flicks. |

**Music motif (for JAY-21):** fussy pizzicato strings and a precise woodblock.

## 7. Canonical prompt block (Hollis)

**Trigger word: `LEhollis`** ("Lease Enemies" + Hollis; a made-up token, so it does not collide with real words or names). Every training caption and every generation prompt for her starts with it. **Nobody re-describes her freehand.**

**Image prompt (keyframes), copy exactly:**

```
LEhollis, an anthropomorphic tabby cat woman, 29, tall and slim with an upright posture, oatmeal-tan fur with dark-brown tabby stripes on the forehead and cheeks, large pale lime-green eyes, tall pointed ears with blush-pink inner ears, a long slender tail with six dark-brown rings and a solid dark-brown tip, wearing a warm-white collared shirt under an oversized forest-green open-front cardigan with ribbed cuffs and hem, ink-black trousers, bare feet, painterly 2D feature-animation style, soft lighting
```

**Fixed negative prompt:**

```
stripes on the body, patterned clothing, buttons, logos, text, letters, jewellery, glasses, shoes, extra fingers, different outfit, different colours, oversaturated, neon, 3D render, photo, blurry
```

**Video prompt rule.** Video shots start from an approved keyframe (image to video, or first frame plus last frame). The video prompt gives the trigger word and the motion only (for example "LEhollis straightens a picture frame while sliding past"). It never re-describes her look.

**Training caption format.** `LEhollis, <view or expression or pose>, <background>`. Example: `LEhollis, three-quarter view, standing, plain grey background`. All captions use the same wording for the same thing.

**Colour words and hex codes.** The prompt uses colour words only. Do **not** paste a hex code into an edit prompt: the model reads it as a flat paint colour, and her cardigan has painted shading (this darkened it toward emerald in our first re-rolls). Hex codes are for the palette check, not for prompts.

**Models.** Image keyframes and the video model are fixed by the JAY-20 shoot-out. The character LoRAs are trained on the training set listed in section 9.

## 8. Continuity QA for Hollis

The automated QA ([JAY-20](/JAY/issues/JAY-20), plan §4.5) samples about every 8th frame of a shot, crops her, and scores the crop against this Bible. **A shot passes only if every check passes.** A hard fail (below) means a retake, and the shot is never published. These are the Art Director's thresholds; JAY-20 implements and calibrates them.

| # | Check | How it is measured | Pass |
|---|---|---|---|
| 1 | Palette: cardigan | Key-light tone (lightest third of the cardigan pixels) against the locked hex in §4 | ΔE ≤ 8 and hue within ±6° |
| 2 | Palette: other regions | Same method for fur, shirt, trousers, markings and eyes | ΔE ≤ 12. Advisory until JAY-20 calibrates it on approved shots |
| 3 | Identity | CCIP and DINOv2/CLIP similarity of the crop against the turnaround and the 16 expressions | At or above the 5th percentile of the approved pilot shots (set in JAY-20, not guessed here) |
| 4 | Proportions | On full-body, roughly upright frames: the ratios in §3 | Each within ±10 % |
| 5 | Outfit | Vision-model yes/no checklist (below) | All yes |
| 6 | Markings | Forehead, cheeks, body and tail checklist (below) | All yes |

**Outfit checklist (answer yes or no).**
1. Is the cardigan forest green, open at the front, with ribbed cuffs and hem and no buttons?
2. Is there a warm-white collared shirt under it?
3. Are the trousers black and straight-leg?
4. Are the feet bare, with no shoes and no socks (when the feet are in frame)?
5. Is the clothing free of logos, text and patterns, and is she free of glasses and jewellery?

**Markings checklist (answer yes or no).**
1. Three dark stripes and a spot above each eye on the forehead; two stripes per cheek, mirrored left and right?
2. No stripes or patches on the body, arms or legs?
3. When the whole tail is in frame: 5 to 7 dark rings and a solid dark tip?

**Hard fails: retake, never publish.**
- Shoes or socks.
- A cardigan colour that fails check 1, or any neon or saturated colour.
- A closed, buttoned or different cardigan, or different trousers.
- Stripes or patches on the body.
- Extra or missing fingers or limbs.
- A face that is visibly not her (check 3 below threshold).
- A one-sided mark, scar or torn ear.

**Allowed variation (not a fail).** Painted shading and light direction, the colour cast of a lamp or a night window, perspective foreshortening in falls and lying poses (check 4 is skipped for those), and the exact tail curl.

**Variants are separate.** The five damage states and the pyjamas are separate variants with their own reference sheets and thresholds, and are not part of v1.0. In a damage state the check-1 palette rules do not apply to the changed area (for example the soaked cardigan is darker).

**Human layer (plan §4.5).** The Art Director reviews a contact sheet of every episode before anything is scheduled. The user blind-checks 20 random shots a week for the first month. A drop in the episode's consistency score blocks publishing until it is fixed.

## 9. Assets and checksums

Every file is on the studio media drive under `D:\youtube_channel\characters\hollis\`. SHA-256 below; the studio-wide list is `D:\youtube_channel\asset_register.csv`. Every take's seed and settings are in `sheets\log.jsonl`.

| Asset | File | SHA-256 |
|---|---|---|
| Approved concept pick (you, 30 Nov 2026) | `approved_pick\hollis_c036_s1250669528.png` | `68878f0e40e44a2bd8ac7cbf79bae02578b2ae154f806bc91e328d583011522c` |
| Edit source, head (made from the pick; the pick is never modified) | `refs\hollis_head_ref.png` | `34c1222d5b9e18a1681118b0bbc8d7c4f397bbbd4d92742b8bf7fe58d15a8490` |
| Edit source, full (made from the pick; the pick is never modified) | `refs\hollis_full_ref.png` | `82ae4696b2d1b2d63fbed6d3051e0cccf1d7c44a8d5616077594b397cfededd3` |
| Edit source, land (made from the pick; the pick is never modified) | `refs\hollis_land_ref.png` | `e78daf0e75c2fc07fa3e532424c712214732d180e36368bdcf00ba77f1cd2a4b` |
| Turnaround master: front | `sheets\hollis_turn_front__v2_s89796454.png` | `60b6c884b78abfdd6912ff780b05edbc5d5d4bc5fcc50bcb36a62f57c876d479` |
| Turnaround master: 34 | `sheets\hollis_turn_34__v2_s430266070.png` | `2ac3d18d2082161ebb5ab76e31b78305c97dedb2c190ea0429c3e171567a96fd` |
| Turnaround master: side | `sheets\hollis_turn_side__v2_s215823790.png` | `78693fa42a03bcb58d78f8e05105ebba391c0bfc83e06f75db7752aa1291249d` |
| Turnaround master: back | `sheets\hollis_turn_back__v2_s89354299.png` | `5529595eaf79f5bb8c20e6aa74eef01fb6ec186c0e53b6d2fd946f14a65c436a` |
| palette.json (measured values) | `palette.json` | `83a39db99b2365f032c77e69ff8a9748f383d3368a4dbc28cc5f90ee924eb2a1` |
| proportions.json (measured values) | `proportions.json` | `64102d96cd75856838feca8a2368e4c76775677fc7aa3dca2c88e827e6fe2644` |

**Models used.** Concepts: Qwen-Image fp8. Model sheets: Qwen-Image-Edit-2511 fp8 mixed, 20 steps, CFG 2.5, euler/simple sampler. Both are Apache-2.0 and marked commercially usable in `licence_register.csv`. Garment colour corrections, where used, are logged in `sheets\palette_norm.jsonl` with before/after values and the original kept.

**Backup.** _Not in place yet._ Plan §4.3 step 5 calls for nightly backups of reference images. There is no second location the studio may write to yet, so this needs a decision (see the task comment).

## 10. Human creative pass record

Purely AI-made art generally can't be copyrighted, and human creative work on it can. This section is the written record that shows the human contribution. **It is empty until the pass is done.** The how-to is in the [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide).

| Field | Entry |
|---|---|
| Done by | _(you, or the freelancer you choose on the JAY-13 Studio decisions card)_ |
| Dates | |
| Views reworked | _(front, three-quarter, side, back, face, hands, tail, outfit)_ |
| Master files | _(file names and SHA-256, added by the Art Director after checking them against §2 to §4)_ |
| Process evidence | _(layered .kra files, screen recording or timestamped screenshots, and `creative_pass_log.csv`)_ |
| Sign-off | _"I made the creative changes listed in the log myself. Name, date."_ |

## 11. Variants, open decisions, changelog and approval

**Variants, not part of v1.0.** Each needs its own reference sheet and your approval. They are built from the frozen v1.0 sheet, after it is approved.
- Five damage states: soot-faced, flattened, frazzled, soaked, dizzy (Story Bible §2.4 rule 3).
- Pyjamas, for the 2 a.m. and 3 a.m. premises E09, E13, E19 and E27 (Story Bible §3.6).

**Open decisions for you** (I chose a default for each so work could go on; say if you want a different one, ideally before the creative pass):
1. **Tabby markings versus the Story Bible.** Story Bible §3.1 says her fur has "no stripes, patches or tuxedo markings". The concept you picked has tabby stripes on the head and neck and rings on the tail. I kept your pick and wrote the markings down as locked, symmetric features (§2). If you would rather follow the Story Bible, the face and tail change, so tell me before the creative pass. The Story Bible's visual note then needs a one-line update either way.
2. **Barefoot.** Your pick is cut off at the knees, and the Story Bible gives no footwear. I locked bare feet, because it is the simplest design to keep identical, and the whole show is set indoors. House slippers or shoes would add a footwear item to this Bible.
3. **Tail: 6 rings and a dark tip.** The pick shows only part of the tail. AI renders vary between 4 and 8 rings, so the creative pass draws the locked count.
4. **Painterly style.** Your pick of the painterly look replaces the "flat colours, one line weight" wording in plan §4.1. The palette lock is therefore the measured key-light tone, with shading derived from it, and QA scores that tone (§4 and §8).
5. **Who does the creative pass:** you (the default), or a freelancer.

**Changelog.**
| Version | Date | Change |
|---|---|---|
| v1.0 draft | 30 Nov 2026 | First complete draft: identity, design lock, measured proportions and palette, model sheets, QA, voice and sound brief, prompt block. Not frozen. |

**Approval.** Pending. You approve this Bible on [JAY-16](/JAY/issues/JAY-16) after the creative pass. From then it is frozen at v1.0, and any change needs your approval and a version bump.
