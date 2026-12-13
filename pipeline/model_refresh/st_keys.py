"""Print the first keys, dtypes and count of a safetensors file (header only). usage: st_keys.py file [n]"""
import json, struct, sys
p = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
with open(p, 'rb') as f:
    h = json.loads(f.read(struct.unpack('<Q', f.read(8))[0]))
meta = h.pop('__metadata__', None)
ks = sorted(h)
print(len(ks), 'tensors; metadata keys:', list(meta or {})[:10])
for k in ks[:n]: print(k, h[k]['dtype'], h[k]['shape'])
print('...'); [print(k, h[k]['dtype'], h[k]['shape']) for k in ks[-4:]]
