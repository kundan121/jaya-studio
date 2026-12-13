## 7. Canonical prompt block (Hollis)

**Trigger word: `LEhollis`** ("Lease Enemies" + Hollis; a made-up token, so it does not collide with real words or names). Every training caption and every generation prompt for her starts with it. **Nobody re-describes her freehand.**

**Which prompt to use where** (your decision, "use the block where it works", 7 Dec 2026, JAY-9 card bbc717ce):

| Job | What to write |
|---|---|
| Keyframes edited from the model sheets (Qwen-Image-Edit-2511, the approved line-up in `pipeline\model_lineup.json`) | **Her canonical block below, copied exactly, then the scene.** The model-sheet views are the reference images. |
| LoRA training captions | The caption format below. |
| Text-only prompts, once her LoRA exists | Her canonical block below, then the scene. |
| Video | The trigger word and the motion only (video prompt rule below). |

**Image prompt (canonical block), copy exactly:**

```
LEhollis, an anthropomorphic tabby cat woman, 29, tall and slim with an upright posture, warm oatmeal-tan fur with soft brown tabby markings on the head only: three short stripes in the middle of the forehead, a small spot above each eye, two thin stripes on each cheek, brown rims on the ears, a few stripes on the nape, large lime-green eyes with a thin black eyeliner wing, tall pointed ears with blush-pink inner ears, a long slender tail with brown rings and a long dark brown tip, wearing a warm-white collared shirt under an oversized forest-green open-front cardigan with ribbed cuffs and hem, ink-black trousers, smooth plain tan hands, bare plain tan feet, painterly 2D feature-animation style, soft lighting
```

**Fixed negative prompt:**

```
stripes on the body, striped arms, striped hands, striped feet, spots on the body, white bib, tuxedo markings, ginger fur, grey fur, plain tail, extra eyes, patterned clothing, buttons, logos, text, letters, jewellery, glasses, shoes, socks, extra fingers, different outfit, different colours, oversaturated, neon, 3D render, photo, blurry
```

**Video prompt rule.** Video shots start from an approved keyframe (image to video, or first frame plus last frame). The video prompt gives the trigger word and the motion only (for example "LEhollis straightens a picture frame while sliding past"). It never re-describes her look.

**Training caption format.** `LEhollis, <view or expression or pose>, <background>`. Example: `LEhollis, three-quarter view, standing, plain grey background`. All captions use the same wording for the same thing.

**Colour words and hex codes.** The prompt uses colour words only. Do **not** paste a hex code into an edit prompt: the model reads it as a flat paint colour, and her cardigan has painted shading (this darkened it toward emerald in our first re-rolls). Do not write "pale" about her eyes either: in a test it made the irises grey-mint. Hex codes are for the palette check, not for prompts.

**Test result (JAY-9 comment 9e51f743, 7 Dec 2026): the block passes.** It was rendered on the approved keyframe set-up: Qwen-Image-Edit-2511 bf16, the two turnaround views as references, 40 steps, CFG 4, the fixed negative above, seeds 620101 and 620102. Each take was compared with the same scene written with the short "keep her design exactly" instruction.

| | Cardigan ΔE (gate ≤ 8) | Identity CLIP | Outfit and markings (checks 5, 6) |
|---|---|---|---|
| Canonical block | **3.5 and 4.3, pass** | 0.83 and 0.88 | pass |
| Plain instruction | 4.7 and 6.0, pass | 0.89 and 0.82 | pass |

The block gives a cardigan colour closer to the lock, and the tail rings and dark tip come out right. The test sheet is attached to [JAY-9](/JAY/issues/JAY-9). These were side and three-quarter scenes, so check 4 skipped them, as it should.

**Models.** The line-up is fixed by [JAY-62](/JAY/issues/JAY-62) (your card 520f2e42, 7 Dec 2026) and recorded in `pipeline\model_lineup.json`. Changing it needs your approval.
- **Keyframes:** Qwen-Image-Edit-2511 (bf16 for finals, 40 steps, CFG 4). Render at least 2 seeds per edit and let Continuity QA pick.
- **Alternative for her full-body keyframes only:** HiDream-O1-Image.
- **Video:** Wan 2.2 I2V A14B, from an approved keyframe.
- Qwen-Image-2512 makes backgrounds and props only, never a lead character.
- Her LoRA is trained on the training set in §9.

Any change to the block's wording after v1.0 needs your approval and a version bump.
