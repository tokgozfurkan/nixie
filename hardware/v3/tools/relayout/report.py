import json,sys,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from collections import Counter
drc=json.load(open(sys.argv[1],encoding='utf-8')); d=json.load(open(sys.argv[2])); png=sys.argv[3]; x0,x1,y0,y1=map(float,sys.argv[4:8])
v=drc['violations']; un=drc['unconnected_items']
import os
ign={'lib_footprint_mismatch'}
ONLY=os.environ.get('ONLY','').split(',') if os.environ.get('ONLY') else None
print('DRC',dict(Counter((x['severity'][0],x['type']) for x in v if x['type'] not in ign)),'unconnected',len(un),'parity',len(drc.get('schematic_parity',[])))
for x in v:
    if x['type'] in ign or x['type'] in ('track_dangling','via_dangling'): continue
    if ONLY and x['type'] not in ONLY: continue
    print(' ',x['type'][:18],'|',x['description'][:60],'|',' / '.join(i['description'][:40]+'@%.2f,%.2f'%(i['pos']['x'],i['pos']['y']) for i in x['items']))
fig,ax=plt.subplots(figsize=(22,22*(y1-y0)/(x1-x0)+1))
for f in d['fps']:
    ax.add_patch(Rectangle((f[1],f[2]),f[3]-f[1],f[4]-f[2],fill=False,ec='green' if f[5]=='F' else 'orange',lw=0.7,ls='--'))
    ax.text((f[1]+f[3])/2,(f[2]+f[4])/2,f[0],fontsize=7,color='darkgreen' if f[5]=='F' else 'darkorange',ha='center',va='center',clip_on=True,alpha=0.8)
for t in d['tracks']:
    ax.plot([t[0],t[2]],[t[1],t[3]],color='red' if t[5]=='F.Cu' else 'blue',lw=t[4]*6,alpha=0.5,solid_capstyle='round')
for p in d['pads']:
    ax.add_patch(Rectangle((p[2]-p[4]/2,p[3]-p[5]/2),p[4],p[5],color='gray',alpha=0.45))
for vv in d['vias']: ax.plot(vv[0],vv[1],'ko',ms=3,mfc='none')
for x in un:
    a,b=x['items'][0]['pos'],x['items'][1]['pos']
    ax.plot([a['x'],b['x']],[a['y'],b['y']],color='magenta',lw=0.6)
ax.set_xlim(x0,x1);ax.set_ylim(y1,y0);ax.set_aspect('equal');ax.grid(True,lw=0.25)
import numpy as np;ax.set_xticks(np.arange(int(x0),int(x1)+1,2));ax.set_yticks(np.arange(int(y0),int(y1)+1,2));ax.tick_params(labelsize=7)
plt.savefig(png,dpi=90,bbox_inches='tight')
