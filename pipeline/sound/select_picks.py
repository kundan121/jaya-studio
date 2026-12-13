"""JAY-78 -> JAY-81: the owner accepted the recommended takes (card 4d6b516b, 8 Dec 2026).
Writes pipeline/sound/e05_picks.json (what the E05 edit uses) and marks those rows state=selected in asset_register.csv.
Music had no single recommended take on the sheet, so the edit defaults are chosen here by a stated rule and flagged.
usage: comfy\\python.exe -I select_picks.py"""
import csv, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sound_doc as d

REG = r'D:\youtube_channel\asset_register.csv'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'e05_picks.json')
CARD = 'owner accepted the recommended takes on JAY-78 card 4d6b516b (2026-12-08)'
# Sound ids with both a TTS and a MOSS group: the recommendation stated on the sheet.
SOURCE = {'H03': 'sfx', 'H05': 'voice', 'M01': 'voice', 'M05': 'sfx'}
# Music edit defaults (no single take was recommended on the sheet): rule stated per item.
MUSIC = {
    'hollis_motif': ('hollis_motif_s7803', 'only take that uses the full 12 s phrase'),
    'mosh_motif': ('mosh_motif_s7814', 'longest phrase (10.8 s)'),
    'e05_cue_loop': ('e05_cue_loop_s7822', 'cleanest loop seam (0.0009)'),
    'stinger_clash': ('stinger_clash_s7832', 'tightest hit (1.3 s)'),
    'stinger_pop': ('stinger_pop_s7843', 'tightest hit (1.1 s)'),
    'stinger_wah': ('stinger_wah_s7852', 'shortest single "wah" (2.8 s)'),
}

rows = {r['take'] + '|' + r['kind']: r for r in d.rows}
picks = {}
for group, takes in d.picks().items():
    best = takes[0]
    if best['kind'] == 'music':
        continue
    bid = best['id']
    if bid in SOURCE and best['kind'] != SOURCE[bid]:
        continue
    key = bid if bid else group.split(' (')[0]
    picks[key] = dict(take=best['take'], kind=best['kind'], path=best['out'], seconds=float(best['seconds']),
                      basis='recommended take on the sound sheet; ' + CARD)
for item, (take, why) in MUSIC.items():
    r = rows[take + '|music']
    picks[item] = dict(take=take, kind='music', path=r['out'], seconds=float(r['seconds']),
                       basis=f'edit default chosen by rule ({why}); the sheet listed all music takes, the owner can swap any')
json.dump(dict(task='JAY-78', for_task='JAY-81', made='2026-12-08', picks=picks), open(OUT, 'w', encoding='utf-8'), indent=1)

wanted = {f"sound:{p['kind']}:{p['take']}": p for p in picks.values()}
lines = list(csv.DictReader(open(REG, encoding='utf-8-sig')))
fields = next(csv.reader(open(REG, encoding='utf-8-sig')))
n = 0
for r in lines:
    if r['asset_id'] in wanted and r['state'] != 'selected':
        r['state'] = 'selected'
        r['notes'] += f" | Selected for E05 on 2026-12-08: {wanted[r['asset_id']]['basis']}."
        n += 1
tmp = REG + '.tmp'
with open(tmp, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(lines)
os.replace(tmp, REG)
print(len(picks), 'picks;', n, 'register rows set to selected; missing:', [k for k in wanted if k not in {r['asset_id'] for r in lines}])
