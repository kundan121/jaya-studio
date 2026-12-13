"""JAY-62 helper: print tool-result / agent texts from this session's transcript that contain all given words
(to recover the survey tables written earlier). usage: python.exe -I dig_transcript.py <out.md> word1 [word2 ...]"""
import json, sys
T = r'C:\Users\Admin\.claude\projects\D--youtube-channel\221c4e10-d4d7-45c2-9685-9d7039cc2d84.jsonl'
out, words = sys.argv[1], sys.argv[2:]
seen = set(); parts = []


def texts(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from texts(v)
    elif isinstance(o, list):
        for v in o: yield from texts(v)


for line in open(T, encoding='utf-8'):
    try: o = json.loads(line)
    except Exception: continue
    for t in texts(o):
        if len(t) > 800 and all(w in t for w in words) and t[:200] not in seen:
            seen.add(t[:200]); parts.append(t)
open(out, 'w', encoding='utf-8').write('\n\n=========\n\n'.join(parts))
print(len(parts), 'blocks', sum(map(len, parts)), 'chars')
