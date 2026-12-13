"""JAY-62: list Hugging Face models derived from given base models (finetune / adapter / merge), newest first, optionally
keeping only names or tags that match a keyword regex. usage: python.exe -I hf_children.py <regex> base1 [base2 ...]"""
import json, re, sys, urllib.parse, urllib.request
rx = re.compile(sys.argv[1], re.I)
for base in sys.argv[2:]:
    rows = {}
    for rel in ('finetune', 'adapter', 'merge', 'quantized'):
        for sort in ('createdAt', 'likes'):
            q = urllib.parse.urlencode({'filter': f'base_model:{rel}:{base}', 'sort': sort, 'direction': -1, 'limit': 300, 'full': 'true'})
            try:
                ms = json.load(urllib.request.urlopen(urllib.request.Request(f'https://huggingface.co/api/models?{q}', headers={'User-Agent': 'studio-model-survey/1.0'}), timeout=60))
            except Exception as e:
                print('ERR', base, rel, e); continue
            for m in ms:
                txt = m['id'] + ' ' + ' '.join(m.get('tags', []))
                if not rx.search(txt): continue
                lic = [t[8:] for t in m.get('tags', []) if t.startswith('license:')]
                rows[m['id']] = (m.get('createdAt', '')[:10], m.get('likes', 0), m.get('downloads', 0), ','.join(lic) or '-', rel, m['id'])
    print(f'== {base}: {len(rows)} matching')
    for r in sorted(rows.values(), reverse=True)[:25]:
        print(f'  {r[0]} {r[1]:>5} {r[2]:>8} {r[3]:<18} {r[4]:<9} {r[5]}')
