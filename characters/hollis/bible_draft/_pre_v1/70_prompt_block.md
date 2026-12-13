## 7. Canonical prompt block (Hollis)

**Trigger word: `LEhollis`** ("Lease Enemies" + Hollis; a made-up token, so it does not collide with real words or names). Every training caption and every generation prompt for her starts with it. **Nobody re-describes her freehand.**

**Image prompt (keyframes), copy exactly:**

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

**Models.** Image keyframes and the video model are fixed by the model shoot-out in the character-model and QA task (old JAY-20, to be re-opened). The character LoRAs are trained on the training set listed in section 9. **Status of this block:** it has not been test-rendered yet. The model sheets were made with an edit instruction from your pick, not with this block. The shoot-out tests the block, and any wording change after v1.0 needs a version bump.
