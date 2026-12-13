"""JAY-62: search Hugging Face for recent text-to-image models matching keywords (official HF API, no login).
Prints id, created/lastModified, likes, downloads, licence tag, base_model tags. Sorted by creation date (newest first).
usage: python.exe -I hf_search.py <out.json> kw1 [kw2 ...] [--since 2026-03-01] [--min-likes 5]"""
import argparse, json, urllib.parse, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('kw', nargs='+')
ap.add_argument('--since', default='2026-03-01'); ap.add_argument('--min-likes', type=int, default=5); ap.add_argument('--any-pipeline', action='store_true'); a = ap.parse_args()
seen = {}
for kw in a.kw:
    for sort in ('createdAt', 'likes', 'downloads'):
        p = {'search': kw, 'sort': sort, 'direction': -1, 'limit': 200, 'full': 'true'}
        if not a.any_pipeline: p['pipeline_tag'] = 'text-to-image'
        q = urllib.parse.urlencode(p)
        req = urllib.request.Request(f'https://huggingface.co/api/models?{q}', headers={'User-Agent': 'studio-model-survey/1.0'})
        for m in json.load(urllib.request.urlopen(req, timeout=60)):
            if (m.get('createdAt') or '') < a.since or m.get('likes', 0) < a.min_likes: continue
            tags = m.get('tags', [])
            seen[m['id']] = {'id': m['id'], 'created': m.get('createdAt', '')[:10], 'modified': m.get('lastModified', '')[:10],
                             'likes': m.get('likes'), 'downloads': m.get('downloads'),
                             'license': [t[8:] for t in tags if t.startswith('license:')],
                             'base': [t[11:] for t in tags if t.startswith('base_model:') and ':' not in t[11:]],
                             'base_rel': [t for t in tags if t.startswith('base_model:') and t.count(':') >= 2][:3]}
rows = sorted(seen.values(), key=lambda r: r['created'], reverse=True)
json.dump(rows, open(a.out, 'w', encoding='utf-8'), indent=1)
for r in rows:
    print(f"{r['created']} {r['likes']:>5} {r['downloads'] or 0:>8} {','.join(r['license']) or '-':<28} {r['id']:<55} {','.join(r['base'])[:70]}")
