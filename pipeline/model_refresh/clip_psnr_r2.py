"""JAY-83: per-frame PSNR between two seed-identical clips (e.g. Wan Q8 with vs without sage attention).
usage: python.exe -I clip_psnr_r2.py <a.mp4> <b.mp4>  -> prints mean / first / last / min PSNR (dB) as JSON."""
import json, sys
import av, numpy as np

def frames(p):
    with av.open(p) as c:
        return [f.to_ndarray(format='rgb24').astype(np.float64) for f in c.decode(video=0)]

a, b = frames(sys.argv[1]), frames(sys.argv[2])
n = min(len(a), len(b))
ps = []
for x, y in zip(a[:n], b[:n]):
    mse = np.mean((x - y) ** 2)
    ps.append(99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse))
print(json.dumps({'frames': n, 'frames_a': len(a), 'frames_b': len(b), 'mean_db': round(float(np.mean(ps)), 2),
                  'first_db': round(ps[0], 2), 'last_db': round(ps[-1], 2), 'min_db': round(float(np.min(ps)), 2)}))
