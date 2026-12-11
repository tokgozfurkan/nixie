"""Generate a KiCad 10 schematic sheet from a component/netlist description.

Every pin is connected with a label at its endpoint (local or global), unused pins get
no-connect flags. Pins of two parts may also coincide (direct pin-to-pin connection).
"""
import math, os, re, uuid

SYMDIR = os.path.expandvars(r'%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\symbols')
PROJ_LIBS = {}


def _block(t, name):
    i = t.find(f'(symbol "{name}"')
    if i < 0:
        raise KeyError(name)
    d = 0
    for k in range(i, len(t)):
        if t[k] == '(':
            d += 1
        elif t[k] == ')':
            d -= 1
            if d == 0:
                return t[i:k + 1]


_cache = {}


def lib_symbol(lib_id):
    """Return (flattened symbol block text with top name 'Lib:Name', pins dict)."""
    if lib_id in _cache:
        return _cache[lib_id]
    lib, name = lib_id.split(':')
    path = PROJ_LIBS.get(lib) or os.path.join(SYMDIR, lib + '.kicad_sym')
    t = open(path, encoding='utf-8').read()
    b = _block(t, name)
    ext = re.search(r'\(extends "([^"]+)"\)', b)
    if ext:
        parent = ext.group(1)
        pb = _block(t, parent)
        # child properties override parent properties
        child_props = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', b))
        def repl(m):
            k = m.group(1)
            return f'(property "{k}" "{child_props[k]}"' if k in child_props else m.group(0)
        pb = re.sub(r'\(property "([^"]+)" "([^"]*)"', repl, pb)
        pb = pb.replace(f'(symbol "{parent}_', f'(symbol "{name}_')
        pb = pb.replace(f'(symbol "{parent}"', f'(symbol "{name}"', 1)
        b = pb
    b = b.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
    pins = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)[\s\S]*?\(number "([^"]*)"', b):
        x, y, a, num = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        pins.setdefault(num, (x, y, a))
    props = {}
    for m in re.finditer(r'\(property "([^"]+)" "([^"]*)"\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)([\s\S]*?)\n\t\t\)', b):
        props[m.group(1)] = (m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5)), '(hide yes)' in m.group(6))
    _cache[lib_id] = (b, pins, props)
    return _cache[lib_id]


def xform(X, Y, rot, x, y):
    r = math.radians(rot)
    xr = x * math.cos(r) - y * math.sin(r)
    yr = x * math.sin(r) + y * math.cos(r)
    return round(X + xr, 4), round(Y - yr, 4)


def U():
    return str(uuid.uuid4())


def eff(justify=None, hide=False):
    j = f'\n\t\t\t\t(justify {justify})' if justify else ''
    return f'(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){j}\n\t\t\t)'


