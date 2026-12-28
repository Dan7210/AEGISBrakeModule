"""Generate AEGIS.kicad_sym and MotorcycleBLC.kicad_sch from design.py."""
import re, sys, uuid, json, os
sys.path.insert(0, os.path.dirname(__file__))
from design import P, CAT, SYM, PWR_FLAGS, BLOCKS, NOTES
from sexp import find_top_symbol

KLIB = os.environ.get('KICAD_DIR', 'C:/Program Files/KiCad/10.0') + '/share/kicad/symbols/'
OUT = sys.argv[1]            # project dir
ROOT_UUID = '448285e7-4557-4437-9513-b07247908c2d'
PROJECT = 'MotorcycleBLC'
U = lambda: str(uuid.uuid4())
G = 2.54

# ------------------------------------------------------------ custom IC symbols
# name: (ref prefix, half-width, left pins, right pins, bottom pins, top pins, description)
# pin = (number, name, type)  -- pins sharing a name on the same side are stacked at one point
CUSTOM = {
 'LM74502': ('U', 7.62, [('5','VS','power_in'),('1','EN/UVLO','input'),('7','OV','input'),('3','NC','no_connect')],
             [('6','GATE','output'),('8','SRC','input'),('4','VCAP','passive')], [('2','GND','power_in')], [],
             'TI LM74502 reverse-polarity / overvoltage controller for back-to-back N-FETs'),
 'AO4882':  ('Q', 7.62, [('7','D1','passive'),('8','D1','passive'),('2','G1','passive'),('4','G2','passive')],
             [('5','D2','passive'),('6','D2','passive'),('1','S1','passive'),('3','S2','passive')], [], [],
             'AOS AO4882 dual N-channel MOSFET 40V 8A, SOIC-8'),
 'TPS560430X3F': ('U', 7.62, [('5','VIN','power_in'),('4','EN','input')],
             [('6','SW','output'),('1','CB','passive'),('3','FB(VOUT)','input')], [('2','GND','power_in')], [],
             'TI TPS560430X3F 36V 600mA buck, fixed 3.3V (FB = VOUT sense)'),
 'VN7140AS': ('U', 7.62, [('8','VCC','power_in'),('5','VCC','power_in'),('1','INPUT','input'),('2','SEn','input')],
             [('6','OUTPUT','output'),('7','OUTPUT','output'),('4','MultiSense','output')], [('3','GND','passive')], [],
             'ST VN7140AS single-channel automotive high-side driver, 140 mOhm, MultiSense, SO-8'),
 'USBLC6-2SC6': ('U', 7.62, [('1','I/O1','passive'),('3','I/O2','passive')], [('6','I/O1','passive'),('4','I/O2','passive')],
             [('2','GND','passive')], [('5','VBUS','passive')], 'ST USBLC6-2SC6 USB ESD protection'),
 'TLV75801P': ('U', 7.62, [('6','IN','power_in'),('4','EN','input')], [('1','OUT','power_out'),('2','FB','input'),('5','DNC','no_connect')],
             [('3','GND','power_in'),('7','GND','power_in')], [], 'TI TLV75801P 500mA adjustable LDO, WSON-6'),
 'TPS2116': ('U', 7.62, [('3','VIN1','power_in'),('6','VIN2','power_in'),('5','MODE','input'),('4','PR1','input')],
             [('2','VOUT','power_out'),('7','VOUT','power_out'),('8','ST','open_collector')], [('1','GND','power_in')], [],
             'TI TPS2116 priority power mux'),
 'MMA8452Q': ('U', 7.62, [('14','VDD','power_in'),('1','VDDIO','power_in'),('2','BYP','passive'),('7','SA0','input')],
             [('4','SCL','input'),('6','SDA','bidirectional'),('11','INT1','output'),('9','INT2','output'),('3','DNC','no_connect'),
              ('8','NC','no_connect'),('13','NC','no_connect'),('15','NC','no_connect'),('16','NC','no_connect')],
             [('5','GND','power_in'),('10','GND','power_in'),('12','GND','power_in')], [],
             'NXP MMA8452Q 3-axis 12-bit accelerometer, QFN-16 3x3'),
}
def eff(hide=False, justify=None):
    j = ' (justify %s)' % justify if justify else ''
    h = ' (hide yes)' if hide else ''
    return '(effects (font (size 1.27 1.27))%s%s)' % (j, h)

