"""JAY-78: pick a recommended take per sound id, build the attachment spec and the `sound` document (markdown).
usage: comfy\\python.exe -I make_sound_doc.py spec   -> writes ROOT/attach_spec.json (recommended takes + the zip)
       comfy\\python.exe -I make_sound_doc.py doc <links.json>  -> writes ROOT/sound.md"""
import csv, json, os, sys, zipfile

ROOT = r'D:\studio_media\output\jay78'
rows = list(csv.DictReader(open(os.path.join(ROOT, 'metrics.csv'), encoding='utf-8')))
rows = [r for r in rows if r['out']]
TARGET = {  # Bible section 6, for the sheet
    'H01': ('Label-maker zzzip-click', '0.35–0.5 s', 'prop'), 'H02': ('Tight closed-mouth "hm!"', '0.2–0.3 s', '230→280 Hz'),
    'H03': ('Sharp intake hiss', '0.3–0.45 s', 'noise 3–7 kHz'), 'H04': ('Teacup-on-saucer clink', '0.25–0.4 s', '2–4 kHz ring'),
    'H05': ('Full yowl (max once per Short)', '0.8–1.3 s', '350→900→450 Hz, peak ≤ −3 dBFS'),
    'H06': ('Tail-flick swish ×2', '0.12 s each, 0.25 s apart', 'cloth whoosh'),
    'M01': ('Chittering giggle', '0.8–1.6 s', '7–10 pulses/s, 350–600 Hz'), 'M02': ('Big crunch', '0.4–0.7 s', 'prop'),
    'M03': ('The rummage', '1–2.5 s', 'prop'), 'M04': ('Sneaking hum (original 4-note tune)', '≈1.6 s', '110–160 Hz'),
    'M05': ('Squeaky gulp (adult)', '0.35–0.5 s', 'throat crack, not a squeak'),
}


def group(r):
    t = r['take']
    return t.rsplit('_s', 1)[0] + (' (' + r['kind'] + ')' if r['id'] else '')


CENTER = {'H02': 255, 'H05': 600, 'M01': 475}
HUM = [131, 110, 156, 123]


def score(r):
    s = 0 if r['check'].startswith('PASS') or not r['check'] else 1
    d = 0.0
    if r['id'] in CENTER and r['f0_median']:
        d = abs(float(r['f0_median']) - CENTER[r['id']])
    if r['id'] == 'M04' and 'measured' in r['notes']:
        got = r['notes'].split('measured ')[1].split(' Hz')[0].split('/')
        d = sum(abs(float(g) - t) if g != '?' else 50 for g, t in zip(got, HUM))
    if 'cut to the strongest' in r['notes']:
        d += 1   # prefer a take that fits without cutting
    return (s, d, r['take'])


def picks():
    g = {}
    for r in rows:
        g.setdefault(group(r), []).append(r)
    return {k: sorted(v, key=score) for k, v in sorted(g.items())}


def spec():
    out = []
    for k, v in picks().items():
        best = v[0]
        out.append(dict(key=best['take'], path=best['out'], title=f'Sound: {best["take"]}', summary=f'JAY-78 recommended take for {k}'))
    # music: attach every take (few, owner chooses by ear)
    for r in rows:
        if r['kind'] == 'music' and r['take'] not in [o['key'] for o in out]:
            out.append(dict(key=r['take'], path=r['out'], title=f'Music: {r["take"]}', summary='JAY-78 music take'))
    # every take as lossless FLAC, packed into zips under the 10 MB attachment limit
    import soundfile as sf
    fl = os.path.join(ROOT, 'flac'); os.makedirs(fl, exist_ok=True)
    parts, cur, size = [], [], 0
    for r in sorted(rows, key=lambda r: (r['kind'], r['take'])):
        d = os.path.join(fl, r['kind'], r['take'] + '.flac'); os.makedirs(os.path.dirname(d), exist_ok=True)
        y, sr = sf.read(r['out']); sf.write(d, y, sr, subtype='PCM_24')
        s = os.path.getsize(d)
        if cur and size + s > 9_000_000:
            parts.append(cur); cur, size = [], 0
        cur.append(d); size += s
    parts.append(cur)
    for i, files in enumerate(parts, 1):
        z = os.path.join(ROOT, f'jay78_takes_part{i}of{len(parts)}.zip')
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as f:
            for d in files:
                f.write(d, os.path.relpath(d, fl))
            if i == 1:
                f.write(os.path.join(ROOT, 'metrics.csv'), 'metrics.csv')
                f.write(os.path.join(ROOT, 'hum_check.json'), 'hum_check.json')
        first, last = os.path.basename(files[0])[:-5], os.path.basename(files[-1])[:-5]
        out.append(dict(key=f'zip{i}', path=z, title=f'Sound: all takes, part {i} of {len(parts)} (FLAC zip)',
                        summary=f'{len(files)} takes, {first} … {last}'))
    json.dump(out, open(os.path.join(ROOT, 'attach_spec.json'), 'w', encoding='utf-8'), indent=1)
    print(len(out), 'attachments')


