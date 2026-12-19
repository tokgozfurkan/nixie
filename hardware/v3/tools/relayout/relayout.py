# relayout.py base spec.json out.kicad_pcb : rip up below the tube row, place, route, outline, pour
import pcbnew, json, sys, math
base, specf, out = sys.argv[1:4]
b = pcbnew.LoadBoard(base); S = json.load(open(specf)); M = 1e6
V = lambda x, y: pcbnew.VECTOR2I(int(round(x * M)), int(round(y * M)))
L = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
YCUT = S.get('ycut', 126.4)
# 1. rip-up: every non-cathode track/via, and cathode ones reaching below YCUT
KEEP = set()
for k in S.get('keep', []):
    x0, y0, x1, y1 = k['rect']; dx, dy = k['d']; excl = set(S.get('keep_excl', []))
    for t in b.GetTracks():
        n = t.GetNetname().split('/')[-1].replace('Net-(', '').replace(')', '')
        FLYN = {'Q1-D','Q1-G','Q1-S','U2-VC','U2-FBX','U2-SS','U2-RT','U2-SENSE','C6-Pad1','C24-Pad2','R41-Pad2','R7-Pad2','HV_SHDN','D2-A','HV_RAW','GND','+5V'}
        if n not in FLYN: continue
        if t.GetClass() == 'PCB_VIA': pts = [t.GetPosition()]
        else: pts = [t.GetStart(), t.GetEnd()]
        if all(x0 <= p.x / M <= x1 and y0 <= p.y / M <= y1 for p in pts):
            t.Move(V(dx, dy))
            ys2 = [t.GetPosition().y / M] if t.GetClass() == 'PCB_VIA' else [t.GetStart().y / M, t.GetEnd().y / M]
            if max(ys2) < S['outline'][3] - 0.55 and min(ys2) > 137.3: KEEP.add(t.m_Uuid.AsString())
DEL = S.get('delete', [])
DELV = S.get('delete_vias', [])
def _isdel(t):
    if t.GetClass() == 'PCB_VIA':
        return any(t.GetNetname().split('/')[-1] == dn and abs(t.GetPosition().x / M - x) < 0.05 and abs(t.GetPosition().y / M - y) < 0.05 for dn, x, y in DELV)
    n = t.GetNetname().split('/')[-1]
    s = (t.GetStart().x / M, t.GetStart().y / M); e = (t.GetEnd().x / M, t.GetEnd().y / M)
    nr = lambda p, q: abs(p[0] - q[0]) < 0.08 and abs(p[1] - q[1]) < 0.08
    for dn, x1, y1, x2, y2 in DEL:
        if n == dn and ((nr(s, (x1, y1)) and nr(e, (x2, y2))) or (nr(s, (x2, y2)) and nr(e, (x1, y1)))): return True
    return False
RM = []
for t in b.GetTracks():
    if _isdel(t): RM.append(t); continue
    if t.m_Uuid.AsString() in KEEP: continue
    n = t.GetNetname()
    if t.GetClass() == 'PCB_VIA': ys = [t.GetPosition().y / M]
    else: ys = [t.GetStart().y / M, t.GetEnd().y / M]
    if not n.startswith('/Signal/K') or max(ys) > YCUT: RM.append(t)
for t in RM: b.Remove(t)
print("ripped",flush=True)
for ref in S.get('remove_fp', []):
    for f in [f for f in b.GetFootprints() if f.GetReference() == ref]: b.Remove(f)
