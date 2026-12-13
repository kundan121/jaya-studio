"""JAY-78: post-process and measure every take (voice, sfx, music) and build the derived assets:
- trims silence, 5 ms fades, peak-normalises to -3 dBFS, writes 48 kHz 24-bit WAV to <kind>_final/
- measures length, median/min/max f0 (pYIN) for vocal ids and checks them against the Bible section 6 ranges
- e05_cue: cuts exactly 64 beats (16 bars) from the detected beat grid and crossfades the overflow into the head = seamless loop
- M04 hum: splits each raw 4-syllable hum take, pitch-shifts each syllable to the composed note and fits the composed rhythm
Writes metrics.csv. usage: audio_tts\\python.exe -I postproc.py"""
import csv, glob, json, os
import numpy as np, soundfile as sf, librosa

ROOT = r'D:\studio_media\output\jay78'
SR = 48000
PEAK_DB = -3.0
# Bible section 6 targets: id -> (min s, max s, f0 lo Hz, f0 hi Hz) ; None = not pitched / not checked
TARGET = {
    'H01': (0.35, 0.5, None, None), 'H02': (0.2, 0.3, 190, 300), 'H03': (0.3, 0.45, None, None),
    'H04': (0.25, 0.4, None, None), 'H05': (0.8, 1.3, 300, 950), 'H06': (0.35, 0.5, None, None),
    'M01': (0.8, 1.6, 300, 650), 'M02': (0.4, 0.7, None, None), 'M03': (1.0, 2.5, None, None),
    'M04': (1.5, 1.7, 105, 165), 'M05': (0.35, 0.5, None, None),
}
HUM_MIDI = [48, 45, 51, 47]           # C3 A2 D#3 B2 (hum_check.py)
HUM_SEC = [0.2, 0.2, 0.4, 0.8]        # 150 bpm: eighth, eighth, quarter, half = 1.6 s


def load(p):
    y, sr = librosa.load(p, sr=SR, mono=True)
    return y


