"""JAY-62: assemble the model-refresh document from the draft and section files (D:\\studio_media\\tmp). Writes jay62_model_refresh.md."""
T = 'D:/studio_media/tmp/'
d = open(T + 'jay62_model_refresh_draft.md', encoding='utf-8').read()
sec = lambda n: open(T + f'jay62_sec_{n}.md', encoding='utf-8').read().strip()
rep = {
 '**Qwen-Image-Edit-2511** (still the newest Apache editor) at fp8': '**Qwen-Image-Edit-2511** (still the newest Apache editor): **bf16** for final keyframes, fp8 for drafts',
 '__BF16_RESULT__': 'bf16 (text encoder on card 1) looks the same as fp8, scored slightly higher on identity, costs ~10% more time. Quality first → bf16 for finals.',
 '__I2V_PREC__': 'Use **fp16** weights (text encoder + VAE on card 1): same render time as fp8 (858 vs 842 s); no measurable QA difference on one seed, so quality-first picks full precision.',
 '__V3_REC__': '**Qwen-Edit two-character keyframe → Wan 2.2 I2V**; Bernini-R only as a fallback',
 '__V3_WHY__': 'Keeps both designs (identity 0.76 vs 0.71), 834 s vs 1931 s. Bernini-R loses Hollis\'s stripes and writes garbled text.',
 '__V4_REC__': '**Wan2.2-Animate-2** (bf16, native; Aug 2026) with the reference letterboxed to the output frame',
 '__V4_WHY__': 'Best palette (dE 3.6) and identity (0.79 / 0.92) of all video tests; 654 s.',
 '__INTERP__': '**RIFE 4.26** (native): x2 = 16→32 fps in 8 s; 4.25 gives the same result',
 '__FP16ROW__': '| One card, **fp16** weights, text encoder + VAE on card 1 | Wan 2.2 I2V fp16, same | 858 s | 23.1 / 6.3 GB | full precision, same speed as fp8 |',
 '__RESULTS__': sec('results'), '__ANIME__': sec('anime'), '__SURVEY__': sec('survey'),
 '__PROBLEMS__': sec('problems'), '__FILES__': sec('files'),
}
for k, v in rep.items():
    assert k in d, k
    d = d.replace(k, v)
assert '__' not in d.replace('jay62__*', ''), [l for l in d.splitlines() if '__' in l]
open(T + 'jay62_model_refresh.md', 'w', encoding='utf-8').write(d)
print(len(d), 'chars')
