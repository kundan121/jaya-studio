r"""Summarise a gpuz_read.py log: min / mean / max per sensor, PerfCap share.
    D:\studio_media\envs\comfy\python.exe -I gpuz_summary.py <log.jsonl>
"""
import json, math, sys
from collections import Counter, defaultdict
vals, caps, info = defaultdict(list), Counter(), {}
for line in open(sys.argv[1], encoding='utf-8'):
    r = json.loads(line)
    if r['kind'] == 'info':
        info = r['data']; continue
    for k, v in r['s'].items():
        if k == 'PerfCap Reason':
            caps[int(v)] += 1
        elif isinstance(v, (int, float)) and not math.isnan(v):
            vals[k].append(v)
n = sum(caps.values())
print('card:', info.get('Subvendor'), info.get('CardName'), 'bus', info.get('Bus'), '|', info.get('BusInterface'), '| samples', n)
for k in ['GPU Clock [MHz]', 'GPU Temperature', 'Hot Spot', 'Memory Temperature', 'Fan 1 Speed (%) [%%]', 'Board Power Draw [W]',
          'MVDDC Power Draw [W]', 'GPU Chip Power Draw [W]', 'PCIe Slot Power [W]', '8-Pin #1 Power [W]', '8-Pin #2 Power [W]',
          '8-Pin #3 Power [W]', 'PCIe Slot Voltage [V]', '8-Pin #1 Voltage [V]', '8-Pin #2 Voltage [V]', 'GPU Load [%%]', 'PCIe RX [GB/s]']:
    for kk in [x for x in vals if x.startswith(k)]:
        v = vals[kk]
        print(f'{kk:32s} min {min(v):8.2f}  mean {sum(v)/len(v):8.2f}  max {max(v):8.2f}')
print('PerfCap reason share (GPU-Z bits: 1 power, 2 thermal, 4 reliability, 8 voltage-rel, 16 max-voltage, 32 util):',
      {k: f'{100*c/n:.0f}%' for k, c in caps.most_common()})
