import pcbnew, os, sys, xml.etree.ElementTree as ET
V2 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FP = os.path.expandvars(r'%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\footprints')
libs = {'nixie_v2': os.path.join(V2, 'nixie_v2.pretty')}
r = ET.parse(os.path.join(V2, 'v2.xml')).getroot()
board = pcbnew.NewBoard(os.path.join(V2, 'nixie-v2.kicad_pcb'))
netmap = {}
pinnet = {}
for n in r.find('nets'):
    name = n.get('name')
    for nd in n.findall('node'):
        pinnet[(nd.get('ref'), nd.get('pin'))] = name
for name in sorted(set(pinnet.values())):
    ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); netmap[name] = ni
x0, y0, col = 20, 20, 0
placed = 0
for c in r.find('components'):
    ref = c.get('ref'); fpid = c.findtext('footprint') or ''
    if not fpid: continue
    lib, name = fpid.split(':')
    path = libs.get(lib) or os.path.join(FP, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        print('MISSING FOOTPRINT', ref, fpid); continue
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(c.findtext('value') or '')
    sp = c.find('sheetpath').get('tstamps'); su = c.findtext('tstamps')
    fp.SetPath(pcbnew.KIID_PATH(sp.rstrip('/') + '/' + su))
    fp.SetSheetname(c.find('sheetpath').get('names')); fp.SetSheetfile('')
    fields = {f.get('name'): (f.text or '') for f in c.iter('field')}
    fp.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText(c.findtext('description') or '')
    ds = c.findtext('datasheet') or ''
    fp.GetField(pcbnew.FIELD_T_DATASHEET).SetText('' if ds == '~' else ds)
    for k, v in fields.items():
        if k in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description'):
            continue
        fp.SetField(k, v)
        fld = fp.GetField(k)
        if fld is not None:
            fld.SetVisible(False)
    props = {p.get('name'): p.get('value') for p in c.findall('property')}
    if 'dnp' in props: fp.SetDNP(True)
    fp.SetExcludedFromBOM('exclude_from_bom' in props)
    for pad in fp.Pads():
        net = pinnet.get((ref, pad.GetNumber()))
        if net: pad.SetNet(netmap[net])
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + (placed % 15) * 12), pcbnew.FromMM(y0 + (placed // 15) * 12)))
    board.Add(fp); placed += 1
board.Save(os.path.join(V2, 'nixie-v2.kicad_pcb'))
print('footprints added:', placed, 'nets:', len(netmap))
