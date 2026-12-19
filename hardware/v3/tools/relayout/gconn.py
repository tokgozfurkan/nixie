import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); M = 1e6
isl = []   # (layer, polyset, idx)
for z in b.Zones():
    if z.GetNetname() != 'GND': continue
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(lay): continue
        P = z.GetFilledPolysList(lay)
        for i in range(P.OutlineCount()): isl.append((lay, P, i))
par = list(range(len(isl) + 5000))
def f(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def u(a, b_): par[f(a)] = f(b_)
def hits(pt, lay):
    out = []
    for k, (l, P, i) in enumerate(isl):
        if l == lay and P.Outline(i).PointInside(pt) and not any(P.Hole(i, h).PointInside(pt) for h in range(P.HoleCount(i))): out.append(k)
    return out
nid = len(isl); objs = []
for t in b.GetTracks():
    if t.GetNetname() != 'GND': continue
    if t.GetClass() == 'PCB_VIA':
        ks = hits(t.GetPosition(), pcbnew.F_Cu) + hits(t.GetPosition(), pcbnew.B_Cu)
        for k in ks: u(nid, k)
        objs.append((nid, 'via', t.GetPosition())); nid += 1
for f_ in b.GetFootprints():
    for p in f_.Pads():
        if p.GetNetname() != 'GND': continue
        lays = [pcbnew.F_Cu, pcbnew.B_Cu] if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else [p.GetLayer() if p.IsOnLayer(pcbnew.F_Cu) is False else pcbnew.F_Cu]
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH: lays = [pcbnew.F_Cu] if p.IsOnLayer(pcbnew.F_Cu) else [pcbnew.B_Cu]
        for l in lays:
            for k in hits(p.GetPosition(), l): u(nid, k)
        objs.append((nid, f_.GetReference() + '.' + p.GetNumber(), p.GetPosition())); nid += 1
# tracks: join objects whose endpoints coincide (pads/vias) - approximate via endpoint-in-island
for t in b.GetTracks():
    if t.GetNetname() != 'GND' or t.GetClass() == 'PCB_VIA': continue
    a = hits(t.GetStart(), t.GetLayer()); c = hits(t.GetEnd(), t.GetLayer())
    for k in a[1:] + c: u(a[0] if a else c[0], k)
comp = {}
for k in range(len(isl)): comp.setdefault(f(k), []).append(k)
big = max(comp.values(), key=len)
for r, ks in comp.items():
    if ks is big: continue
    for k in ks:
        l, P, i = isl[k]; bb = P.Outline(i).BBox()
        print('cluster', r, pcbnew.LayerName(l), i, '(%.1f,%.1f)-(%.1f,%.1f)' % (bb.GetX() / M, bb.GetY() / M, bb.GetRight() / M, bb.GetBottom() / M))
print(len(comp), 'clusters;', len(big), 'islands in the main one of', len(isl))