def custom_symbol(name, spec):
    ref, hw, L, R, B, T, desc = spec
    def column(pins):
        rows = []; seen = {}
        for num, nm, typ in pins:
            if nm in seen and nm not in ('NC',):
                rows[seen[nm]][1].append((num, nm, typ))
            else:
                seen[nm] = len(rows); rows.append((nm, [(num, nm, typ)]))
        return rows
    lr, rr = column(L), column(R)
    nrows = max(len(lr), len(rr), 1)
    hh = (nrows + 1) * G / 2
    hh = round(hh / G + 0.5) * G
    pins = []   # (num,name,type,x,y,ang,hidden)
    for i, (nm, group) in enumerate(lr):
        y = hh - G * (i + 1)
        for k, (num, n2, typ) in enumerate(group):
            pins.append((num, n2, 'passive' if k > 0 else typ, -hw - G, y, 0, k > 0))
    for i, (nm, group) in enumerate(rr):
        y = hh - G * (i + 1)
        for k, (num, n2, typ) in enumerate(group):
            pins.append((num, n2, 'passive' if k > 0 else typ, hw + G, y, 180, k > 0))
    for k, (num, nm, typ) in enumerate(B):
        # bottom pins: group by name too
        pass
    bnames = []
    for num, nm, typ in B:
        if nm not in bnames: bnames.append(nm)
    for num, nm, typ in B:
        i = bnames.index(nm); x = (i - (len(bnames) - 1) / 2) * G * 2
        first = [p for p in pins if p[3] == x and p[4] == -hh - G]
        pins.append((num, nm, 'passive' if first else typ, x, -hh - G, 90, bool(first)))
    tnames = []
    for num, nm, typ in T:
        if nm not in tnames: tnames.append(nm)
    for num, nm, typ in T:
        i = tnames.index(nm); x = (i - (len(tnames) - 1) / 2) * G * 2
        first = [p for p in pins if p[3] == x and p[4] == hh + G]
        pins.append((num, nm, 'passive' if first else typ, x, hh + G, 270, bool(first)))
    s = ['(symbol "%s"' % name, '(pin_names (offset 1.016))', '(exclude_from_sim no) (in_bom yes) (on_board yes)',
         '(property "Reference" "%s" (at %.2f %.2f 0) %s)' % (ref, -hw, hh + 1.27, eff(justify='left bottom')),
         '(property "Value" "%s" (at %.2f %.2f 0) %s)' % (name, -hw, -hh - 4.5, eff(justify='left top')),
         '(property "Footprint" "" (at 0 0 0) %s)' % eff(True),
         '(property "Datasheet" "" (at 0 0 0) %s)' % eff(True),
         '(property "Description" "%s" (at 0 0 0) %s)' % (desc, eff(True)),
         '(symbol "%s_0_1" (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background))))' % (name, -hw, hh, hw, -hh),
         '(symbol "%s_1_1"' % name]
    for num, nm, typ, x, y, ang, hid in pins:
        s.append('(pin %s line (at %.2f %.2f %d) (length 2.54)%s (name "%s" %s) (number "%s" %s))' % (
            typ, x, y, ang, ' (hide yes)' if hid else '', nm, eff(), num, eff()))
    s.append(')')
    s.append('(embedded_fonts no))')
    return '\n'.join(s), {p[0]: (p[3], p[4], p[5]) for p in pins}

