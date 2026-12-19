import pcbnew, json, sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=lambda v:v/1e6
out={'tracks':[],'vias':[],'pads':[],'fps':[]}
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA':
        out['vias'].append([mm(t.GetPosition().x),mm(t.GetPosition().y),t.GetNetname()])
    else:
        s,e=t.GetStart(),t.GetEnd()
        out['tracks'].append([mm(s.x),mm(s.y),mm(e.x),mm(e.y),mm(t.GetWidth()),t.GetLayerName(),t.GetNetname(),t.GetClass()])
for f in b.GetFootprints():
    bb=f.GetBoundingBox(False,)
    out['fps'].append([f.GetReference(),mm(bb.GetLeft()),mm(bb.GetTop()),mm(bb.GetRight()),mm(bb.GetBottom()),'B' if f.IsFlipped() else 'F'])
    for p in f.Pads():
        out['pads'].append([f.GetReference(),p.GetNumber(),mm(p.GetPosition().x),mm(p.GetPosition().y),mm(p.GetBoundingBox().GetWidth()),mm(p.GetBoundingBox().GetHeight()),p.GetNetname()])
json.dump(out,open(sys.argv[2],'w'))
print(len(out['tracks']),len(out['vias']),len(out['pads']))
