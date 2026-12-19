import json,sys,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
d=json.load(open(sys.argv[1])); x0,x1,y0,y1=map(float,sys.argv[3:7])
fig,ax=plt.subplots(figsize=(14,14*(y1-y0)/(x1-x0)+1))
ins=lambda x,y:x0<=x<=x1 and y0<=y<=y1
for f in d['fps']:
    ax.add_patch(Rectangle((f[1],f[2]),f[3]-f[1],f[4]-f[2],fill=False,ec='green' if f[5]=='F' else 'orange',lw=0.6,ls='--'))
    cx=(f[1]+f[3])/2
    if ins(cx,f[2]): ax.text(cx,f[2],f[0],fontsize=8,color='darkgreen' if f[5]=='F' else 'darkorange',ha='center',clip_on=True)
for t in d['tracks']:
    ax.plot([t[0],t[2]],[t[1],t[3]],color='red' if t[5]=='F.Cu' else 'blue',lw=t[4]*12,alpha=0.45,solid_capstyle='round')
    mx,my=(t[0]+t[2])/2,(t[1]+t[3])/2
    if ins(mx,my) and ((t[0]-t[2])**2+(t[1]-t[3])**2)>2: ax.text(mx,my,t[6].split('/')[-1].replace('Net-(','').replace(')',''),fontsize=6,color='darkred' if t[5]=='F.Cu' else 'navy',clip_on=True)
for p in d['pads']:
    ax.add_patch(Rectangle((p[2]-p[4]/2,p[3]-p[5]/2),p[4],p[5],color='gray',alpha=0.5))
    if ins(p[2],p[3]): ax.text(p[2],p[3],p[6].split('/')[-1][:10],fontsize=6,ha='center',clip_on=True)
for v in d['vias']:
    ax.plot(v[0],v[1],'ko',ms=5,mfc='none')
    if ins(*v[:2]): ax.text(v[0]+0.3,v[1]-0.3,v[2].split('/')[-1][:8],fontsize=6,clip_on=True)
ax.set_xlim(x0,x1);ax.set_ylim(y1,y0);ax.set_aspect('equal');ax.grid(True,lw=0.3)
import numpy as np;ax.set_xticks(np.arange(int(x0),int(x1)+1,1));ax.set_yticks(np.arange(int(y0),int(y1)+1,1));ax.tick_params(labelsize=6)
plt.savefig(sys.argv[2],dpi=100,bbox_inches='tight')
