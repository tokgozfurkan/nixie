import json,sys
d=json.load(open(sys.argv[1])); x0,y0,x1,y1=map(float,sys.argv[2:6]); nets=sys.argv[6].split(',') if len(sys.argv)>6 else None
inb=lambda x,y:x0<=x<=x1 and y0<=y<=y1
sn=lambda n:n.split('/')[-1].replace('Net-(','').replace(')','')
for t in sorted(d['tracks'],key=lambda t:(t[6],t[5])):
    if (inb(t[0],t[1]) or inb(t[2],t[3])) and (not nets or sn(t[6]) in nets):
        print('T %-8s %s w%.2f (%.2f,%.2f)-(%.2f,%.2f)'%(sn(t[6])[:8],t[5][0],t[4],*t[:4]))
for v in d['vias']:
    if inb(v[0],v[1]) and (not nets or sn(v[2]) in nets): print('V %-8s (%.2f,%.2f)'%(sn(v[2])[:8],v[0],v[1]))
