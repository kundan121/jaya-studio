# Character LoRAs (JAY-9)

Owner decisions on JAY-9:
- **Card 7df1577a (7 Dec 2026):** musubi-tuner; Qwen-Image-2512 and Wan 2.2 LoRAs; BiRefNet cut-outs.
- **Card c2377ca9:** delete four unused models to make room for the Qwen-Image-2512 bf16 base.
- **Card 5c370399:** how the Wan video data is made (pending at the time of writing).

Training uses the 41 frozen v1.0 views per lead (`characters\<lead>\training_manifest.json`), with the trigger
words and caption format from Bible §7. Large files live under `D:\studio_media` only.

| Step | Script | Environment |
|---|---|---|
| 1. Empty backgrounds (12 original adult settings; Qwen-Image-2512 fp8, approved for backgrounds) | `gen_backgrounds.py` | comfy (ComfyUI on port 8190) |
| 2. Cut out each view with BiRefNet and place it on 2 backgrounds. The character's pixels and framing are unchanged; full-body views get a contact shadow. Sitting and lying get no composites (they need a chair or floor). | `composite.py` | musubi |
| 3. Matte check: at most 400 solid character pixels may be cut away (tested: a cut-off ear is always caught, a floor shadow is not counted). Feet are checked by eye on the contact sheet. | `composite.py`, `test_matte.py`, `contact_sheet.py` | musubi |
| 4. Continuity QA on every composite (check 1 palette, check 3 CLIP ≥ 0.80, v1.0 profiles). A composite is kept only if it does no worse than its original. | `qa_composites.py` | comfy |
| 4b. Result (8 Dec 2026): Hollis kept 62 of 76 composites (103 training images), Mosh 77 of 78 (118). Most drops are Hollis full-body poses and hands on busy backgrounds (CLIP 0.70–0.799); Hollis turn_front got no composites (the matte lost her tail). | | |
| 5a. Qwen-Image tokenizer in the HF cache (`D:\studio_media\tmp\hf`). Offline, transformers 5.17 silently builds an EMPTY tokenizer if the files or `refs/main` are missing; text-encoder caching then crashes with "cannot reshape tensor of 0 elements". `train_qwen.py` runs `check_tokenizer.py` first. | `dl_qwen_tokenizer.py`, `check_tokenizer.py` | musubi |
| 5. Qwen-Image-2512 LoRA per lead: cache latents and text-encoder outputs, wait for the verified bf16 base, train (fp8_base + fp8_scaled, 20 blocks swapped, rank 16, lr 5e-5, 16 epochs, a checkpoint every 2 epochs, seed 640101). | `train_qwen.py`, `start_qwen_training.ps1` | musubi |
| 6. Pick the checkpoint with Continuity QA on test renders | to do | |
| 7. Wan training clips (card 5c370399 = clips_qa): one small in-character motion per view from the first QA-kept composite (plain original where none passed; see the card on JAY-9), lineup settings (fp16, 20 steps, cfg 3.5, shift 8), 81 frames at 16 fps, keyframe aspect at about 832x480, seeds from 650101. One process per card server (8188/8189, `--shard 0/2` and `1/2`). | `gen_wan_clips.py` | comfy |
| 8. Every 8th clip frame cut out with BiRefNet onto plain grey (character pixels unchanged), so run_qa.py can crop it | `clip_qa_frames.py` | musubi |
| 9. Full Continuity QA (run_qa.py, checks 1–6); a clip is kept only if the shot verdict is PASS → `wan_dataset\` | `qa_wan_clips.py` | comfy |
| 10. Wan 2.2 I2V A14B LoRA per lead (both experts): official T5 + Wan2.1_VAE.pth + umt5 tokenizer (`dl_wan_support.py`, sha256 checked); tokenizer check, latents (--i2v), T5 outputs, then train (fp8_base + fp8_scaled, 30 blocks swapped, rank 16, lr 1e-4, shift 5, boundary 900, 10 epochs, seed 660101; 3 × 33-frame segments per clip) | `train_wan.py` | musubi |

**If another job takes a training card:** two jobs that each need a full 3090 make each other crawl. Stop only our own training (never another agent's job) and restart it with `relaunch_qwen_when_free.ps1 -Lead <lead> -Gpu <n> -WaitPid <their pid>`; it waits until the card has been free for 2 minutes.

- **Software:** musubi-tuner v0.3.6 (commit f8a1b037) in `D:\studio_media\tools\musubi-tuner`, with its own environment in `D:\studio_media\envs\musubi` (package list: `D:\studio_media\envs\musubi_freeze_20261208.txt`). BiRefNet rev e2bf8e44 is in `D:\studio_media\models\birefnet`; its code was read before the first run. Both are in `licence_register.csv`.
- **Outputs:** `D:\studio_media\lora\<lead>\` holds `dataset` (all), `dataset_qa` (kept), `mattes`, `composite_manifest.json`, `qa_composites.json` and `qwen2512\` (run.json, train.log, checkpoints).
- **Base model download:** `dl_qwen2512_bf16.py` (huggingface_hub). If it stalls, `resume_qwen2512_bf16.py <partial file>` appends the missing bytes with an HTTP Range request, then checks the published sha256. huggingface_hub 1.x does not resume across processes.
- **Wan 2.2 I2V:** training on still images teaches the image-to-video model almost nothing, because the start frame is the target. The video LoRAs need clips of the leads moving (card 5c370399).

## Round-2 change (owner card 93d43a15, 8 Dec 2026)
- **Image LoRA base is now Qwen-Image-Edit-2511** (keyframe model for every lead; Qwen-Image-2512 does backgrounds only). Script: `train_qwen_edit.py`. Each QA-kept image is a target paired with the lead's v1.0 `turn_front__plain` + `turn_34__plain` as control images (production set-up), control_resolution 1024, seed 670101; output `D:\studio_media\lora\<lead>\edit2511\`. Needs the Qwen-Image-Edit `processor/` config in the HF cache (`dl_qwen_edit_processor.py`); the caching step runs online because offline loading of that processor fails. Speed on 9 Dec: 43 s/step (card 0), 75 s/step (card 1, PCIe x8 and thermal slowdown).
- The Qwen-Image-2512 checkpoints for Mosh (epochs 2 and 4) are kept but are not used in production.
- **Video LoRA:** the owner chose to try the LTX-2 trainer in WSL `studio-sp` with FSDP over both cards (install card 9c9f206f). LTX licence: LTX output must not train other models, so LTX-made clips are for the LTX LoRA only. The Wan steps 7-10 above are on hold.
