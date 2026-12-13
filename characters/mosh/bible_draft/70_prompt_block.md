## 7. Canonical prompt block (Mosh)

**Trigger word: `LEmosh`** ("Lease Enemies" + Mosh; a made-up token, so it does not collide with real words or names). Every training caption and every text-only prompt for him starts with it. **Nobody re-describes him freehand.**

**Which prompt to use where** (your decision, "use the block where it works", 7 Dec 2026, JAY-9 card bbc717ce):

| Job | What to write |
|---|---|
| Keyframes edited from the model sheets (Qwen-Image-Edit-2511, the approved line-up in `pipeline\model_lineup.json`) | **The plain instruction below, copied exactly, then the scene. Not the canonical block.** The model-sheet views are image 1 and image 2. |
| LoRA training captions | The caption format below. |
| Text-only prompts, once his LoRA exists | His canonical block below, then the scene. |
| Video | The trigger word and the motion only (video prompt rule below). |

**Plain instruction for edited keyframes, copy exactly:**

```
The raccoon man in image 1 and image 2 is the same character. Keep his design, markings, colours, proportions and hoodie exactly.
```

**Image prompt (canonical block), copy exactly:**

```
LEmosh, an anthropomorphic raccoon man, 27, round and chunky with a big belly and a low centre of gravity, warm-grey fur, a symmetrical black bandit mask outlined in cream, short ears with rounded tips and cream rims, a big bushy tail with three dark brown-black rings and a dark tip cap, wearing an oversized plain muted-mustard hoodie with the hood down, drawstrings, a front pocket and sleeves pushed up to the forearms, no trousers, bare dark-brown paw feet, painterly 2D feature-animation style, soft lighting
```

**Fixed negative prompt:**

```
logos, text, letters, print or pattern on the hoodie, trousers, shoes, jewellery, slim body, pink hands, pink feet, extra eyes, one-sided marks, torn ear, neon yellow, saturated yellow, oversaturated, 3D render, photo, blurry
```

**Video prompt rule.** Video shots start from an approved keyframe (image to video, or first frame plus last frame). The video prompt gives the trigger word and the motion only (for example "LEmosh tiptoes past the couch, humming"). It never re-describes his look.

**Training caption format.** `LEmosh, <view or expression or pose>, <background>`. Example: `LEmosh, front view, standing, plain grey background`. All captions use the same wording for the same thing.

**Colour words and hex codes.** The block uses colour words only, and says "muted" mustard: from text alone, the model drifts to a neon yellow in about a quarter of views, which the Story Bible (§4.6) forbids as a "made for kids" signal. In edits, the hoodie colour already comes from the reference sheets, and "muted" pushes it too far (test below). That is why edited keyframes use the plain instruction. Hex codes are for the palette check, and for the colour-normalisation step when a good image has drifted.

**Test result (JAY-9 comment 9e51f743, 7 Dec 2026): the block fails the palette check in edits.** It was rendered on the approved keyframe set-up: Qwen-Image-Edit-2511 bf16, the two turnaround views as references, 40 steps, CFG 4, the fixed negative above, seeds 620101 and 620102. Each take was compared with the same scene written with the plain instruction.

| | Hoodie ΔE (gate ≤ 8) | Identity CLIP | Outfit and markings (checks 5, 6) |
|---|---|---|---|
| Canonical block | **10.9 and 9.5, FAIL** | 0.91 and 0.92 | pass |
| Plain instruction | 5.2 and 7.1, pass | 0.90 and 0.90 | pass |

- With the block, the hue is right, but the hoodie comes out duller and darker (`#D4A75A` and `#D6A453` against the locked `#F1BA5F`). The likely cause is the word "muted".
- The block did improve his body shape (the big belly) and his identity scores, so it stays as written for LoRA captions and text-only prompts.
- **Before the block is first used for text-only prompts with his LoRA, it is tested again on the palette check.** "Muted" may dull the hoodie there too. Any wording change needs your approval and a version bump.
- The test sheet is attached to [JAY-9](/JAY/issues/JAY-9). These were side and three-quarter scenes, so check 4 skipped them, as it should.

**Models.** The line-up is fixed by [JAY-62](/JAY/issues/JAY-62) (your card 520f2e42, 7 Dec 2026) and recorded in `pipeline\model_lineup.json`. Changing it needs your approval.
- **Keyframes:** Qwen-Image-Edit-2511 (bf16 for finals, 40 steps, CFG 4). Render at least 2 seeds per edit and let Continuity QA pick.
- HiDream-O1-Image is approved for Hollis only. It fails his hoodie colour.
- **Video:** Wan 2.2 I2V A14B, from an approved keyframe.
- Qwen-Image-2512 makes backgrounds and props only, never a lead character.
- His LoRA is trained on the training set in §9.

**Wording change at this review:** "round ears with cream rims" becomes "short ears with rounded tips and cream rims", to match your pick and every sheet (proposal 3 of the v1.0 review proposals on JAY-6). After v1.0, any change to the block needs your approval and a version bump.