def link(links, take):
    return f'[{take}]({links[take]})' if take in links else take


def doc(links):
    P = picks()
    hum = json.load(open(os.path.join(ROOT, 'hum_check.json')))
    L = []
    a = L.append
    a('# Sound: E05 pilot sound library, music and effects (JAY-78)\n')
    a('Status: **candidates for your listening review**. Nothing here is final until you pick. Nothing is published.\n')
    zips = sorted(k for k in links if k.startswith('zip'))
    a(f'Every take (all seeds, lossless FLAC, plus metrics.csv and hum_check.json), in parts under the 10 MB limit: '
      + ', '.join(link(links, k) for k in zips) + '. Recommended takes are attached one by one and linked below. '
      'Every take is 48 kHz 24-bit, trimmed and peak-normalised to −3 dBFS; '
      'raw takes, seeds and full settings are beside them in `D:\\studio_media\\output\\jay78\\` and in `asset_register.csv`.\n')
    a('## How to use this sheet\n')
    a('For each row, play the recommended take; if you prefer another seed, name it in a comment (for example "H05: s7703"). '
      'The "Bible check" column is an automatic measurement (length and pitch against Character Bible §6), not a judgement of quality.\n')
    for section, pref in (('Hollis: non-verbal sounds', 'H'), ('Mosh: non-verbal sounds', 'M')):
        a(f'## {section}\n')
        a('| ID | Sound (Bible §6) | Target | Recommended take | Length | Median pitch | Bible check | Other seeds |')
        a('|---|---|---|---|---|---|---|---|')
        for k, v in P.items():
            if not (k[:1] == pref and k[1:3].isdigit()):
                continue
            b = v[0]; bid = k[:3]
            t = TARGET.get(bid, ('', '', ''))
            others = ', '.join(x['take'].rsplit('_', 1)[-1] for x in v[1:])
            src = 'Qwen3-TTS' if '(voice)' in k else 'MOSS-SFX'
            a(f'| {bid} | {t[0]} ({src}) | {t[1]}; {t[2]} | {link(links, b["take"])} | {b["seconds"]} s | '
              f'{(b["f0_median"] + " Hz") if b["f0_median"] else "–"} | {b["check"] or "n/a"} | {others} |')
        a('')
    a('**Read with care:** Qwen3-TTS was asked for non-verbal sounds only, but long TTS takes (the gulp, chitter and yowl ran 2–13 s) were cut to their '
      'strongest window of the Bible length, and I cannot rule out that a cut contains a word-like syllable. Channel A has no dialogue, so if you hear '
      'anything like a word, reject that take. For M05 I recommend the MOSS-SoundEffect takes over the TTS ones for this reason.\n')
    a('## Mosh\'s sneaking hum (M04): the tune and the originality check\n')
    a('- **Tune (composed for the studio):** C3 – A2 – D♯3 – B2 (130.8, 110.0, 155.6, 123.5 Hz), rhythm eighth, eighth, quarter, half at 150 bpm = 1.6 s. '
      'Intervals −3, +6 (a sly tritone leap), −4 semitones.')
    a(f'- **Check:** every run of 4 consecutive notes in the music21 corpus ({hum["corpus_files"]} files of folk, hymn and classical melodies; '
      f'{hum["four_note_windows"]:,} windows) and a hand list of famous motifs. Same interval pattern: **{hum["windows_same_intervals"]}** windows; '
      f'same intervals and rhythm: **{hum["same_intervals_and_rhythm"]}**; famous-motif hits: **{len(hum["famous_motif_hits"])}**. '
      'Closest near-misses are one semitone off (for example −3, +5, −4) and are common building blocks, not tunes.')
    a('- **Limit:** a corpus check cannot prove a tune is unknown everywhere. Please also trust your ear: if it reminds you of anything, say so and I will write a new one.')
    a('- **Voice:** a designed Mosh hum (Qwen3-TTS, Bible design text), split into its 4 syllables and each tuned and timed to the notes above.\n')
    a('## Music (ACE-Step 1.5 XL SFT)\n')
    a('| Item | Takes | Notes |')
    a('|---|---|---|')
    mus = {}
    for r in rows:
        if r['kind'] == 'music':
            mus.setdefault(r['take'].rsplit('_s', 1)[0], []).append(r)
    for k, v in sorted(mus.items()):
        a(f'| {k} | ' + ', '.join(link(links, x['take']) for x in v) + ' | ' + '; '.join(x['notes'] for x in v if x['notes'])[:400] + ' |')
    a('\nThe E05 cue takes were cut to exactly 16 bars on the detected beat grid with a 0.25 s crossfade of the overflow into the head, so they loop without a click. '
      'Stingers (clash, pop, tuba "wah") are separate so the edit can place them on the exact frames of shots 1/18, 2 and 14.\n')
    a('## E05 effects (MOSS-SoundEffect v2.0)\n')
    a('| Effect | Recommended take | Length | Other seeds |')
    a('|---|---|---|---|')
    for k, v in P.items():
        if k.startswith('e05_') and v[0]['kind'] == 'sfx':
            a(f'| {k[4:]} | {link(links, v[0]["take"])} | {v[0]["seconds"]} s | ' + ', '.join(x['take'].rsplit('_', 1)[-1] for x in v[1:]) + ' |')
    a('')
    a('## Proposed Character Bible v1.1 voice recipe (not applied: needs your approval)\n')
    a('Both Bibles say the recipe "does not exist yet" and that this task adds it as v1.1. Proposal for each lead, once you have picked the takes:')
    a('- **Model:** Qwen3-TTS-12Hz-1.7B-VoiceDesign (Apache-2.0, rev 5ecdb673), bf16, SDPA attention, `qwen-tts` 0.1.1.')
    a('- **Voice-design text:** the v1.0 text, unchanged, plus a one-line delivery note per sound id (in each take\'s JSON).')
    a('- **Sampling:** do_sample, temperature 0.9, top_p 1.0, top_k 50, repetition_penalty 1.05; the seed of the take you pick per sound id.')
    a('- **No reference audio** is ever given (voice design only), so no real person can be cloned.')
    a('- **Post:** trim at −40 dB, 5 ms fades, peak −3 dBFS, 48 kHz 24-bit.')
    a('- **Speaker-similarity check (Bible §6 rule):** the measurement here is length and pitch only. A proper speaker-embedding check needs one more '
      'small model; I will propose it with the v1.1 card rather than add it unasked.\n')
    a('## Logs and registers\n')
    a('- Models: `licence_register.csv` rows added 8 Dec 2026 before first use; weight sha256 in `model_checksums.csv`.')
    a('- Every take: `asset_register.csv` (`sound:*` rows, state candidate, sha256, seed, settings JSON path, raw-take sha256).')
    a('- Scripts: `pipeline\\sound\\` (music_gen.py, voice_gen.py, sfx_gen.py, postproc.py, hum_check.py, register_assets.py).')
    open(os.path.join(ROOT, 'sound.md'), 'w', encoding='utf-8').write('\n'.join(L))
    print('doc written', len('\n'.join(L)))


if __name__ == '__main__':
    if sys.argv[1] == 'spec':
        spec()
    else:
        doc(json.load(open(sys.argv[2], encoding='utf-8')))