# ------------------------------------------------------------ library symbols
LIBTEXT = {}
def lib_symbol(lib_id):
    lib, name = lib_id.split(':')
    if lib == 'AEGIS':
        txt, pins = custom_symbol(name, CUSTOM[name])
        return txt, pins
    if lib not in LIBTEXT:
        LIBTEXT[lib] = open(KLIB + lib + '.kicad_sym', encoding='utf8').read()
    txt = find_top_symbol(LIBTEXT[lib], name)
    pins = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "([^"]+)"', txt, re.S):
        pins.setdefault(m.group(4), (float(m.group(1)), float(m.group(2)), int(float(m.group(3)))))
    return txt, pins

SYMS = {}
def get(lib_id):
    if lib_id not in SYMS: SYMS[lib_id] = lib_symbol(lib_id)
    return SYMS[lib_id]

# write the project symbol library (custom symbols only)
lib_out = ['(kicad_symbol_lib', '(version 20241209)', '(generator "aegis_gen")', '(generator_version "9.0")']
for name in CUSTOM:
    lib_out.append(get('AEGIS:' + name)[0])
lib_out.append(')')
open(os.path.join(OUT, 'AEGIS.kicad_sym'), 'w', encoding='utf8').write('\n'.join(lib_out))

def renamed(lib_id):
    txt = get(lib_id)[0]
    name = lib_id.split(':')[1]
    return txt.replace('(symbol "%s"' % name, '(symbol "%s"' % lib_id, 1)

# ------------------------------------------------------------ schematic body
body = []
used = set()
labels = 0
def label(net, x, y, pin_ang):
    a = (pin_ang + 180) % 360
    just = 'left bottom' if a in (0, 90) else 'right bottom'
    body.append('(label "%s" (at %.2f %.2f %d) (fields_autoplaced yes) %s (uuid "%s"))' % (net, x, y, a, eff(justify=just), U()))

