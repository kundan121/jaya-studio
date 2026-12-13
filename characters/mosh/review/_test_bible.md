# Character Bible: Mosh, the Improviser

| | |
|---|---|
| **Show** | *Lease Enemies*, Channel A |
| **Character** | Mosh: raccoon, 27, he/him |
| **Status** | **DRAFT. Not frozen.** It freezes at v1.0 when you approve it, after the human creative pass |
| **Version** | v1.0 draft, 30 Nov 2026 |
| **Owner** | Art Director |
| **Built from** | [Plan §4](/JAY/issues/JAY-13#document-plan), [Story Bible](/JAY/issues/JAY-15#document-story-bible), your approved concept pick (30 Nov 2026) |
| **Task** | [JAY-16](/JAY/issues/JAY-16) |

**Read this first.**
- This is the one reference for how Mosh looks, sounds and is prompted, for every future shot. Nobody re-describes Mosh freehand.
- **What I need from you:** (1) look at the five model sheets in §5; (2) answer the open decisions in §11; (3) do the human creative pass, or choose a freelancer (guide: [creative pass guide](/JAY/issues/JAY-16#document-creative-pass-guide)); then (4) approve. Nothing is frozen until step 4.
- **Contents:** 1 Identity · 2 Design lock · 3 Proportions · 4 Palette · 5 Model sheet · 6 Voice and sound brief · 7 Canonical prompt block · 8 Continuity QA · 9 Assets and checksums · 10 Human creative pass record · 11 Variants, open decisions, changelog, approval.

## 1. Identity (from the Channel A Story Bible, [JAY-15](/JAY/issues/JAY-15) §3.2)

| | |
|---|---|
| **Name** | Mosh |
| **Show** | *Lease Enemies*, Channel A |
| **Species and age** | Raccoon (anthropomorphic, walks upright), 27. An adult. he/him |
| **Role** | "The Improviser" |
| **Day job** | Line cook on late shifts |
| **Personality** | Warm, shameless and endlessly resourceful. His room is a curated hoard: "it's not junk, it's *inventory*." He sincerely believes every rule is a suggestion. |
| **Wants** | Comfort and snacks. Freedom from schedules. Quietly, for Hollis to like him (this is what makes team-ups land). |
| **Fears** | The vacuum cleaner (planted E06, conquered E29). Paperwork and commitment (the renewal form). Being kicked out. |
| **Comedic role** | The chaos agent. He never plans more than one step ahead, wins through improvisation and luck, and loses through greed. |

**Behaviour rules (canon).**
1. He never plans more than one step. If he is holding a diagram, it's Hollis's, and upside down.
2. Greed breaks him at the peak: when he's winning, he takes one bite too many.
3. He never apologises directly. He leaves a gift instead, always a questionable one.
4. He always leaves a trace (crumbs, a paw print, a dropped sticky note), so the audience can solve the whodunnit before Hollis does.
5. He hums while sneaking. The hum is how he gives himself away.

**What this means for the look (animator notes).**
- Round, chunky and low to the ground. His shapes are circles. Big, loose, bouncy movement.
- The tail has a fixed ring count (4 dark rings plus a dark tip), so QA can track it.
- The mask is symmetric. Never give him a torn ear, a scar or any other one-sided mark.

## 2. Design lock: what must never change

**Look.** Painterly 2D feature-animation style (your pick "C", 30 Nov 2026): soft painted shading and rim light, no hard black outline, low detail. There is no line weight to lock because forms are held by painted edges. What is locked is the palette (§4), the shapes and proportions (§2 and §3) and the features below.

**Shape language: circles.** A round head, round ears, a big round belly under the hoodie, round paws, a low centre of gravity and a fat bushy tail. He has to read as a wide round solid shape, clearly different from Hollis's tall narrow one (silhouette test, sheet 1).

**Face (drawn symmetric).**
- **Bandit mask:** black, perfectly symmetric left to right, sweeping from the nose bridge across both eyes to the cheeks, outlined in cream.
- **Brows:** a cream brow patch above each eye, tapering outward.
- **Muzzle:** cream-white, with a rounded black nose.
- **Eyes:** small and dark brown.
- **Ears:** round, with a dark inner and a cream rim.
- **Cheeks:** a cream cheek ruff with fine whiskers.
- Warm and easygoing by default: a relaxed half smile.

**Markings (locked; one-sided or extra marks are rejected).**
- **Body fur:** plain warm grey. No scars, no torn ear, no patches.
- **Tail:** fat and bushy, warm-grey bands alternating with **4 dark brown-black rings plus a dark tip**. QA tracks the count.

**Outfit: a uniform, identical in every episode.**
- **Hoodie:** one oversized, plain, muted mustard hoodie. Hood down and bunched behind the neck, two drawstrings with small metal tips, a front pouch pocket, ribbed cuffs and hem, **sleeves pushed up to the forearms**. No logo, no print, no zip.
- **Legs and feet:** no trousers. Warm-grey fur legs under the hoodie hem, **barefoot** with dark paws and small claws.
- **Accessories:** none.

**Hands.** Dark brown-black paws with four fingers and a thumb, small claws. Hands are the weakest part of every AI image, so the creative pass redraws them.

**Never.** A bright or neon yellow hoodie (the AI drifts this way in roughly one view in four, and the Story Bible §4.6 bans saturated colour as a "made for kids" signal). Logos, print or pattern on the hoodie. Trousers or shoes. A slim body. Any one-sided mark, scar or torn ear. A fifth colour on the hoodie. Chibi proportions: he is an adult.

## 3. Proportions (measured and written)

Measured on the front view `mosh_turn_front__v2_s961242221.png` with `tools/measure_proportions.py`, from landmarks read off the image (every reading is in `proportions.json`). **These are provisional:** I re-read them on the creative-pass master before v1.0 is frozen, because the master replaces the AI front view. The Continuity QA proportion check (§8) uses these ratios with a **±10 % tolerance**, on full-body, roughly upright frames only.

| What | Value | How it reads |
|---|---|---|
| Figure height | **4.8 heads** | ear tip to sole, where one head = ear tip to chin |
| Head width ÷ skull height | **1.81** | cheek tuft to cheek tuft, over top of skull to chin |
| Ear height ÷ head height | **0.10** | ear tip to top of skull, over ear tip to chin |
| Eye line above the chin ÷ skull height | **0.51** | how high the eyes sit in the skull |
| Gap between the eyes ÷ eye width | **1.71** | 1.0 = the eyes are one eye width apart |
| Shoulder width ÷ head width | **1.36** | garment width at the shoulder line |
| Widest garment width ÷ head width | **1.89** | sleeves and belly included |
| Widest garment width ÷ figure height | **0.65** | the body's bulk; the tail is not counted |
| Garment hem, measured down from the ear tip | **0.74 of height** | bottom of the cardigan or hoodie |
| Leg length ÷ figure height | **0.26** | leg split (or hem, if hidden) down to the sole |

**Guide lines on sheet 1** (each is a fraction of figure height, measured down from the ear tip at 0.00 to the sole at 1.00): skull top 0.02, eye line 0.11, chin 0.21, shoulder 0.27, hem 0.74.

The other three views are scaled to the same height and stand on the same ground line, so these lines show at a glance if a view drifts. A figure that is 4.8 heads tall (968 px on the measured image) is the written height for Mosh; shots are not allowed to stretch or squash it.

## 4. Palette (locked hex codes)

Measured from your approved pick (`mosh_c012_s1632937091.png`, SHA-256 `15e46bf7f8be4d5dfbdafe82d896f05712df727bc758aa13d0296c67e2b882f9`), not chosen by eye, using region and Lab-range masks (`tools/palette_regions.py`). At most six colours plus one accent.

| Colour | Hex | Where |
|---|---|---|
| Mustard | `#F1BA5F` | oversized hoodie (key-light tone; shade is derived) |
| Mustard (shade) | `#E2A64E` | derived by lighting; not a separate colour |
| Warm grey | `#967B6A` | body, legs, tail light bands |
| Mask brown-black | `#312421` | bandit mask, nose, eyes, paws, tail rings |
| Cream | `#F3E4D6` | mask outline, muzzle, ear rims |

**Why the garment hex is the key-light tone.** The art style is painterly, so a garment is shaded: its average colour is darker than its colour. The locked hex of a garment is its key-light tone (the lightest third of its pixels), and the palette check scores that tone, so shading cannot cause a false alarm. I learned this the hard way: quoting a garment's average colour in an edit prompt darkened Hollis's cardigan toward emerald. **Hex codes are for the palette check only. Prompts use colour words.**

**How well the check works.** I ran it on all 80 sheet images made so far for Mosh: 53 pass and 27 fail. The images that pass score ΔE up to 7.8; the images that fail start at 9.5 and reach 34. The limit of 8 sits in that gap. (The failures are the views where the AI drifted to a neon-yellow hoodie; they are the ones I judged off-model by eye before measuring them.)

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
| front | `mosh_turn_front__v2_s961242221.png` | 961242221 |
| 34 | `mosh_turn_34__v2_s1762292089.png` | 1762292089 |
| side | `mosh_turn_side__v2_s279218473.png` | 279218473 |
| back | `mosh_turn_back_s1493057708.png` | 1493057708 |

**Do and don't.** Sheet 5 shows rejected takes with the reason, taken from this lead's own test runs, so the failures to avoid are real ones.

## 6. Voice profile and sound-library brief (feeds [JAY-21](/JAY/issues/JAY-21))

**Channel A has no dialogue.** Mosh "speaks" through a fixed library of non-verbal sounds, body language and music. This section is the brief; the sounds themselves are made and registered in JAY-21 and linked back here.

**Rules (studio rules and plan §4.6).**
- Designed synthetic voices only (for example VoxCPM2 or Qwen3-TTS voice design), or a consenting actor under a written contract. **Never clone a real person.**
- One locked recipe: the design text, model, seed and settings are recorded once and reused forever. Every clip gets a speaker-similarity check against the reference.
- Adult tone throughout. **No squeaky baby-voice SFX** (Story Bible §4.6), so his "squeak" is an adult throat crack.

**Voice profile.**

| | |
|---|---|
| **Timbre** | An adult man in his late twenties: warm, loose and a little husky. Playful and easygoing. |
| **Pitch range** | Baritone to tenor. Humming and grunts mostly 110–170 Hz. The chitter sits higher (350–600 Hz). |
| **Pace** | Bouncy and loose, with quick staccato bursts when excited. |
| **Accent** | None (no words). |
| **Voice-design text** | "A man in his late twenties, warm and a little husky, easygoing and playful, baritone range. Chittering giggles and closed-mouth humming. No words." |

**Sound list.**

| ID | Sound | Used for | Length | Brief |
|---|---|---|---|---|
| M01 | Chittering giggle | Delight, scheming | 0.8–1.6 s | Fast staccato pulses (7–10 per second, 350–600 Hz): a raccoon chitter blended with a warm human giggle. |
| M02 | Big crunch | Eating at the peak ("one bite too many") | 0.4–0.7 s | A crisp, close-miked crunch (cracker or chip). A prop sound, not a voice. |
| M03 | The rummage | Searching his hoard | 1–2.5 s | A rapid, rhythmic rattle-clatter of cans, cutlery and plastic. |
| M04 | Sneaking hum | Whenever he sneaks. It gives him away. | about 1.6 s | A **short original 4-note tune**, closed-mouth and low (110–160 Hz), bouncy. Composed for us. It must not resemble any existing tune (similarity check in JAY-21). |
| M05 | Squeaky gulp | When he's caught | 0.35–0.5 s | A dry adult throat gulp ending in a small pitch crack. **Not** a baby squeak. |

**Music motif (for JAY-21):** bouncy tuba, walking bass and brushed snare.

## 7. Canonical prompt block (Mosh)

**Trigger word: `LEmosh`** ("Lease Enemies" + Mosh; a made-up token, so it does not collide with real words or names). Every training caption and every generation prompt for him starts with it. **Nobody re-describes him freehand.**

**Image prompt (keyframes), copy exactly:**

```
LEmosh, an anthropomorphic raccoon man, 27, round and chunky with a big belly and a low centre of gravity, warm-grey fur, a symmetrical black bandit mask outlined in cream, round ears with cream rims, a big bushy tail with four dark-brown rings and a dark tip, wearing an oversized plain muted-mustard hoodie with the hood down, drawstrings, a front pocket and sleeves pushed up to the forearms, no trousers, bare feet, painterly 2D feature-animation style, soft lighting
```

**Fixed negative prompt:**

```
logos, text, letters, print or pattern on the hoodie, trousers, shoes, jewellery, slim body, one-sided marks, torn ear, neon yellow, saturated yellow, oversaturated, 3D render, photo, blurry
```

**Video prompt rule.** Video shots start from an approved keyframe (image to video, or first frame plus last frame). The video prompt gives the trigger word and the motion only (for example "LEmosh tiptoes past the couch, humming"). It never re-describes his look.

**Training caption format.** `LEmosh, <view or expression or pose>, <background>`. Example: `LEmosh, front view, standing, plain grey background`. All captions use the same wording for the same thing.

**Colour words and hex codes.** The prompt uses colour words only, and says "muted" mustard: left alone, the model drifts to a neon yellow in about a quarter of views, which the Story Bible (§4.6) forbids as a "made for kids" signal. Hex codes are for the palette check, and for the colour-normalisation step when a good image has drifted.

**Models.** Image keyframes and the video model are fixed by the JAY-20 shoot-out. The character LoRAs are trained on the training set listed in section 9.

## 8. Continuity QA for Mosh

The automated QA ([JAY-20](/JAY/issues/JAY-20), plan §4.5) samples about every 8th frame of a shot, crops him, and scores the crop against this Bible. **A shot passes only if every check passes.** A hard fail (below) means a retake, and the shot is never published. These are the Art Director's thresholds; JAY-20 implements and calibrates them.

| # | Check | How it is measured | Pass |
|---|---|---|---|
| 1 | Palette: hoodie | Key-light tone (lightest third of the hoodie pixels) against the locked hex in §4 | ΔE ≤ 8 and hue within ±6° |
| 2 | Palette: other regions | Same method for fur, mask, cream and tail rings | ΔE ≤ 12. Advisory until JAY-20 calibrates it on approved shots |
| 3 | Identity | CCIP and DINOv2/CLIP similarity of the crop against the turnaround and the 16 expressions | At or above the 5th percentile of the approved pilot shots (set in JAY-20, not guessed here) |
| 4 | Proportions | On full-body, roughly upright frames: the ratios in §3 | Each within ±10 % |
| 5 | Outfit | Vision-model yes/no checklist (below) | All yes |
| 6 | Markings | Mask, brows and tail checklist (below) | All yes |

**Outfit checklist (answer yes or no).**
1. Is the hoodie a muted mustard (not bright or neon yellow), plain, with the hood down?
2. Are the sleeves pushed up to the forearms, with a front pouch pocket and drawstrings?
3. Is the hoodie free of logos, print, pattern and zip?
4. Is he without trousers and shoes (when the legs and feet are in frame)?

**Markings checklist (answer yes or no).**
1. Is the black bandit mask symmetric, outlined in cream, with a cream brow patch above each eye?
2. Are both ears round with a cream rim, and is there no scar or torn ear?
3. When the whole tail is in frame: 4 dark rings and a dark tip?

**Hard fails: retake, never publish.**
- A bright or neon yellow hoodie (check 1 fails). This is the drift to watch: the AI produces it in about one view in four unless corrected, and Story Bible §4.6 bans saturated colour.
- Logos, print or pattern on the hoodie; trousers or shoes.
- A slim body.
- Extra or missing fingers or limbs.
- A face that is visibly not him (check 3 below threshold).
- A one-sided mark, scar or torn ear.

**Allowed variation (not a fail).** Painted shading and light direction, the colour cast of a lamp or a night window, perspective foreshortening in falls and lying poses (check 4 is skipped for those), the exact tail curl, and sleeves slipping a little during action.

**Variants are separate.** The five damage states and the pyjamas are separate variants with their own reference sheets and thresholds, and are not part of v1.0. In a damage state the check-1 palette rules do not apply to the changed area (for example the soaked hoodie is darker).

**Human layer (plan §4.5).** The Art Director reviews a contact sheet of every episode before anything is scheduled. The user blind-checks 20 random shots a week for the first month. A drop in the episode's consistency score blocks publishing until it is fixed.

## 9. Assets and checksums

Every file is on the studio media drive under `D:\youtube_channel\characters\mosh\`. SHA-256 below; the studio-wide list is `D:\youtube_channel\asset_register.csv`. Every take's seed and settings are in `sheets\log.jsonl`.

| Asset | File | SHA-256 |
|---|---|---|
| Approved concept pick (you, 30 Nov 2026) | `approved_pick\mosh_c012_s1632937091.png` | `15e46bf7f8be4d5dfbdafe82d896f05712df727bc758aa13d0296c67e2b882f9` |
| Edit source, head (made from the pick; the pick is never modified) | `refs\mosh_head_ref.png` | `3026dafdd9a3c784e5d8e1f8b9a29261b9219f081238f7d664aff4b7d1a8ee26` |
| Edit source, land (made from the pick; the pick is never modified) | `refs\mosh_land_ref.png` | `3e2f45e2d3691c1e5f20ccbc0d4fa7f1d23abddfecb93edaeadcc638976dd72c` |
| Turnaround master: front | `sheets\mosh_turn_front__v2_s961242221.png` | `f8920bc2f089bef4102e50d82be3025030c3489efdf24a296f06ea34b19c789a` |
| Turnaround master: 34 | `sheets\mosh_turn_34__v2_s1762292089.png` | `7540df2f3699833b9d8b0acaf64d544f1cf3596cbdb48252fd67f07edc621ec2` |
| Turnaround master: side | `sheets\mosh_turn_side__v2_s279218473.png` | `999a4a8cd08fe4f64ff853aedd0c5fccb8341a9f555d9e1a02e06ec216b8d67b` |
| Turnaround master: back | `sheets\mosh_turn_back_s1493057708.png` | `ae738cca891bcc383d4a7108ac8941fabbf4e3d6bc0450386ecb638e13a05f51` |
| palette.json (measured values) | `palette.json` | `a50375e2ac7112822e7fb48df3fe17eedfad483fd573888c1669e66ea14f852d` |
| proportions.json (measured values) | `proportions.json` | `364c825042f649225c1fd7865e6425a4abef8b9110e9f655209fa3d4926bef2a` |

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
1. **Hoodie colour.** Left alone, the AI drifts to a bright yellow in about one view in four. The lock is the muted mustard measured from your pick, and any drifted view is colour-corrected on the hoodie only, with the original kept. Nothing to decide, but this is the drift QA watches most closely.
2. **No trousers.** Your pick shows bare fur legs under the hoodie, so that is locked. Shorts or trousers would add a clothing item to this Bible.
3. **Tail: 4 rings and a dark tip**, as the Story Bible suggests. The pick shows only part of the tail, and AI renders vary, so the creative pass draws the locked count.
4. **Painterly style.** Your pick of the painterly look replaces the "flat colours, one line weight" wording in plan §4.1. The palette lock is therefore the measured key-light tone, with shading derived from it, and QA scores that tone (§4 and §8).
5. **Who does the creative pass:** you (the default), or a freelancer.

**Changelog.**
| Version | Date | Change |
|---|---|---|
| v1.0 draft | 30 Nov 2026 | First complete draft: identity, design lock, measured proportions and palette, model sheets, QA, voice and sound brief, prompt block. Not frozen. |

**Approval.** Pending. You approve this Bible on [JAY-16](/JAY/issues/JAY-16) after the creative pass. From then it is frozen at v1.0, and any change needs your approval and a version bump.
