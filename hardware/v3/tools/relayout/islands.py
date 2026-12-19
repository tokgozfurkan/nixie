import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); M = 1e6
b.BuildConnectivity(); con = b.GetConnectivity()
gvias = [(t.GetPosition().x / M, t.GetPosition().y / M) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND']
gth = [(p.GetPosition().x / M, p.GetPosition().y / M) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == 'GND' and p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,)]
for z in b.Zones():
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(lay): continue
        polys = z.GetFilledPolysList(lay)
        for i in range(polys.OutlineCount()):
            o = polys.Outline(i); bb = o.BBox(); area = abs(o.Area()) / M / M
            x0, y0, x1, y1 = bb.GetX() / M, bb.GetY() / M, bb.GetRight() / M, bb.GetBottom() / M
            n = sum(1 for (x, y) in gvias + gth if polys.Contains(pcbnew.VECTOR2I(int(x * M), int(y * M))) and o.PointInside(pcbnew.VECTOR2I(int(x * M), int(y * M))))
            if n == 0 or area < 30: print(z.GetZoneName(), pcbnew.LayerName(lay), i, 'area %.1f' % area, 'bbox (%.1f,%.1f)-(%.1f,%.1f)' % (x0, y0, x1, y1), 'vias/th', n)
for t in b.GetTracks():
    pass
