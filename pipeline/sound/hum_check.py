"""JAY-78: originality check for Mosh's sneaking hum (M04, Bible section 6).
Compares the hum's interval pattern (semitones) and rhythm (duration ratios) with every run of 4 consecutive
notes in the music21 corpus (folk, hymn, classical; BSD-licensed package, used for comparison only), plus a
short hand list of famous motifs. Writes a JSON report.
usage: audio_tts\\python.exe -I hum_check.py <out.json>"""
import json, sys, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

# The hum: C3 - A2 - D#3 - B2 (130.8, 110.0, 155.6, 123.5 Hz), durations in beats at 150 bpm (total 1.6 s).
HUM_MIDI = [48, 45, 51, 47]
HUM_DUR = [0.5, 0.5, 1.0, 2.0]   # eighth, eighth, quarter, half (0.2+0.2+0.4+0.8 s)
HUM_INT = tuple(b - a for a, b in zip(HUM_MIDI, HUM_MIDI[1:]))          # (-3, +6, -4)
HUM_RAT = tuple(round(b / a, 2) for a, b in zip(HUM_DUR, HUM_DUR[1:]))  # (1.0, 2.0, 2.0)

# Famous short motifs (opening intervals in semitones) for a direct check.
FAMOUS = {
    'Beethoven 5 opening': (0, 0, -4), 'Twinkle/ABC opening': (0, 7, 0), 'Happy Birthday opening': (0, 2, -2),
    'Shark-film ostinato': (1, -1, 1), 'Wedding march (Wagner) opening': (5, 0, 0), 'Fur Elise opening': (-1, 1, -1),
    'Ode to Joy opening': (0, 1, 2), 'Westminster chimes': (-4, 2, -7), 'Sneaky chromatic panther-style': (1, 2, 1),
    'Close-encounters 5-tone': (2, -4, -12), 'NBC chimes': (9, -4, None), 'Mission-style 5/4 riff': (0, 3, 2),
    'Tritone siren': (6, -6, 6), 'Dies irae opening': (-1, 1, -3),
}


def windows(path):
    from music21 import converter, note
    out = []
    try:
        s = converter.parse(path)
    except Exception:
        return path, None
    scores = list(s.scores) if hasattr(s, 'scores') else [s]
    for sc in scores:
        parts = sc.parts if hasattr(sc, 'parts') and len(sc.parts) else [sc]
        for p in parts[:1]:  # melody / top part only
            ns = [n for n in p.recurse().notes if isinstance(n, note.Note)]
            for i in range(len(ns) - 3):
                w = ns[i:i + 4]
                ints = tuple(int(w[k + 1].pitch.midi - w[k].pitch.midi) for k in range(3))
                durs = [float(x.quarterLength) or 0.001 for x in w]
                rat = tuple(round(durs[k + 1] / durs[k], 2) for k in range(3))
                out.append((ints, rat, i == 0))
    return path, out


def main():
    from music21 import corpus
    paths = [str(p) for p in corpus.getPaths()]
    t0 = time.time()
    n_files = n_bad = n_win = 0
    exact_int = Counter(); exact_both = []; opening_int = []; near = Counter()
    with ProcessPoolExecutor(max_workers=12) as ex:
        for path, ws in ex.map(windows, paths, chunksize=8):
            n_files += 1
            if ws is None:
                n_bad += 1; continue
            for ints, rat, is_open in ws:
                n_win += 1
                if ints == HUM_INT:
                    exact_int[path] += 1
                    if rat == HUM_RAT:
                        exact_both.append(path)
                    if is_open:
                        opening_int.append(path)
                elif sum(abs(a - b) for a, b in zip(ints, HUM_INT)) <= 1:
                    near[ints] += 1
    famous_hits = [k for k, v in FAMOUS.items() if v == HUM_INT]
    rep = dict(hum_midi=HUM_MIDI, hum_durations_beats=HUM_DUR, intervals=HUM_INT, duration_ratios=HUM_RAT,
               corpus_files=n_files, unparsed=n_bad, four_note_windows=n_win,
               windows_same_intervals=sum(exact_int.values()), files_same_intervals=len(exact_int),
               share_same_intervals=sum(exact_int.values()) / max(n_win, 1),
               same_intervals_and_rhythm=len(exact_both), same_intervals_and_rhythm_files=sorted(set(exact_both))[:50],
               opening_same_intervals=sorted(set(opening_int))[:50],
               near_patterns_one_semitone_off=near.most_common(10), famous_motif_hits=famous_hits,
               seconds=round(time.time() - t0))
    json.dump(rep, open(sys.argv[1], 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if 'files' not in k or isinstance(v, int)}, indent=1))


if __name__ == '__main__':
    main()
