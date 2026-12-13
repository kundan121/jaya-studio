"""JAY-78: build the proposed Character Bible v1.1 voice-recipe document from e05_picks.json + take JSONs + asset_register.
usage: comfy\\python.exe -I make_recipe_doc.py <out.md>"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, 'e05_picks.json'), encoding='utf-8'))['picks']
REG = {r['asset_id']: r for r in csv.DictReader(open(r'D:\youtube_channel\asset_register.csv', encoding='utf-8-sig'))}
ROOT = r'D:\studio_media\output\jay78'
M = json.load(open(os.path.join(ROOT, 'metrics.csv').replace('metrics.csv', 'hum_check.json')))


def meta(p):
    raw = p['take'].replace('M04_hum_', 'M04_hum_raw_').replace('e05_cue_loop', 'e05_cue')
    ext = '.flac' if p['kind'] == 'music' else '.wav'
    return json.load(open(os.path.join(ROOT, p['kind'], raw + '.json')))


NAMES = {'H01': 'Label-maker zzzip-click', 'H02': 'Tight "hm!"', 'H03': 'Sharp intake hiss', 'H04': 'Teacup clink',
         'H05': 'Full yowl', 'H06': 'Tail-flick swish ×2', 'M01': 'Chittering giggle', 'M02': 'Big crunch',
         'M03': 'The rummage', 'M04': 'Sneaking hum', 'M05': 'Squeaky gulp'}
L = []
a = L.append
a('# Proposed Character Bible v1.1: voice recipe and sound library (Hollis and Mosh)\n')
a('**Status: proposal, not applied.** Both Bibles v1.0 §6 say the voice recipe "does not exist yet" and that the sound task adds it as v1.1, '
  'approved like any other change. The Bibles on JAY-6 are unchanged. If you approve, the Art Director (Bible owner) adds this as §6.1 '
  'with a v1.1 changelog row; nothing else in the Bibles changes (design, palette, proportions, prompt blocks and the v1.0 design text all stay).\n')
a('The takes below are the ones you accepted on card 4d6b516b (8 Dec 2026). Each is in `asset_register.csv` (state *selected*) with its sha256.\n')
a('## Shared settings\n')
a('- **Designed voices:** Qwen3-TTS-12Hz-1.7B-VoiceDesign (Apache-2.0, Hugging Face rev 5ecdb673), bf16, SDPA attention, `qwen-tts` 0.1.1, '
  'language English; sampling do_sample, temperature 0.9, top_p 1.0, top_k 50, repetition_penalty 1.05, max_new_tokens 240; '
  'seed set with torch.manual_seed before each call. **No reference audio** (voice design from text only), so no real person can be cloned.')
a('- **Voice-design text:** the v1.0 §6 text, word for word, followed by the per-sound delivery note below.')
a('- **Prop and Foley sounds:** MOSS-SoundEffect v2.0 (Apache-2.0, rev 517659da; code OpenMOSS/MOSS-TTS 6d24d68), bf16, 100 steps, '
  'cfg 4.0, sigma_shift 5.0, duration suffix on, negative prompt "music, melody, singing, speech, words, talking, background noise, hum, low quality, distorted, clipping".')
a('- **Post-processing (all):** trim at −40 dB, 5 ms fades, peak −3 dBFS, 48 kHz 24-bit WAV; a take longer than the Bible length is cut to its '
  'strongest window of that length (15 ms fade in, 40 ms out). Scripts: `pipeline\\sound\\` (voice_gen.py, sfx_gen.py, postproc.py).')
a('- **Speaker-similarity check (§6 rule):** not yet automated; today\'s check is length and pitch against §6. I will propose a small '
  'speaker-embedding model separately (licence check first) rather than add it here.\n')
for lead, pref in (('Hollis', 'H'), ('Mosh', 'M')):
    a(f'## {lead}\n')
    a('| ID | Sound | Model | Seed | Text / prompt and delivery note | Post | Length | sha256 (selected file) |')
    a('|---|---|---|---|---|---|---|---|')
    for k in sorted(x for x in P if x[:1] == pref and x[1:3].isdigit()):
        p = P[k]; m = meta(p)
        reg = REG[f"sound:{p['kind']}:{p['take']}"]
        if p['kind'] == 'voice':
            model = 'Qwen3-TTS VoiceDesign'
            txt = f"text `{m['text']}`; note: {m['delivery_note']}"
        else:
            model = 'MOSS-SoundEffect v2.0'
            txt = f"prompt: {m['prompt']} ({m['seconds']} s requested)"
        post = 'standard'
        if 'cut to the strongest' in reg['notes']:
            post = 'strongest ' + reg['notes'].split('cut to the strongest ')[1].split(' of the')[0]
        if k == 'M04':
            post = 'split into 4 syllables, each tuned and timed to C3–A2–D♯3–B2 (eighth, eighth, quarter, half at 150 bpm)'
        a(f"| {k} | {NAMES[k]} | {model} | {m['seed']} | {txt.replace('|', '/')} | {post} | {p['seconds']} s | `{reg['sha256'][:16]}…` |")
    a('')
a('## Mosh\'s hum tune (M04), for the Bible\n')
a(f'C3 – A2 – D♯3 – B2 (130.8, 110.0, 155.6, 123.5 Hz), eighth, eighth, quarter, half at 150 bpm = 1.6 s; intervals −3, +6, −4. '
  f'Originality check: 0 matches of the interval pattern in {M["four_note_windows"]:,} four-note windows of {M["corpus_files"]} music21 corpus files, '
  'and no match in the famous-motif list (`hum_check.py`, report `hum_check.json`).\n')
a('## Music motifs (§6 "Music motif"), for the Bible\n')
for item in ('hollis_motif', 'mosh_motif'):
    p = P[item]; m = meta(p)
    reg = REG[f"sound:music:{p['take']}"]
    a(f"- **{item.split('_')[0].title()}:** ACE-Step 1.5 XL SFT (MIT), seed {m['seed']}, {m['bpm']} bpm, {m['keyscale']}, {m['seconds']} s, "
      f"50 steps, cfg 7, euler/simple, shift 3; LM cfg 2.0, temperature 0.85, top_p 0.9; tags: \"{m['tags']}\". "
      f"File `{p['take']}` sha256 `{reg['sha256'][:16]}…`. Edit default chosen by rule ({p['basis'].split('(')[1].split(')')[0]}); swap any time.")
open(sys.argv[1], 'w', encoding='utf-8').write('\n'.join(L))
print('written', len('\n'.join(L)))
