import json, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = json.load(open(sys.argv[1])); x0, x1, y0, y1 = map(float, sys.argv[3:7])
fig, ax = plt.subplots(figsize=(16, 16 * (y1 - y0) / (x1 - x0) + 1))
for lay, i, pts in d['polys']:
    c = 'red' if lay.startswith('F') else 'blue'; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    ax.fill(xs, ys, color=c, alpha=0.12); ax.plot(xs + xs[:1], ys + ys[:1], color=c, lw=0.4)
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    if x0 < cx < x1 and y0 < cy < y1: ax.text(cx, cy, '%s%d' % (lay[0], i), fontsize=8, color=c)
for x, y, n in d['vias']: ax.plot(x, y, 'o', ms=4, color='green' if n == 'GND' else 'gray', mfc='none')
for x, y, r in d['gpads']: ax.plot(x, y, 's', ms=3, color='green')
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
import numpy as np; ax.set_xticks(np.arange(int(x0), int(x1) + 1, 2)); ax.tick_params(labelsize=7)
plt.savefig(sys.argv[2], dpi=80, bbox_inches='tight')