# 2a. footprint swaps (same symbol, new library footprint): keep fields, path, nets
import os
FPLIB = os.path.join(os.environ['LOCALAPPDATA'], 'Programs/KiCad/10.0/share/kicad/footprints')
for ref, fpid in S.get('swapfp', {}).items():
    old = [f for f in b.GetFootprints() if f.GetReference() == ref][0]
    if old.GetFPIDAsString() == fpid: continue
    lib, name = fpid.split(':')
    new = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + '.pretty'), name)
    new.SetFPID(pcbnew.LIB_ID(lib, name)); new.SetReference(ref); new.SetValue(old.GetValue())
    new.SetPath(old.GetPath()); new.SetSheetname(old.GetSheetname()); new.SetSheetfile(old.GetSheetfile())
    new.SetAttributes(old.GetAttributes())
    for fld in old.GetFields():
        if fld.IsReference() or fld.IsValue() or fld.GetName() == "Footprint": continue
        nf = new.GetField(fld.GetName())
        if nf is None:
            nf = pcbnew.PCB_FIELD(new, new.GetNextFieldOrdinal(), fld.GetName()); new.Add(nf)
        nf.SetText(fld.GetText()); nf.SetVisible(False)
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    for p in new.Pads(): p.SetNet(nets[p.GetNumber()])
    new.SetPosition(old.GetPosition()); b.Remove(old); b.Add(new)
# 2. placement
fps = {f.GetReference(): f for f in b.GetFootprints()}
for ref, p in S['place'].items():
    f = fps[ref]; side = p[3] if len(p) > 3 else 'F'
    if (side == 'B') != f.IsFlipped(): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(p[2]); f.SetPosition(V(p[0], p[1]))
for ref, num, nn in S.get('setnet', []):
    for p in fps[ref].Pads():
        if p.GetNumber() == num: p.SetNet(b.FindNet(nn))
print("placed",flush=True)
# 3. outline + zones
W0, W1, H0, H1 = S['outline']
for g in list(b.GetDrawings()):
    if g.GetLayerName() == 'Edge.Cuts': RM.append(g)
RM2 = [g for g in RM if g.GetClass() == 'PCB_SHAPE']
for g in RM2: b.Remove(g)
pts = [(W0, H0), (W1, H0), (W1, H1), (W0, H1)]
for a, c in zip(pts, pts[1:] + pts[:1]):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(int(0.05 * M)); b.Add(s)
for z in b.Zones():
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(V(x, y))
# drop board silkscreen lines below the tube row (HV outline is redrawn from the spec)
for g in list(b.GetDrawings()):
    if g.GetLayerName() == 'F.Silkscreen' and g.GetClass() == 'PCB_SHAPE' and max(g.GetStart().y, g.GetEnd().y) / M > YCUT - 0.5:
        RM.append(g)
for g in list(b.GetDrawings()):
    if g.GetClass() == 'PCB_TEXT' and g.GetPosition().y / M > YCUT - 0.5: RM.append(g)
RM3 = [g for g in RM if g.GetClass() in ('PCB_SHAPE', 'PCB_TEXT') and g not in RM2]
for g in RM3: b.Remove(g)
for x0, y0, x1, y1 in S.get('silk', []):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1))
    s.SetLayer(pcbnew.F_SilkS); s.SetWidth(int(0.15 * M)); b.Add(s)
for txt, x, y, sz in S.get('texts', []):
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetPosition(V(x, y)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(V(sz, sz)); t.SetTextThickness(int(sz * 0.15 * M)); b.Add(t)
print("outlined",flush=True)
# 4. routes: [net, layer, width, [[x,y],...]] ; vias: [net, x, y, size, drill]
def net(n):
    ni = b.FindNet(n)
    if ni is None: raise SystemExit('no net ' + n)
    return ni
for r in S.get('routes', []):
    n, lay, w, P = r
    for a, c in zip(P, P[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(int(w * M)); t.SetLayer(L[lay])
        t.SetNet(net(n)); b.Add(t)
for n, x, y, sz, dr in S.get('vias', []):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(int(sz * M)); v.SetDrill(int(dr * M)); v.SetNet(net(n)); b.Add(v)
if S.get('fill', True): pcbnew.ZONE_FILLER(b).Fill(b.Zones())
else:
    for z in b.Zones(): z.UnFill()
b.Save(out)
# pad dump for planning
pd = {}
for f in b.GetFootprints():
    pd[f.GetReference()] = [[p.GetNumber(), round(p.GetPosition().x / M, 4), round(p.GetPosition().y / M, 4), p.GetNetname()] for p in f.Pads()]
json.dump(pd, open(out + '.pads.json', 'w'))
print('ok', out)
