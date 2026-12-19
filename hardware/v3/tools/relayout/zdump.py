import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); M = 1e6; out = {'polys': [], 'vias': [], 'gpads': []}
for z in b.Zones():
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(lay): continue
        P = z.GetFilledPolysList(lay)
        for i in range(P.OutlineCount()):
            o = P.Outline(i); out['polys'].append([pcbnew.LayerName(lay), i, [[o.CPoint(k).x / M, o.CPoint(k).y / M] for k in range(o.PointCount())]])
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA': out['vias'].append([t.GetPosition().x / M, t.GetPosition().y / M, t.GetNetname()])
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == 'GND': out['gpads'].append([p.GetPosition().x / M, p.GetPosition().y / M, f.GetReference()])
json.dump(out, open(sys.argv[2], 'w'))