class Sheet:
    def __init__(self, path, project, inst_path, paper='A3'):
        self.path, self.project, self.inst_path, self.paper = path, project, inst_path, paper
        old = open(path, encoding='utf-8').read()
        self.file_uuid = re.search(r'\(uuid "([^"]+)"\)', old).group(1)
        self.parts, self.labels, self.ncs, self.texts = [], [], [], []
        self.used_libs = []

    def add(self, lib_id, ref, x, y, value, footprint, nets, rot=0, fields=None, dnp=False, in_bom=True):
        """nets: {pin_number: net_name or None for no-connect or '~' for direct pin contact}"""
        b, pins, props = lib_symbol(lib_id)
        if lib_id not in self.used_libs:
            self.used_libs.append(lib_id)
        missing = set(pins) - set(nets)
        if missing:
            raise ValueError(f'{ref}: pins without net/NC: {sorted(missing)}')
        self.parts.append(dict(lib_id=lib_id, ref=ref, x=x, y=y, rot=rot, value=value, fp=footprint,
                               fields=fields or {}, dnp=dnp, in_bom=in_bom, props=props))
        for num, net in nets.items():
            if num not in pins:
                raise ValueError(f'{ref}: no pin {num}')
            px, py, a = pins[num]
            sx, sy = xform(x, y, rot, px, py)
            away = (a + 180 + rot) % 360
            if net is None:
                self.ncs.append((sx, sy))
            elif net == '~':
                pass
            else:
                self.labels.append((net, sx, sy, away))

    def text(self, s, x, y, size=2.0):
        self.texts.append((s, x, y, size))

    def render(self, global_nets):
        out = [f'(kicad_sch\n\t(version 20250610)\n\t(generator "konnect")\n\t(generator_version "10.0")\n\t(uuid "{self.file_uuid}")\n\t(paper "{self.paper}")\n\t(lib_symbols']
        for lid in self.used_libs:
            b = lib_symbol(lid)[0]
            out.append('\t\t' + b.replace('\n\t', '\n\t\t\t')[0:] if False else '\t\t' + re.sub(r'\n\t', '\n\t\t', b))
        out.append('\t)')
        for (s, x, y, size) in self.texts:
            out.append(f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)')
        for (sx, sy) in self.ncs:
            out.append(f'\t(no_connect\n\t\t(at {sx} {sy})\n\t\t(uuid "{U()}")\n\t)')
        seen = set()
        for (net, sx, sy, away) in self.labels:
            key = (net, sx, sy)
            if key in seen:
                continue
            seen.add(key)
            ang = int(away) % 360
            if net in global_nets:
                just = 'left' if ang in (0, 90) else 'right'
                out.append(f'\t(global_label "{net}"\n\t\t(shape passive)\n\t\t(at {sx} {sy} {ang})\n\t\t(fields_autoplaced yes)\n\t\t{eff(just)}\n\t\t(uuid "{U()}")\n\t)')
            else:
                just = 'left bottom' if ang in (0, 90) else 'right bottom'
                lab_ang = ang if ang in (0, 90) else (ang - 180) % 360
                out.append(f'\t(label "{net}"\n\t\t(at {sx} {sy} {lab_ang})\n\t\t(fields_autoplaced yes)\n\t\t{eff(just)}\n\t\t(uuid "{U()}")\n\t)')
        for p in self.parts:
            out.append(self._sym(p))
        out.append('\t(embedded_fonts no)\n)')
        open(self.path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')

    def _sym(self, p):
        x, y, rot = p['x'], p['y'], p['rot']
        props = dict(p['props'])
        vals = {'Reference': p['ref'], 'Value': p['value'], 'Footprint': p['fp']}
        lines = [f'\t(symbol\n\t\t(lib_id "{p["lib_id"]}")\n\t\t(at {x} {y} {rot})\n\t\t(unit 1)\n\t\t(in_bom {"yes" if p["in_bom"] else "no"})\n\t\t(on_board yes)\n\t\t(dnp {"yes" if p["dnp"] else "no"})\n\t\t(uuid "{U()}")']
        order = ['Reference', 'Value', 'Footprint', 'Datasheet', 'Description']
        allp = order + [k for k in props if k not in order and not k.startswith('ki_')]
        for k in allp:
            if k not in props:
                continue
            v, px, py, pr, hide = props[k]
            v = vals.get(k, v)
            sx, sy = xform(x, y, rot, px, py)
            ang = (pr + rot) % 180 if k in ('Reference', 'Value') else 0
            h = '\n\t\t\t(hide yes)' if (hide or k not in ('Reference', 'Value')) else ''
            lines.append(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {sx} {sy} {int(ang)}){h}\n\t\t\t{eff()}\n\t\t)')
        for k, v in p['fields'].items():
            lines.append(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x} {y} 0)\n\t\t\t(hide yes)\n\t\t\t{eff()}\n\t\t)')
        lines.append(f'\t\t(instances\n\t\t\t(project "{self.project}"\n\t\t\t\t(path "{self.inst_path}"\n\t\t\t\t\t(reference "{p["ref"]}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)')
        return '\n'.join(lines)
