## 7. Canonical prompt block (Mosh)

**Trigger word: `LEmosh`** ("Lease Enemies" + Mosh; a made-up token, so it does not collide with real words or names). Every training caption and every generation prompt for him starts with it. **Nobody re-describes him freehand.**

**Image prompt (keyframes), copy exactly:**

```
LEmosh, an anthropomorphic raccoon man, 27, round and chunky with a big belly and a low centre of gravity, warm-grey fur, a symmetrical black bandit mask outlined in cream, round ears with cream rims, a big bushy tail with three dark brown-black rings and a dark tip cap, wearing an oversized plain muted-mustard hoodie with the hood down, drawstrings, a front pocket and sleeves pushed up to the forearms, no trousers, bare dark-brown paw feet, painterly 2D feature-animation style, soft lighting
```

**Fixed negative prompt:**

```
logos, text, letters, print or pattern on the hoodie, trousers, shoes, jewellery, slim body, pink hands, pink feet, extra eyes, one-sided marks, torn ear, neon yellow, saturated yellow, oversaturated, 3D render, photo, blurry
```

**Video prompt rule.** Video shots start from an approved keyframe (image to video, or first frame plus last frame). The video prompt gives the trigger word and the motion only (for example "LEmosh tiptoes past the couch, humming"). It never re-describes his look.

**Training caption format.** `LEmosh, <view or expression or pose>, <background>`. Example: `LEmosh, front view, standing, plain grey background`. All captions use the same wording for the same thing.

**Colour words and hex codes.** The prompt uses colour words only, and says "muted" mustard: left alone, the model drifts to a neon yellow in about a quarter of views, which the Story Bible (§4.6) forbids as a "made for kids" signal. Hex codes are for the palette check, and for the colour-normalisation step when a good image has drifted.

**Models.** Image keyframes and the video model are fixed by the JAY-20 shoot-out. The character LoRAs are trained on the training set listed in section 9. **Status of this block:** it has not been test-rendered yet. The model sheets were made with an edit instruction, not with this block. JAY-20 tests the block in its shoot-out, and any wording change after v1.0 needs a version bump.