def finish(y, top_db=40):
    yt, _ = librosa.effects.trim(y, top_db=top_db, frame_length=1024, hop_length=128)
    if len(yt) < 64:
        yt = y
    f = min(int(0.005 * SR), len(yt) // 4)
    if f:
        yt = yt.copy(); yt[:f] *= np.linspace(0, 1, f); yt[-f:] *= np.linspace(1, 0, f)
    pk = np.max(np.abs(yt)) or 1.0
    return yt * (10 ** (PEAK_DB / 20) / pk)


def f0_stats(y):
    f0, vflag, _ = librosa.pyin(y, fmin=70, fmax=1200, sr=SR, frame_length=2048, hop_length=256)
    v = f0[vflag & ~np.isnan(f0)]
    if len(v) < 3:
        return None, None, None, 0.0
    return float(np.median(v)), float(np.percentile(v, 5)), float(np.percentile(v, 95)), float(len(v) / len(f0))


def check(bid, dur, med, lo, hi):
    t = TARGET.get(bid)
    if not t:
        return ''
    notes = []
    if not (t[0] * 0.85 <= dur <= t[1] * 1.15):
        notes.append(f'length {dur:.2f}s vs {t[0]}-{t[1]}s')
    if t[2] and med is not None and not (t[2] <= med <= t[3]):
        notes.append(f'median f0 {med:.0f}Hz vs {t[2]}-{t[3]}Hz')
    if t[2] and med is None:
        notes.append('no pitch found')
    return 'PASS' if not notes else 'CHECK: ' + '; '.join(notes)


def fit_window(y, sec):
    """strongest window of `sec` seconds (RMS, 10 ms hop), 15 ms fade in, 40 ms fade out, peak -3 dBFS."""
    n = int(sec * SR); hop = int(0.01 * SR)
    e = np.cumsum(np.concatenate([[0.0], y.astype(np.float64) ** 2]))
    starts = np.arange(0, max(1, len(y) - n), hop)
    best = int(starts[np.argmax(e[np.minimum(starts + n, len(y))] - e[starts])])
    w = y[best:best + n].copy()
    fi, fo = int(0.015 * SR), int(0.04 * SR)
    w[:fi] *= np.linspace(0, 1, fi); w[-fo:] *= np.linspace(1, 0, fo)
    return w * (10 ** (PEAK_DB / 20) / (np.max(np.abs(w)) or 1)), best / SR


def make_hum(raw):
    """raw hum take -> composed 4-note hum (pitch and rhythm fitted)."""
    y, _ = librosa.effects.trim(raw, top_db=35)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0]
    on = librosa.onset.onset_detect(y=y, sr=SR, hop_length=256, backtrack=True, units='samples')
    on = [o for o in on if o < len(y) - 0.05 * SR]
    if len(on) < 4:
        return None, f'{len(on)} syllables found'
    # keep the 4 strongest onsets in time order
    strength = [rms[min(o // 256, len(rms) - 1)] for o in on]
    on = sorted(np.array(on)[np.argsort(strength)[-4:]])
    bounds = list(on) + [len(y)]
    out = []
    for k in range(4):
        seg = y[bounds[k]:bounds[k + 1]]
        med, _, _, vr = f0_stats(seg)
        if med is None:
            return None, f'syllable {k+1} unpitched'
        shift = 12 * np.log2(librosa.midi_to_hz(HUM_MIDI[k]) / med)
        seg = librosa.effects.pitch_shift(seg, sr=SR, n_steps=float(shift), res_type='soxr_hq')
        rate = len(seg) / (HUM_SEC[k] * SR)
        seg = librosa.effects.time_stretch(seg, rate=rate)
        seg = librosa.util.fix_length(seg, size=int(HUM_SEC[k] * SR))
        f = int(0.012 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        out.append(seg)
    meas = []
    for k, seg in enumerate(out):
        m, _, _, _ = f0_stats(seg)
        meas.append(f'{m:.0f}' if m else '?')
    return np.concatenate(out), 'notes measured ' + '/'.join(meas) + ' Hz vs target 131/110/156/123'


def make_loop(y, bpm=120):
    tempo, beats = librosa.beat.beat_track(y=y, sr=SR, start_bpm=bpm, units='samples', tightness=200)
    if len(beats) < 66:
        return None, f'{len(beats)} beats', float(np.atleast_1d(tempo)[0])
    b0 = beats[1]; b1 = beats[65]           # 64 beats = 16 bars of 4/4
    L = b1 - b0; F = int(0.25 * SR)
    loop = y[b0:b1].copy()
    tail = y[b1:b1 + F]
    if len(tail) < F:
        return None, 'no overflow for crossfade', float(np.atleast_1d(tempo)[0])
    w = np.linspace(0, 1, F)
    loop[:F] = loop[:F] * w + tail * (1 - w)  # the seam end->start continues the real audio
    seam = float(np.abs(loop[-1] - loop[0]))
    return loop, f'{L/SR:.2f}s, seam jump {seam:.4f}', float(np.atleast_1d(tempo)[0])


def main():
    rows = []
    for kind in ('voice', 'sfx', 'music'):
        src = os.path.join(ROOT, kind); dst = os.path.join(ROOT, kind + '_final')
        os.makedirs(dst, exist_ok=True)
        for p in sorted(glob.glob(os.path.join(src, '*.wav')) + glob.glob(os.path.join(src, '*.flac'))):
            name = os.path.splitext(os.path.basename(p))[0]
            meta = json.load(open(os.path.splitext(p)[0] + '.json'))
            y = load(p)
            bid = name[:3] if name[:1] in 'HM' and name[1:3].isdigit() else ''
            extra = ''
            if name.startswith('M04_hum_raw'):
                hum, why = make_hum(y)
                extra = 'hum fit: ' + why
                if hum is None:
                    rows.append(dict(take=name, kind=kind, id='M04', seed=meta['seed'], seconds='', f0_median='', f0_p5='',
                                     f0_p95='', voiced='', check='CHECK: ' + why, out='', notes=extra)); continue
                y = hum; name = name.replace('M04_hum_raw', 'M04_hum'); bid = 'M04'
                yo = hum * (10 ** (PEAK_DB / 20) / (np.max(np.abs(hum)) or 1))
            elif name.startswith('e05_cue'):
                loop, why, tempo = make_loop(y)
                extra = f'tempo {tempo:.1f} bpm; loop {why}'
                yo = finish(y, top_db=60) if loop is None else loop * (10 ** (PEAK_DB / 20) / (np.max(np.abs(loop)) or 1))
                if loop is not None:
                    name = name.replace('e05_cue', 'e05_cue_loop')
            elif kind == 'music':
                yo = finish(y, top_db=50)
            else:
                yo = finish(y)
                t = TARGET.get(bid)
                if t and len(yo) / SR > t[1] * 1.15:   # too long for the Bible: keep the strongest window of max length
                    yo, at = fit_window(yo, t[1])
                    extra = f'cut to the strongest {t[1]} s window at {at:.2f} s of the {len(y)/SR:.2f} s raw take'
            med = lo = hi = None; vr = ''
            if bid in TARGET and TARGET[bid][2]:
                med, lo, hi, vr = f0_stats(yo)
            dur = len(yo) / SR
            out = os.path.join(dst, name + '.wav')
            sf.write(out, yo, SR, subtype='PCM_24')
            rows.append(dict(take=name, kind=kind, id=bid, seed=meta['seed'], seconds=round(dur, 3),
                             f0_median=round(med) if med else '', f0_p5=round(lo) if lo else '', f0_p95=round(hi) if hi else '',
                             voiced=round(vr, 2) if vr != '' else '', check=check(bid, dur, med, lo, hi),
                             out=out, notes=extra))
            print(rows[-1], flush=True)
    with open(os.path.join(ROOT, 'metrics.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('POSTPROC DONE', len(rows), flush=True)


if __name__ == '__main__':
    main()