def place(ref, lib_id, value, fp, props, x, y, pins_nets, in_bom=True, on_board=True, dnp=False, sym_uuid=None):
    used.add(lib_id)
    txt, pins = get(lib_id)
    su = sym_uuid or U()
    out = ['(symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board %s) (dnp %s) (fields_autoplaced yes) (uuid "%s")' % (
        lib_id, x, y, 'yes' if in_bom else 'no', 'yes' if on_board else 'no', 'yes' if dnp else 'no', su)]
    # reference/value placed beside the symbol
    ys = [y - py for (px, py, a) in pins.values()] or [y]
    xs = [x + px for (px, py, a) in pins.values()] or [x]
    is2 = len(pins) <= 2
    rx = x + (2.54 if is2 else min(xs) + 2.54 - x)
    out.append('(property "Reference" "%s" (at %.2f %.2f 0) %s)' % (ref, x + 2.54 if is2 else min(xs) + 2.54, (y - 1.27) if is2 else min(ys) - 3.0, eff(justify='left')))
    out.append('(property "Value" "%s" (at %.2f %.2f 0) %s)' % (value, x + 2.54 if is2 else min(xs) + 2.54, (y + 1.27) if is2 else max(ys) + 3.5, eff(justify='left')))
    out.append('(property "Footprint" "%s" (at %.2f %.2f 0) %s)' % (fp, x, y, eff(True)))
    out.append('(property "Datasheet" "~" (at %.2f %.2f 0) %s)' % (x, y, eff(True)))
    for k, v in props.items():
        out.append('(property "%s" "%s" (at %.2f %.2f 0) %s)' % (k, v, x, y, eff(True)))
    for num in pins:
        out.append('(pin "%s" (uuid "%s"))' % (num, U()))
    out.append('(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT_UUID, ref))
    out.append(')')
    body.append('\n'.join(out))
    # labels / no-connects
    done = set()
    for num, (px, py, a) in pins.items():
        if num not in pins_nets and not pins_nets == {}:
            continue
        net = pins_nets.get(num)
        X, Y = round(x + px, 2), round(y - py, 2)
        if (X, Y) in done: continue
        done.add((X, Y))
        if net is None:
            if pins_nets:
                body.append('(no_connect (at %.2f %.2f) (uuid "%s"))' % (X, Y, U()))
        else:
            label(net, X, Y, a)
    return su

sym_uuids = {}
# keep each symbol's UUID stable across rebuilds (the board links footprints to symbols by it)
_uuid_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sym_uuids.json')
old_uuids = json.load(open(_uuid_file)) if os.path.exists(_uuid_file) else {}
for p in P:
    val, fp, lcsc, mpn, mfr = CAT[p['key']]
    if p['key'] == 'TP': val = p['pins']['1']
    lib_id = SYM[p['key']]
    props = {}
    if lcsc: props['LCSC'] = lcsc
    if mpn: props['MPN'] = mpn
    if mfr: props['Manufacturer'] = mfr
    if p['note']: props['Note'] = p['note']
    nobom = p['key'] in ('TP', 'HOLE')
    x, y = p['sch']
    _, pins = get(lib_id)
    missing = [n for n in pins if n not in p['pins']] if p['key'] != 'HOLE' else []
    if missing: raise SystemExit('%s: pins with no net entry: %s' % (p['ref'], missing))
    extra = [n for n in p['pins'] if n not in pins]
    if extra: raise SystemExit('%s: nets for unknown pins: %s' % (p['ref'], extra))
    sym_uuids[p['ref']] = place(p['ref'], lib_id, val, fp, props, x, y, p['pins'], in_bom=not nobom, dnp=p['dnp'],
                                sym_uuid=old_uuids.get(p['ref']))

for i, (net, (x, y)) in enumerate(PWR_FLAGS):
    _, pins = get('power:PWR_FLAG')
    place('#FLG0%d' % (i + 1), 'power:PWR_FLAG', 'PWR_FLAG', '', {}, x, y, {'1': net}, in_bom=False, on_board=False)

for t, x, y in BLOCKS:
    body.append('(text "%s" (exclude_from_sim no) (at %.2f %.2f 0) (effects (font (size 2 2) (thickness 0.4) (bold yes)) (justify left bottom)) (uuid "%s"))' % (t, x, y, U()))
for t, x, y in NOTES:
    body.append('(text "%s" (exclude_from_sim no) (at %.2f %.2f 0) (effects (font (size 1.6 1.6)) (justify left bottom)) (uuid "%s"))' % (t, x, y, U()))
# per-part notes next to the part
for p in P:
    if p['note'] and p['key'] not in ('TP',):
        x, y = p['sch']
        _, pins = get(SYM[p['key']])
        ys = [y - py for (px, py, a) in pins.values()] or [y]
        xs = [x + px for (px, py, a) in pins.values()] or [x]
        body.append('(text "%s: %s" (exclude_from_sim no) (at %.2f %.2f 0) (effects (font (size 1.1 1.1) (italic yes)) (justify left bottom)) (uuid "%s"))' % (
            p['ref'], p['note'], min(xs), max(ys) + 7.5 if len(pins) > 2 else y + 7.5, U()))

head = ['(kicad_sch', '(version 20250114)', '(generator "eeschema")', '(generator_version "9.0")', '(uuid "%s")' % ROOT_UUID,
        '(paper "A3")',
        '(title_block (title "AEGIS Motorcycle Brake Light Controller") (date "2026-12-27") (rev "3") (company "") (comment 1 "Rev 3: JLCPCB Economic assembly: ESP32-C3-WROOM-02, MMA8452Q, HRO TYPE-C-31-M-12") (comment 4 "Author: Daniel Marquez"))',
        '(lib_symbols']
for lib_id in sorted(used):
    head.append(renamed(lib_id))
head.append(')')
tail = ['(sheet_instances (path "/" (page "1")))', '(embedded_fonts no)', ')']
open(os.path.join(OUT, PROJECT + '.kicad_sch'), 'w', encoding='utf8').write('\n'.join(head + body + tail))
json.dump(sym_uuids, open(_uuid_file, 'w'), indent=1)
print('parts', len(P), 'symbols', len(used))
