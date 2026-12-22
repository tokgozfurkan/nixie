"""Small KiCad 10 schematic drawing library: parts, orthogonal wires, power symbols,
label stubs, automatic junctions, plus sanity checks for accidental connections."""
import math, re, os, uuid
from collections import Counter
import gensheet as g

U = g.U
POWER_LIB = {'+5V': 'power:+5V', 'GND': 'power:GND', '+200V': 'nixie_v3:+200V', 'PWR_FLAG': 'power:PWR_FLAG'}


class Counters:
    pwr = 0
    flg = 0


def R(v):
    return round(v, 3)


class AbsPt(tuple):
    pass


class Part:
    def __init__(self, ref, pins):
        self.ref, self.pins = ref, pins

    def p(self, n):
        return AbsPt(self.pins[n][:2])

    def d(self, n):
        return self.pins[n][2]


class Sheet:
    def __init__(self, path, project, inst_path, paper, file_uuid):
        self.path, self.project, self.inst_path, self.paper, self.file_uuid = path, project, inst_path, paper, file_uuid
        self.parts, self.wires, self.labels, self.ncs, self.texts = [], [], [], [], []
        self.used = []
        self.pin_points = []   # (x, y, ref, pin)
        self.ox = self.oy = 0.0
        self.keep = self._existing_uuids(path)

    @staticmethod
    def _existing_uuids(path):
        """Symbol UUIDs of the sheet being replaced, by reference, so the PCB stays linked."""
        if not os.path.exists(path):
            return {}
        keep = {}
        for blk in open(path, encoding='utf-8').read().split('\n\t(symbol\n')[1:]:
            lib = re.search(r'\(lib_id "([^"]+)"\)', blk)
            uid = re.search(r'^\t\t\(uuid "([^"]+)"\)', blk, re.M)
            ref = re.search(r'\(reference "([^"]+)"\)', blk)
            if lib and uid and ref and not ref.group(1).startswith('#'):
                keep[ref.group(1)] = (lib.group(1).split(':')[1], uid.group(1))
        return keep

    def offset(self, dx, dy):
        self.ox, self.oy = dx, dy

    def _o(self, pt):
        return pt if isinstance(pt, AbsPt) else (pt[0] + self.ox, pt[1] + self.oy)

    # ------------------------------------------------------------ placement
    def part(self, lib_id, ref, x, y, value='', fp='', rot=0, fields=None, dnp=False, in_bom=True, on_board=True, flip_fields=False):
        x, y = R(x + self.ox), R(y + self.oy)
        b, pins, props = g.lib_symbol(lib_id)
        if lib_id not in self.used:
            self.used.append(lib_id)
        out = {}
        for num, (px, py, a) in pins.items():
            sx, sy = g.xform(x, y, rot, px, py)
            out[num] = (R(sx), R(sy), int((a + 180 + rot) % 360))
            self.pin_points.append((R(sx), R(sy), ref, num))
        self.parts.append(dict(lib_id=lib_id, ref=ref, x=x, y=y, rot=rot, value=value, fp=fp, fields=fields or {},
                               dnp=dnp, in_bom=in_bom, on_board=on_board, props=props, flip=flip_fields))
        return Part(ref, out)

    def power(self, net, x, y, rot=0):
        return self._power(net, x + self.ox, y + self.oy, rot)

    def _power(self, net, x, y, rot=0):
        ox, oy = self.ox, self.oy
        self.ox = self.oy = 0.0
        try:
            return self._power_inner(net, x, y, rot)
        finally:
            self.ox, self.oy = ox, oy

    def _power_inner(self, net, x, y, rot=0):
        if net == 'PWR_FLAG':
            Counters.flg += 1
            ref = f'#FLG{Counters.flg:03d}'
        else:
            Counters.pwr += 1
            ref = f'#PWR{Counters.pwr:03d}'
        return self.part(POWER_LIB[net], ref, x, y, net, '', rot=rot, in_bom=False)

    # ------------------------------------------------------------ wiring
    def wire(self, *pts):
        pts = [self._o(p) for p in pts]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            x1, y1, x2, y2 = R(x1), R(y1), R(x2), R(y2)
            assert (x1 == x2) != (y1 == y2), f'non-orthogonal or zero wire {(x1, y1, x2, y2)}'
            self.wires.append((x1, y1, x2, y2))

    @staticmethod
    def _step(x, y, a, L):
        return R(x + L * math.cos(math.radians(a))), R(y - L * math.sin(math.radians(a)))

    def gnd(self, part, pin, L=2.54):
        x, y, a = part.pins[pin]
        if a == 270:
            self._power('GND', x, y)
        elif a in (0, 180):
            ex, ey = self._step(x, y, a, L)
            self.wire(AbsPt((x, y)), AbsPt((ex, ey)), AbsPt((ex, R(ey + 2.54))))
            self._power('GND', ex, R(ey + 2.54))
        else:
            ex, ey = self._step(x, y, a, L)
            self.wire(AbsPt((x, y)), AbsPt((ex, ey)))
            self._power('GND', ex, ey, rot=180)

    def vcc(self, part, pin, net='+5V', L=2.54):
        x, y, a = part.pins[pin]
        if a == 90:
            self._power(net, x, y)
        elif a in (0, 180):
            ex, ey = self._step(x, y, a, L)
            self.wire(AbsPt((x, y)), AbsPt((ex, ey)), AbsPt((ex, R(ey - 2.54))))
            self._power(net, ex, R(ey - 2.54))
        else:
            raise ValueError(f'{part.ref}.{pin}: supply pin points down')

    def lab(self, part, pin, name, glob=False, L=2.54):
        x, y, a = part.pins[pin]
        ex, ey = self._step(x, y, a, L)
        self.wire(AbsPt((x, y)), AbsPt((ex, ey)))
        self.labels.append((name, ex, ey, a, glob))

    def label(self, name, x, y, a, glob=False):
        self.labels.append((name, R(x + self.ox), R(y + self.oy), a, glob))

    def nc(self, part, *pins):
        for p in pins:
            self.ncs.append(part.p(p))

    def text(self, s, x, y, size=2.0):
        self.texts.append((s, R(x + self.ox), R(y + self.oy), size))

    # ------------------------------------------------------------ checks
    @staticmethod
    def _inside(seg, p):
        x1, y1, x2, y2 = seg
        x, y = p
        if x1 == x2 == x:
            return min(y1, y2) < y < max(y1, y2)
        if y1 == y2 == y:
            return min(x1, x2) < x < max(x1, x2)
        return False

    def junctions_and_check(self):
        ends = Counter()
        for x1, y1, x2, y2 in self.wires:
            ends[(x1, y1)] += 1
            ends[(x2, y2)] += 1
        pins = Counter((x, y) for x, y, _, _ in self.pin_points)
        problems, junctions = [], []
        for p in set(ends) | set(pins):
            interior = [s for s in self.wires if self._inside(s, p)]
            n = ends[p] + pins[p]
            if interior and n:
                problems.append(f'T on wire interior at {p} (ends={ends[p]}, pins={pins[p]})')
            if ends[p] and n >= 3:
                junctions.append(p)
        # collinear overlaps
        for i, a in enumerate(self.wires):
            for b in self.wires[i + 1:]:
                if a[0] == a[2] == b[0] == b[2]:
                    lo, hi = max(min(a[1], a[3]), min(b[1], b[3])), min(max(a[1], a[3]), max(b[1], b[3]))
                    if lo < hi:
                        problems.append(f'overlapping vertical wires {a} {b}')
                if a[1] == a[3] == b[1] == b[3]:
                    lo, hi = max(min(a[0], a[2]), min(b[0], b[2])), min(max(a[0], a[2]), max(b[0], b[2]))
                    if lo < hi:
                        problems.append(f'overlapping horizontal wires {a} {b}')
        # pins of different parts touching unintentionally are reported for review
        byp = {}
        for x, y, ref, pin in self.pin_points:
            byp.setdefault((x, y), []).append(f'{ref}.{pin}')
        touches = {p: v for p, v in byp.items() if len({s.split('.')[0] for s in v}) > 1}
        return junctions, problems, touches

    # ------------------------------------------------------------ fields
    VERT2 = {'Device:R', 'Device:C', 'Device:C_Polarized', 'Device:Polyfuse'}
    HORZ2 = {'Device:D', 'Device:D_Schottky', 'Device:D_TVS', 'Device:LED', 'Device:Crystal'}

    @classmethod
    def field_layout(cls, lib, rot, X, Y):
        """Reference/Value placement as (x, y, display_angle, justify); None = library default."""
        r = rot % 180
        if lib in cls.VERT2 and r == 0:
            return {'Reference': (X + 2.54, Y - 1.27, 0, 'left'), 'Value': (X + 2.54, Y + 1.27, 0, 'left')}
        if lib in cls.HORZ2 and r == 90:
            return {'Reference': (X + 7.62, Y - 1.27, 0, None), 'Value': (X + 7.62, Y + 1.27, 0, None)}
        if (lib in cls.VERT2 and r == 90) or (lib in cls.HORZ2 and r == 0):
            return {'Reference': (X, Y - 3.175, 0, None), 'Value': (X, Y + 3.175, 0, None)}
        if lib == 'nixie_v3:K155ID1' and rot == 0:
            return {'Reference': (X + 2.54, Y - 17.78, 0, 'left'), 'Value': (X + 2.54, Y + 15.24, 0, 'left')}
        if lib == 'Transistor_BJT:MMBTA92' and rot == 180:
            return {'Reference': (X - 10.16, Y - 6.35, 0, None), 'Value': (X - 10.16, Y - 3.81, 0, None)}
        if lib in ('Transistor_BJT:MMBTA42', 'Transistor_FET:Q_NMOS_GDS'):
            return {'Reference': (X + 6.35, Y - 1.27, 0, 'left'), 'Value': (X + 6.35, Y + 1.27, 0, 'left')}
        if lib == 'nixie_v3:IN-12A':
            return {'Reference': (X, Y - 17.78, 0, 'bottom'), 'Value': (X, Y + 17.78, 0, 'top')}
        if lib == 'nixie_v3:DA2032-AL':
            return {'Reference': (X, Y - 17.78, 0, 'bottom'), 'Value': (X, Y + 19.05, 0, 'top')}
        return None

    def _uuid(self, p):
        old = self.keep.get(p['ref'])
        return old[1] if old and old[0] == p['lib_id'].split(':')[1] else U()

    def _sym(self, p):
        x, y, rot = p['x'], p['y'], p['rot']
        props = dict(p['props'])
        vals = {'Reference': p['ref'], 'Value': p['value'], 'Footprint': p['fp']}
        lay = self.field_layout(p['lib_id'], rot, x, y) or {}
        if p.get('flip'):
            lay = {k: (2 * x - v[0], v[1], v[2], v[3]) for k, v in lay.items()}
        lines = [f'\t(symbol\n\t\t(lib_id "{p["lib_id"]}")\n\t\t(at {x} {y} {rot})\n\t\t(unit 1)\n\t\t(in_bom {"yes" if p["in_bom"] else "no"})\n\t\t(on_board {"yes" if p["on_board"] else "no"})\n\t\t(dnp {"yes" if p["dnp"] else "no"})\n\t\t(uuid "{self._uuid(p)}")']
        order = ['Reference', 'Value', 'Footprint', 'Datasheet', 'Description']
        for k in order + [k for k in props if k not in order and not k.startswith('ki_')]:
            if k not in props:
                continue
            v, px, py, pr, hide = props[k]
            v = vals.get(k, v)
            if k in lay:
                sx, sy, disp, just = lay[k]
                sx, sy, ang = R(sx), R(sy), (disp + rot) % 180   # KiCad stores field angles relative to the symbol
            else:
                sx, sy = g.xform(x, y, rot, px, py)
                ang, just = ((pr + rot) % 180 if k in ('Reference', 'Value') else 0), None
            h = '\n\t\t\t(hide yes)' if (hide or k not in ('Reference', 'Value')) else ''
            lines.append(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {sx} {sy} {int(ang)}){h}\n\t\t\t{g.eff(just)}\n\t\t)')
        for k, v in p['fields'].items():
            lines.append(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x} {y} 0)\n\t\t\t(hide yes)\n\t\t\t{g.eff()}\n\t\t)')
        lines.append(f'\t\t(instances\n\t\t\t(project "{self.project}"\n\t\t\t\t(path "{self.inst_path}"\n\t\t\t\t\t(reference "{p["ref"]}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)')
        return '\n'.join(lines)

    # ------------------------------------------------------------ output
    def render(self):
        junctions, problems, touches = self.junctions_and_check()
        out = [f'(kicad_sch\n\t(version 20250610)\n\t(generator "konnect")\n\t(generator_version "10.0")\n\t(uuid "{self.file_uuid}")\n\t(paper "{self.paper}")\n\t(lib_symbols']
        for lid in self.used:
            out.append('\t\t' + re.sub(r'\n\t', '\n\t\t', g.lib_symbol(lid)[0]))
        out.append('\t)')
        for (s, x, y, size) in self.texts:
            out.append(f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)')
        for (x, y) in junctions:
            out.append(f'\t(junction\n\t\t(at {x} {y})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)')
        for (x, y) in self.ncs:
            out.append(f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{U()}")\n\t)')
        for x1, y1, x2, y2 in self.wires:
            out.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {x1} {y1}) (xy {x2} {y2})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)')
        for (name, x, y, a, glob) in self.labels:
            a = int(a) % 360
            if glob:
                just = 'left' if a in (0, 90) else 'right'
                out.append(f'\t(global_label "{name}"\n\t\t(shape bidirectional)\n\t\t(at {x} {y} {a})\n\t\t(fields_autoplaced yes)\n\t\t{g.eff(just)}\n\t\t(uuid "{U()}")\n\t)')
            else:
                just = 'left bottom' if a in (0, 90) else 'right bottom'
                la = a if a in (0, 90) else (a - 180) % 360
                out.append(f'\t(label "{name}"\n\t\t(at {x} {y} {la})\n\t\t(fields_autoplaced yes)\n\t\t{g.eff(just)}\n\t\t(uuid "{U()}")\n\t)')
        for p in self.parts:
            out.append(self._sym(p))
        out.append('\t(embedded_fonts no)\n)')
        open(self.path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
        return junctions, problems, touches
