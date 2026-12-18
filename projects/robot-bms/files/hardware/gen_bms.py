"""Generate the Robot BMS EAGLE library, schematic and board (Fusion Electronics XML).
Usage: python3 gen_bms.py <ref_lib_dir> <out_dir>
"""
import sys, os, copy, math
import xml.etree.ElementTree as ET

REF, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
LIBS = {}
def lib(name):
    if name not in LIBS:
        root = ET.parse(os.path.join(REF, name + '.lbr')).getroot()
        LIBS[name] = (root, root.find('.//library'))
    return LIBS[name]
VER = lib('Resistor')[0].get('version')
def find(it, tag, name):
    for e in it.iter(tag):
        if e.get('name') == name: return e
    raise Exception('missing %s %s' % (tag, name))

# ======================= custom library =======================
CL = 'Robot_BMS'
cl = ET.Element('library', {'name': CL})
ET.SubElement(cl, 'description').text = 'Robot BMS custom parts: TI BQ76920 AFE, Microchip ATtiny1614, Diodes Inc DMTH4004LK3 DPAK MOSFET, 12 V buzzer, wire pads'
c_pk = ET.SubElement(cl, 'packages'); c_p3 = ET.SubElement(cl, 'packages3d')
c_sy = ET.SubElement(cl, 'symbols'); c_ds = ET.SubElement(cl, 'devicesets')
def W(p, x1, y1, x2, y2, w, layer, curve=None):
    a = {'x1': str(x1), 'y1': str(y1), 'x2': str(x2), 'y2': str(y2), 'width': str(w), 'layer': str(layer)}
    if curve: a['curve'] = str(curve)
    return ET.SubElement(p, 'wire', a)
def T(p, x, y, txt, size, layer, align=None, rot=None, font=None, ratio=None):
    a = {'x': str(x), 'y': str(y), 'size': str(size), 'layer': str(layer)}
    if align: a['align'] = align
    if rot: a['rot'] = rot
    if font: a['font'] = font
    if ratio: a['ratio'] = str(ratio)
    e = ET.SubElement(p, 'text', a); e.text = txt; return e
def RECT(p, x1, y1, x2, y2, w, layer):
    for (a, b, c, d) in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)): W(p, a, b, c, d, w, layer)

def copy_pkg(src_lib, name, p3urn):
    _, L = lib(src_lib)
    c_pk.append(copy.deepcopy(find(L, 'package', name)))
    for q in L.iter('package3d'):
        if q.get('urn') == p3urn: c_p3.append(copy.deepcopy(q)); break
    else: raise Exception('no p3 ' + p3urn)
copy_pkg('IC_Data-Conversion', 'SOP65P640X120-20N', 'urn:adsk.eagle:package:54847649/1')
copy_pkg('IC_Data-Conversion', 'SOIC127P600X175-14N', 'urn:adsk.eagle:package:29364259/4')
copy_pkg('Tinkercad', 'TO252', 'urn:adsk.eagle:package:32405052/2')
c_sy.append(copy.deepcopy(find(lib('Transistor')[1], 'symbol', 'MOSFET-ND')))

# wire pad package (14 AWG solder pad)
p = ET.SubElement(c_pk, 'package', {'name': 'WIREPAD-5.5'})
ET.SubElement(p, 'description').text = 'Plated solder pad for 14-16 AWG battery wire, 2.3 mm drill, 5.5 mm land'
ET.SubElement(p, 'pad', {'name': 'P', 'x': '0', 'y': '0', 'drill': '2.3', 'diameter': '5.0', 'shape': 'round', 'thermals': 'no'})
ET.SubElement(p, 'circle', {'x': '0', 'y': '0', 'radius': '2.8', 'width': '0.2', 'layer': '21'})
T(p, 0, 3.3, '>NAME', 1.0, 25, 'bottom-center')
# buzzer package: 12 mm round, 7.6 mm pin pitch (PUI AI-1223-TWT-12V-R style)
p = ET.SubElement(c_pk, 'package', {'name': 'BUZZER-12MM-P7.6'})
ET.SubElement(p, 'description').text = '12 mm through-hole magnetic/piezo buzzer, 7.6 mm pin pitch'
ET.SubElement(p, 'pad', {'name': '+', 'x': '-3.8', 'y': '0', 'drill': '0.9', 'diameter': '1.7', 'shape': 'square'})
ET.SubElement(p, 'pad', {'name': '-', 'x': '3.8', 'y': '0', 'drill': '0.9', 'diameter': '1.7'})
ET.SubElement(p, 'circle', {'x': '0', 'y': '0', 'radius': '6.1', 'width': '0.2', 'layer': '21'})
ET.SubElement(p, 'circle', {'x': '0', 'y': '0', 'radius': '6.0', 'width': '0.05', 'layer': '51'})
T(p, -3.8, 2.0, '+', 1.2, 21, 'center', font='vector')
T(p, 0, 6.6, '>NAME', 1.0, 25, 'bottom-center')
ET.SubElement(p, 'circle', {'x': '0', 'y': '0', 'radius': '6.3', 'width': '0', 'layer': '39'})

def box_symbol(name, left, right, w=17.78, title=None):
    s = ET.SubElement(c_sy, 'symbol', {'name': name})
    n = max(len(left), len(right)); h = (n + 1) * 2.54
    top = h / 2.0; top = round(math.ceil(top / 2.54) * 2.54, 2); bot = top - (n + 1) * 2.54
    x0 = -w / 2; x1 = w / 2
    RECT(s, x0, bot, x1, top, 0.254, 94)
    for i, (pn, d) in enumerate(left):
        if pn is None: continue
        ET.SubElement(s, 'pin', {'name': pn, 'x': str(round(x0 - 5.08, 2)), 'y': str(round(top - 2.54 * (i + 1), 2)), 'length': 'middle', 'direction': d})
    for i, (pn, d) in enumerate(right):
        if pn is None: continue
        ET.SubElement(s, 'pin', {'name': pn, 'x': str(round(x1 + 5.08, 2)), 'y': str(round(top - 2.54 * (i + 1), 2)), 'length': 'middle', 'direction': d, 'rot': 'R180'})
    T(s, x0, top + 1.27, '>NAME', 1.778, 95)
    T(s, x0, bot - 2.54, '>VALUE', 1.778, 96)
    return s
box_symbol('BQ76920', [('BAT', 'pwr'), ('REGSRC', 'pwr'), ('REGOUT', 'out'), ('CAP1', 'pas'), (None, None), ('VC5', 'in'), ('VC4', 'in'), ('VC3', 'in'), ('VC2', 'in'), ('VC1', 'in'), ('VC0', 'in'), (None, None), ('TS1', 'in')],
           [('DSG', 'out'), ('CHG', 'out'), (None, None), ('SDA', 'io'), ('SCL', 'in'), ('ALERT', 'io'), (None, None), ('SRN', 'in'), ('SRP', 'in'), (None, None), ('NC', 'nc'), (None, None), ('VSS', 'pwr')], w=20.32)
box_symbol('ATTINY1614', [('VDD', 'pwr'), (None, None), ('PA0/UPDI', 'io'), (None, None), ('PB0/SCL', 'io'), ('PB1/SDA', 'io'), ('PB2/TXD', 'io'), ('PB3/RXD', 'io'), (None, None), ('GND', 'pwr')],
           [('PA1', 'io'), ('PA2', 'io'), ('PA3', 'io'), ('PA4', 'io'), ('PA5', 'io'), ('PA6', 'io'), ('PA7', 'io')], w=17.78)
s = ET.SubElement(c_sy, 'symbol', {'name': 'BUZZER'})
ET.SubElement(s, 'pin', {'name': '+', 'x': '-5.08', 'y': '0', 'length': 'short', 'direction': 'pas'})
ET.SubElement(s, 'pin', {'name': '-', 'x': '5.08', 'y': '0', 'length': 'short', 'direction': 'pas', 'rot': 'R180'})
RECT(s, -2.54, -1.27, 2.54, 1.27, 0.254, 94)
W(s, -2.54, 1.27, -1.27, 3.81, 0.254, 94); W(s, -1.27, 3.81, 1.27, 3.81, 0.254, 94); W(s, 1.27, 3.81, 2.54, 1.27, 0.254, 94)
T(s, -2.54, 4.6, '>NAME', 1.778, 95); T(s, -2.54, -3.6, '>VALUE', 1.778, 96)
s = ET.SubElement(c_sy, 'symbol', {'name': 'WIREPAD'})
ET.SubElement(s, 'pin', {'name': 'P', 'x': '-5.08', 'y': '0', 'length': 'short', 'direction': 'pas'})
ET.SubElement(s, 'circle', {'x': '-1.27', 'y': '0', 'radius': '1.27', 'width': '0.254', 'layer': '94'})
T(s, 1.27, -0.889, '>NAME', 1.778, 95)
s = ET.SubElement(c_sy, 'symbol', {'name': 'SUP-VBAT'})
W(s, 1.905, 2.54, -1.905, 2.54, 0.1524, 94)
ET.SubElement(s, 'pin', {'name': 'VBAT', 'x': '0', 'y': '0', 'visible': 'off', 'length': 'short', 'direction': 'sup', 'rot': 'R90'})
T(s, 0, 5.08, '>VALUE', 1.778, 96, 'top-center')

def devset(name, prefix, sym, pkg, conn, p3=None, attrs=None, desc='', uservalue=True):
    d = ET.SubElement(c_ds, 'deviceset', {'name': name, 'prefix': prefix, **({'uservalue': 'yes'} if uservalue else {})})
    ET.SubElement(d, 'description').text = desc
    ET.SubElement(ET.SubElement(d, 'gates'), 'gate', {'name': 'G$1', 'symbol': sym, 'x': '0', 'y': '0'})
    dv = ET.SubElement(ET.SubElement(d, 'devices'), 'device', {'name': '', **({'package': pkg} if pkg else {})})
    if pkg:
        cs = ET.SubElement(dv, 'connects')
        for pin, pad in conn: ET.SubElement(cs, 'connect', {'gate': 'G$1', 'pin': pin, 'pad': pad, 'route': 'any'})
    if p3: ET.SubElement(ET.SubElement(dv, 'package3dinstances'), 'package3dinstance', {'package3d_urn': p3})
    te = ET.SubElement(ET.SubElement(dv, 'technologies'), 'technology', {'name': ''})
    for k, v in (attrs or {}).items(): ET.SubElement(te, 'attribute', {'name': k, 'value': v})
BQPINS = ['DSG', 'CHG', 'VSS', 'SDA', 'SCL', 'TS1', 'CAP1', 'REGOUT', 'REGSRC', 'BAT', 'NC', 'VC5', 'VC4', 'VC3', 'VC2', 'VC1', 'VC0', 'SRP', 'SRN', 'ALERT']
devset('BQ76920', 'U', 'BQ76920', 'SOP65P640X120-20N', [(n, str(i + 1)) for i, n in enumerate(BQPINS)], 'urn:adsk.eagle:package:54847649/1',
       {'MPN': 'BQ7692003PWR', 'MANUFACTURER': 'Texas Instruments'}, 'TI BQ76920 3-5 series cell battery monitor AFE, TSSOP-20 (PW). BQ7692003: 3.3 V REGOUT, I2C address 0x08, CRC enabled.', False)
TNPINS = ['VDD', 'PA4', 'PA5', 'PA6', 'PA7', 'PB3/RXD', 'PB2/TXD', 'PB1/SDA', 'PB0/SCL', 'PA0/UPDI', 'PA1', 'PA2', 'PA3', 'GND']
devset('ATTINY1614', 'U', 'ATTINY1614', 'SOIC127P600X175-14N', [(n, str(i + 1)) for i, n in enumerate(TNPINS)], 'urn:adsk.eagle:package:29364259/4',
       {'MPN': 'ATTINY1614-SSNR', 'MANUFACTURER': 'Microchip'}, 'Microchip ATtiny1614 tinyAVR 1-series MCU, 16 KB flash, SOIC-14', False)
devset('NMOS-DPAK', 'Q', 'MOSFET-ND', 'TO252', [('G', '1'), ('S', '2'), ('D', '3')], 'urn:adsk.eagle:package:32405052/2',
       {'MPN': 'DMTH4004LK3-13', 'MANUFACTURER': 'Diodes Incorporated'}, 'N-channel MOSFET, TO-252 (DPAK). Tab = drain.')
devset('BUZZER', 'BZ', 'BUZZER', 'BUZZER-12MM-P7.6', [('+', '+'), ('-', '-')], None,
       {'MPN': 'AI-1223-TWT-12V-R', 'MANUFACTURER': 'PUI Audio'}, '12 V active buzzer, 12 mm')
devset('WIREPAD', 'P', 'WIREPAD', 'WIREPAD-5.5', [('P', 'P')], None, {}, 'Battery wire solder pad')
devset('SUP-VBAT', 'SUPPLY', 'SUP-VBAT', None, [], None, {}, 'VBAT supply symbol')
# board-side copy also needs layers etc; write library file
def base():
    root = ET.Element('eagle', {'version': VER})
    dr = ET.SubElement(root, 'drawing')
    st = ET.SubElement(dr, 'settings'); ET.SubElement(st, 'setting', {'alwaysvectorfont': 'no'}); ET.SubElement(st, 'setting', {'verticaltext': 'up'})
    ET.SubElement(dr, 'grid', {'distance': '0.1', 'unitdist': 'inch', 'unit': 'inch', 'style': 'lines', 'multiple': '1', 'display': 'no', 'altdistance': '0.01', 'altunitdist': 'inch', 'altunit': 'inch'})
    dr.append(copy.deepcopy(lib('LM2596_Buck')[0].find('drawing/layers')))
    return root, dr
lr, ldr = base(); ldr.append(copy.deepcopy(cl))
ET.ElementTree(lr).write(os.path.join(OUT, CL + '.lbr'), encoding='utf-8', xml_declaration=True)
LIBS[CL] = (lr, ldr.find('library'))

# ======================= parts =======================
R0805 = ('Resistor', 'R-US', 'CHIP-0805(2012-METRIC)')
C0805 = ('Capacitor', 'C', 'CHIP-0805(2012-METRIC)')
def yag(v, mpn): return {'MPN': mpn, 'MANUFACTURER': 'Yageo'}
def mur(mpn): return {'MPN': mpn, 'MANUFACTURER': 'Murata'}
# name, (lib, ds, dev), value, attrs, sch(x,y,rot), brd(x,y,rot), {pin: net}
P = []
def add(n, ldd, val, at, sch, brd, pins): P.append((n, ldd, val, at, sch, brd, pins))
# --- battery interface
add('P1', (CL, 'WIREPAD', ''), 'B-', {}, (30.48, 50.8, 'R180'), (4.5, 9.0, 'R0'), {'P': 'GND'})
add('P2', (CL, 'WIREPAD', ''), 'P+', {}, (30.48, 78.74, 'R180'), (49.5, 20.5, 'R0'), {'P': 'VBAT'})
add('P3', (CL, 'WIREPAD', ''), 'P-', {}, (241.3, 50.8, 'R0'), (49.5, 9.0, 'R0'), {'P': 'PACKN'})
add('J2', ('Connector', 'S4B-XH-A', ''), 'BALANCE 3S', {'MPN': 'S4B-XH-A(LF)(SN)', 'MANUFACTURER': 'JST'}, (30.48, 116.84, 'MR0'), (5.2, 30.0, 'R180'),
    {'1': 'GND', '2': 'CELL1', '3': 'CELL2', '4': 'VBAT'})
add('J3', ('Connector', 'S2B-PH', '-SM4-TB'), 'NTC PACK', {'MPN': 'S2B-PH-SM4-TB(LF)(SN)', 'MANUFACTURER': 'JST'}, (30.48, 152.4, 'MR0'), (13.5, 38.0, 'R270'),
    {'1': 'TS1', '2': 'GND'})
add('D1', ('Circuit-Protection', 'SMBJ*', ''), 'SMBJ15CA', {'MPN': 'SMBJ15CA', 'MANUFACTURER': 'Littelfuse'}, (205.74, 60.96, 'R90'), (49.5, 15.0, 'R0'),
    {'1': 'PACKN', '2': 'VBAT'})
# --- cell input filters (BQ76920 datasheet: RC 40-100 ohm, CC 0.1-10 uF), 3S: VC4=VC3=VC2
add('R1', R0805, '100', yag('100', 'RC0805FR-07100RL'), (55.88, 116.84, 'R0'), (11.5, 26.0, 'R0'), {'1': 'VBAT', '2': 'VC5'})
add('R2', R0805, '100', yag('100', 'RC0805FR-07100RL'), (55.88, 104.14, 'R0'), (11.5, 28.5, 'R0'), {'1': 'CELL2', '2': 'VC2'})
add('R3', R0805, '100', yag('100', 'RC0805FR-07100RL'), (55.88, 91.44, 'R0'), (11.5, 31.0, 'R0'), {'1': 'CELL1', '2': 'VC1'})
add('R4', R0805, '100', yag('100', 'RC0805FR-07100RL'), (55.88, 78.74, 'R0'), (11.5, 33.5, 'R0'), {'1': 'GND', '2': 'VC0'})
add('C1', C0805, '1uF 25V', mur('GRM21BR71E105KA99L'), (76.2, 110.49, 'R90'), (15.2, 23.0, 'R90'), {'1': 'VC2', '2': 'VC5'})
add('C2', C0805, '1uF 25V', mur('GRM21BR71E105KA99L'), (76.2, 97.79, 'R90'), (17.2, 23.0, 'R90'), {'1': 'VC1', '2': 'VC2'})
add('C3', C0805, '1uF 25V', mur('GRM21BR71E105KA99L'), (76.2, 85.09, 'R90'), (19.2, 23.0, 'R90'), {'1': 'VC0', '2': 'VC1'})
# --- BQ76920 supply pins
add('R5', R0805, '100', yag('100', 'RC0805FR-07100RL'), (55.88, 154.94, 'R0'), (11.5, 23.5, 'R0'), {'1': 'VBAT', '2': 'BATF'})
add('C4', C0805, '4.7uF 25V', mur('GRM21BR61E475KA12L'), (68.58, 147.32, 'R90'), (8.0, 21.0, 'R0'), {'1': 'GND', '2': 'BATF'})
add('C5', C0805, '1uF 25V', mur('GRM21BR71E105KA99L'), (83.82, 147.32, 'R90'), (31.5, 25.0, 'R90'), {'1': 'GND', '2': 'VBAT'})
add('C6', C0805, '4.7uF 25V', mur('GRM21BR61E475KA12L'), (96.52, 147.32, 'R90'), (31.5, 29.5, 'R90'), {'1': 'GND', '2': '+3V3'})
add('C7', C0805, '1uF 25V', mur('GRM21BR71E105KA99L'), (109.22, 147.32, 'R90'), (29.4, 25.0, 'R90'), {'1': 'GND', '2': 'CAP1'})
add('U1', (CL, 'BQ76920', ''), 'BQ7692003PWR', {'MPN': 'BQ7692003PWR', 'MANUFACTURER': 'Texas Instruments'}, (127.0, 106.68, 'R0'), (24.0, 29.0, 'R0'),
    {'BAT': 'BATF', 'REGSRC': 'VBAT', 'REGOUT': '+3V3', 'CAP1': 'CAP1', 'VC5': 'VC5', 'VC4': 'VC2', 'VC3': 'VC2', 'VC2': 'VC2', 'VC1': 'VC1', 'VC0': 'VC0',
     'TS1': 'TS1', 'DSG': 'DSG', 'CHG': 'CHG', 'SDA': 'SDA', 'SCL': 'SCL', 'ALERT': 'ALERT', 'SRN': 'SRN', 'SRP': 'SRP', 'VSS': 'GND'})
# --- wake button (boot pulse on TS1, >1 V)
add('S1', ('Switch', 'SPST-NO_SWITCH', '_PTS645-SMT-6MM'), 'WAKE', {'MPN': 'PTS645SM43SMTR92LFS', 'MANUFACTURER': 'C&K'}, (68.58, 165.1, 'R0'), (21.5, 38.3, 'R0'),
    {'1': 'BOOT', '2': 'TS1'})
add('R6', R0805, '47k', yag('47k', 'RC0805FR-0747KL'), (45.72, 165.1, 'R0'), (8.0, 38.5, 'R90'), {'1': 'VBAT', '2': 'BOOT'})
# --- current sense
add('RS1', ('Resistor', 'R-US', 'CHIP-2512(6332-METRIC)'), '1m 3W', {'MPN': 'WSLP2512R0010FEA', 'MANUFACTURER': 'Vishay'}, (101.6, 50.8, 'R0'), (11.0, 9.0, 'R90'),
    {'1': 'GND', '2': 'NSHUNT'})
add('R10', R0805, '100', yag('100', 'RC0805FR-07100RL'), (101.6, 68.58, 'R0'), (14.5, 16.5, 'R90'), {'1': 'GND', '2': 'SRP'})
add('R11', R0805, '100', yag('100', 'RC0805FR-07100RL'), (124.46, 68.58, 'R0'), (16.5, 16.5, 'R90'), {'1': 'NSHUNT', '2': 'SRN'})
add('C8', C0805, '0.1uF', mur('GRM21BR71H104KA01L'), (139.7, 63.5, 'R90'), (15.5, 20.0, 'R0'), {'1': 'SRP', '2': 'SRN'})
# --- protection FETs (low side, back-to-back common drain)
for i, (n, x, y) in enumerate((('Q1', 22.0, 13.2), ('Q2', 22.0, 5.0))):
    add(n, (CL, 'NMOS-DPAK', ''), 'DMTH4004LK3', {'MPN': 'DMTH4004LK3-13', 'MANUFACTURER': 'Diodes Inc'}, (157.48 + 15.24 * i, 50.8, 'R0'), (x, y, 'R270'),
        {'G': 'DSG_G', 'S': 'NSHUNT', 'D': 'DRAIN'})
for i, (n, x, y) in enumerate((('Q3', 37.0, 13.2), ('Q4', 37.0, 5.0))):
    add(n, (CL, 'NMOS-DPAK', ''), 'DMTH4004LK3', {'MPN': 'DMTH4004LK3-13', 'MANUFACTURER': 'Diodes Inc'}, (200.66 + 15.24 * i, 50.8, 'MR0'), (x, y, 'R90'),
        {'G': 'CHG_G', 'S': 'PACKN', 'D': 'DRAIN'})
add('R12', R0805, '1k', yag('1k', 'RC0805FR-071KL'), (157.48, 76.2, 'R0'), (25.0, 19.0, 'R0'), {'1': 'DSG', '2': 'DSG_G'})
add('R13', R0805, '1M', yag('1M', 'RC0805FR-071ML'), (147.32, 38.1, 'R90'), (19.5, 19.0, 'R90'), {'1': 'NSHUNT', '2': 'DSG_G'})
add('R14', R0805, '1k', yag('1k', 'RC0805FR-071KL'), (200.66, 76.2, 'R0'), (29.0, 19.0, 'R0'), {'1': 'CHG', '2': 'CHG_G'})
add('R15', R0805, '1M', yag('1M', 'RC0805FR-071ML'), (228.6, 38.1, 'R90'), (42.5, 19.0, 'R90'), {'1': 'PACKN', '2': 'CHG_G'})
# --- supervisor MCU
add('U2', (CL, 'ATTINY1614', ''), 'ATTINY1614-SSNR', {'MPN': 'ATTINY1614-SSNR', 'MANUFACTURER': 'Microchip'}, (190.5, 132.08, 'R0'), (37.5, 29.5, 'R0'),
    {'VDD': '+3V3', 'GND': 'GND', 'PA0/UPDI': 'UPDI', 'PB0/SCL': 'SCL', 'PB1/SDA': 'SDA', 'PB2/TXD': 'TXD', 'PB3/RXD': 'RXD',
     'PA1': 'ALERT', 'PA2': 'NTC_FET', 'PA3': 'BUZ', 'PA4': 'LED_G', 'PA5': 'LED_R', 'PA6': 'AUX', 'PA7': 'VDIV'})
add('C9', C0805, '0.1uF', mur('GRM21BR71H104KA01L'), (165.1, 152.4, 'R90'), (33.0, 35.0, 'R0'), {'1': 'GND', '2': '+3V3'})
add('R8', R0805, '10k', yag('10k', 'RC0805FR-0710KL'), (160.02, 116.84, 'R90'), (30.0, 34.5, 'R90'), {'1': 'SCL', '2': '+3V3'})
add('R9', R0805, '10k', yag('10k', 'RC0805FR-0710KL'), (167.64, 116.84, 'R90'), (28.0, 34.5, 'R90'), {'1': 'SDA', '2': '+3V3'})
add('R7', R0805, '1M', yag('1M', 'RC0805FR-071ML'), (154.94, 96.52, 'R90'), (31.5, 21.5, 'R0'), {'1': 'GND', '2': 'ALERT'})
# pack-voltage divider for an independent cross-check (MCU ADC)
add('R16', R0805, '100k', yag('100k', 'RC0805FR-07100KL'), (226.06, 132.08, 'R90'), (45.0, 25.0, 'R90'), {'1': 'VDIV', '2': 'VBAT'})
add('R17', R0805, '20k', yag('20k', 'RC0805FR-0720KL'), (226.06, 104.14, 'R90'), (47.0, 25.0, 'R90'), {'1': 'GND', '2': 'VDIV'})
# FET heatsink thermistor
add('RT1', R0805, 'NTC 10k B3380', {'MPN': 'NCP21XH103J03RA', 'MANUFACTURER': 'Murata'}, (241.3, 152.4, 'R90'), (29.5, 13.0, 'R90'), {'1': 'GND', '2': 'NTC_FET'})
add('R18', R0805, '10k', yag('10k', 'RC0805FR-0710KL'), (241.3, 180.34, 'R90'), (29.5, 16.5, 'R90'), {'1': 'NTC_FET', '2': '+3V3'})
# status LEDs
add('D2', ('LED', 'CHIP-FLAT-G', '_0805'), 'GREEN', {'MPN': 'LTST-C171GKT', 'MANUFACTURER': 'Lite-On'}, (215.9, 165.1, 'R270'), (44.0, 39.5, 'R0'), {'A': 'LEDG_A', 'C': 'GND'})
add('D3', ('LED', 'CHIP-FLAT-R', '_0805'), 'RED', {'MPN': 'LTST-C171KRKT', 'MANUFACTURER': 'Lite-On'}, (228.6, 165.1, 'R270'), (49.0, 39.5, 'R0'), {'A': 'LEDR_A', 'C': 'GND'})
add('R19', R0805, '1k', yag('1k', 'RC0805FR-071KL'), (215.9, 182.88, 'R90'), (44.0, 36.5, 'R0'), {'1': 'LEDG_A', '2': 'LED_G'})
add('R20', R0805, '1k', yag('1k', 'RC0805FR-071KL'), (228.6, 182.88, 'R90'), (49.0, 36.5, 'R0'), {'1': 'LEDR_A', '2': 'LED_R'})
# buzzer driver
add('BZ1', (CL, 'BUZZER', ''), 'AI-1223-TWT-12V', {'MPN': 'AI-1223-TWT-12V-R', 'MANUFACTURER': 'PUI Audio'}, (254.0, 116.84, 'R0'), (46.5, 30.0, 'R0'),
    {'+': 'VBAT', '-': 'BUZ_D'})
add('Q5', ('Transistor', 'NMOSFET', 'SOT23-GSD'), '2N7002', {'MPN': '2N7002-7-F', 'MANUFACTURER': 'Diodes Inc'}, (264.16, 96.52, 'R0'), (42.0, 23.0, 'R0'),
    {'G': 'BUZ_G', 'S': 'GND', 'D': 'BUZ_D'})
add('R21', R0805, '100', yag('100', 'RC0805FR-07100RL'), (243.84, 96.52, 'R0'), (37.5, 21.5, 'R0'), {'1': 'BUZ', '2': 'BUZ_G'})
add('R22', R0805, '100k', yag('100k', 'RC0805FR-07100KL'), (251.46, 83.82, 'R90'), (39.5, 19.0, 'R90'), {'1': 'GND', '2': 'BUZ_G'})
# programming / telemetry header
add('J4', ('Connector', 'PINHD-2X3', ''), 'UPDI/UART', {'MPN': 'TSW-103-07-G-D', 'MANUFACTURER': 'Samtec'}, (190.5, 165.1, 'R0'), (37.5, 38.5, 'R0'),
    {'1': '+3V3', '2': 'UPDI', '3': 'TXD', '4': 'GND', '5': 'AUX', '6': 'RXD'})

# ======================= board placement overrides (W x H mm) =======================
BW, BH = 54.0, 44.0
POS = {
 'P1': (4.5, 9.0, 'R0'), 'P3': (49.5, 9.0, 'R0'), 'P2': (50.6, 19.4, 'R0'),
 'D1': (45.4, 17.4, 'R90'),
 'RS1': (11.0, 9.0, 'R90'),
 'Q1': (22.0, 13.2, 'R270'), 'Q2': (22.0, 5.0, 'R270'), 'Q3': (37.0, 13.2, 'R90'), 'Q4': (37.0, 5.0, 'R90'),
 'R10': (5.2, 16.0, 'R0'), 'R11': (12.6, 19.6, 'R90'), 'C8': (9.0, 19.0, 'R0'),
 'R12': (20.5, 19.6, 'R0'), 'R13': (16.8, 19.4, 'R90'), 'R14': (33.0, 19.6, 'R0'), 'R15': (42.0, 18.9, 'R90'),
 'J2': (6.2, 28.45, 'R180'),
 'R1': (14.2, 25.0, 'R0'), 'R2': (14.2, 27.6, 'R0'), 'R3': (14.2, 30.2, 'R0'), 'R4': (14.2, 32.8, 'R0'),
 'C1': (17.6, 25.6, 'R90'), 'C2': (17.6, 29.4, 'R90'), 'C3': (17.6, 33.2, 'R90'),
 'R5': (14.2, 22.4, 'R0'), 'C4': (17.6, 22.0, 'R0'),
 'U1': (24.4, 29.0, 'R0'),
 'C5': (30.4, 23.4, 'R0'), 'C6': (29.8, 31.0, 'R90'), 'C7': (24.4, 23.6, 'R0'), 'R7': (30.4, 25.6, 'R0'),
 'U2': (37.2, 29.0, 'R0'), 'C9': (37.2, 35.3, 'R0'),
 'R8': (35.9, 22.4, 'R90'), 'R9': (38.2, 22.4, 'R90'),
 'BZ1': (47.3, 30.45, 'R0'),
 'Q5': (40.9, 22.4, 'R0'), 'R21': (33.2, 22.4, 'R90'), 'R22': (38.4, 19.4, 'R0'),
 'R16': (24.4, 35.2, 'R0'), 'R17': (28.0, 35.2, 'R0'),
 'RT1': (29.6, 12.0, 'R90'), 'R18': (29.6, 16.6, 'R90'),
 'J3': (12.0, 39.4, 'R0'), 'S1': (21.2, 39.6, 'R0'), 'R6': (21.0, 34.6, 'R0'),
 'J4': (30.4, 40.2, 'R0'),
 'D2': (39.2, 38.1, 'R0'), 'R19': (39.2, 40.6, 'R0'), 'D3': (43.2, 38.1, 'R0'), 'R20': (43.2, 40.6, 'R0'),
}
HOLES = [(3.0, 3.0), (51.0, 3.0), (3.0, 41.0), (51.0, 41.0)]
P = [(n, ldd, val, at, sch, POS.get(n, brd), pins) for (n, ldd, val, at, sch, brd, pins) in P]

# ======================= helpers =======================
def devinfo(ln, dsn, dvn):
    L = lib(ln)[1]
    ds = find(L, 'deviceset', dsn); dv = [d for d in ds.iter('device') if (d.get('name') or '') == dvn][0]
    gate = list(ds.iter('gate'))[0]
    sym = find(L, 'symbol', gate.get('symbol'))
    pins = {p.get('name'): (float(p.get('x')), float(p.get('y')), p.get('rot') or 'R0') for p in sym.iter('pin')}
    con = {c.get('pin'): c.get('pad').split() for c in dv.iter('connect')}
    p3 = [q.get('package3d_urn') for q in dv.iter('package3dinstance')]
    return gate.get('name'), pins, con, dv.get('package'), (p3[0] if p3 else None)
def rotv(x, y, rot):
    m = rot.startswith('M'); a = float(rot.lstrip('MR') or 0)
    if m: x = -x
    c, s = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
    return (x*c - y*s, x*s + y*c)
OUTV = {'R0': (-1, 0), 'R90': (0, -1), 'R180': (1, 0), 'R270': (0, 1)}
r2 = lambda v: round(v, 4)
def lib_urn(ln):
    a = lib(ln)[1].attrib
    return ('urn:adsk.eagle:library:' + a['urn_id']) if 'urn_id' in a else lib(ln)[1].get('urn')

used = {}
def use(ln, ds, dv): used.setdefault(ln, {}).setdefault(ds, set()).add(dv)
for p in P: use(p[1][0], p[1][1], p[1][2])
use('Frames', 'A3L-LOC', '')
def build_lib(ln, board=False):
    root, L = lib(ln)
    attrs = {'name': ln}
    u = lib_urn(ln)
    if u: attrs['urn'] = u
    out = ET.Element('library', attrs)
    ET.SubElement(out, 'description').text = (L.findtext('description') or ln)[:200]
    pk = ET.SubElement(out, 'packages'); p3 = ET.SubElement(out, 'packages3d')
    sy = ET.SubElement(out, 'symbols'); dss = ET.SubElement(out, 'devicesets')
    pkgs, p3urns, syms = [], [], []
    for dsn, devs in used[ln].items():
        ds = copy.deepcopy(find(L, 'deviceset', dsn))
        dvs = ds.find('devices')
        for dv in list(dvs):
            if (dv.get('name') or '') not in devs: dvs.remove(dv)
            else:
                if dv.get('package') and dv.get('package') not in pkgs: pkgs.append(dv.get('package'))
                for pi in dv.iter('package3dinstance'): p3urns.append(pi.get('package3d_urn'))
        for gt in ds.iter('gate'):
            if gt.get('symbol') not in syms: syms.append(gt.get('symbol'))
        dss.append(ds)
    for n in pkgs: pk.append(copy.deepcopy(find(L, 'package', n)))
    for q in L.iter('package3d'):
        if q.get('urn') in p3urns: p3.append(copy.deepcopy(q))
    for n in syms: sy.append(copy.deepcopy(find(L, 'symbol', n)))
    # newer Fusion libraries declare library attributes that devicesets reference
    pos = list(out).index(dss)
    usedatt = set(a.get('name') for a in dss.iter('att_value'))
    for tag in ('att_values', 'atts'):
        e = L.find(tag)
        if e is None: continue
        e = copy.deepcopy(e)
        if tag == 'atts':
            usedatt |= set(a.get('name') for a in (L.find('att_values') if L.find('att_values') is not None else []))
            for a in list(e):
                if a.get('name') not in usedatt: e.remove(a)
        out.insert(pos, e)
    if board:
        for tag in ('atts', 'att_values'):
            e = out.find(tag)
            if e is not None: out.remove(e)
        out.remove(sy); out.remove(dss)
        if not pkgs: return None
    return out

# ======================= schematic =======================
nets = {}
for (nm, (ln, dsn, dvn), val, at, sp, bp, pn) in P:
    gname, pins, con, pkg, p3 = devinfo(ln, dsn, dvn)
    sx, sy_, srot = sp
    for pin, net in pn.items():
        px, py, prot = pins[pin]
        dx, dy = rotv(px, py, srot); x0, y0 = r2(sx + dx), r2(sy_ + dy)
        ox, oy = rotv(*OUTV[prot], srot)
        x1, y1 = r2(x0 + 2.54*ox), r2(y0 + 2.54*oy)
        lrot = {(-1, 0): 'R180', (1, 0): 'R0', (0, 1): 'R90', (0, -1): 'R270'}[(ox, oy)]
        nets.setdefault(net, []).append({'pinrefs': [(nm, gname, pin)], 'wires': [(x0, y0, x1, y1)], 'labels': [(x1, y1, lrot)]})

sroot, sdr = base()
S = ET.SubElement(sdr, 'schematic', {'xreflabel': '%F%N/%S.%C%R', 'xrefpart': '/%S.%C%R'})
sl = ET.SubElement(S, 'libraries')
for ln in used: sl.append(build_lib(ln))
ET.SubElement(S, 'attributes'); ET.SubElement(S, 'variantdefs')
cls = ET.SubElement(S, 'classes')
ET.SubElement(cls, 'class', {'number': '0', 'name': 'default', 'width': '0.254', 'drill': '0'})
ET.SubElement(cls, 'class', {'number': '1', 'name': 'supply', 'width': '0.3', 'drill': '0'})
ET.SubElement(cls, 'class', {'number': '2', 'name': 'power', 'width': '0.6', 'drill': '0'})
NCLASS = {n: '0' for n in nets}
for n in ('VBAT', '+3V3', 'BATF', 'GND'): NCLASS[n] = '1'
for n in ('NSHUNT', 'DRAIN', 'PACKN'): NCLASS[n] = '2'
parts = ET.SubElement(S, 'parts')
TECH = {'D1': '15CA'}
def inherited(nm, ln, dsn, dvn):
    # attributes a schematic part inherits from its library/device; the board element must carry the same set
    L = lib(ln)[1]; ds = find(L, 'deviceset', dsn)
    dv = [d for d in ds.iter('device') if (d.get('name') or '') == dvn][0]
    out = {}
    for src in (L.find('att_values'), ds.find('att_values'), dv.find('att_values')):
        if src is not None:
            for a in src: out[a.get('name')] = a.get('value') or ''
    sets = list(dv.iter('att_set'))
    if sets:
        want = TECH.get(nm, sets[0].get('name'))
        for st in sets:
            if st.get('name') == want:
                for a in st: out[a.get('name')] = a.get('value') or ''
    for t in dv.iter('technology'):
        for a in t.findall('attribute'): out[a.get('name')] = a.get('value') or ''
        break
    return out
def partel(nm, ln, dsn, dvn, val, at):
    a = {'name': nm, 'library': ln, 'deviceset': dsn, 'device': dvn, 'value': val}
    if lib_urn(ln): a['library_urn'] = lib_urn(ln)
    if dvn is not None and ln != 'Frames':
        p3 = devinfo(ln, dsn, dvn)[4]
        if p3: a['package3d_urn'] = p3
    if ln != 'Frames':
        dsx = find(lib(ln)[1], 'deviceset', dsn); dvx = [d for d in dsx.iter('device') if (d.get('name') or '') == dvn][0]
        sets = [t.get('name') for t in dvx.iter('att_set')] or [t.get('name') for t in dvx.iter('technology')]
        tech = TECH.get(nm, sets[0] if sets else '')
        if tech: a['technology'] = tech
    e = ET.SubElement(parts, 'part', a)
    for k, v in at.items(): ET.SubElement(e, 'attribute', {'name': k, 'value': v})
partel('FRAME1', 'Frames', 'A3L-LOC', '', 'A3L-LOC', {})
for (nm, (ln, dsn, dvn), val, at, sp, bp, pn) in P: partel(nm, ln, dsn, dvn, val, at)
sheet = ET.SubElement(ET.SubElement(S, 'sheets'), 'sheet')
pl = ET.SubElement(sheet, 'plain')
T(pl, 20.32, 266.7, 'ROBOT BATTERY MANAGEMENT & PROTECTION SYSTEM  -  3S Li-ion / LiPo, low-side protection', 3.81, 97)
T(pl, 20.32, 259.08, 'TI BQ7692003 cell monitor + protection AFE  |  back-to-back DMTH4004LK3 MOSFETs (2 parallel per direction)  |  1 mOhm shunt  |  ATtiny1614 supervisor (I2C)', 2.1, 97)
T(pl, 20.32, 253.0, '3S wiring per BQ76920 datasheet Table 9-2: VC4 = VC3 = VC2 shorted. Cell filters 100 ohm / 1 uF. REGOUT (3.3 V, 20 mA max load) powers the supervisor.', 1.778, 97)
T(pl, 20.32, 248.5, 'AI-assisted design for portfolio use. Not fabricated or tested.', 1.778, 97)
for (x, y, s) in ((20.32, 182.88, 'BATTERY / BALANCE INPUT'), (20.32, 63.5, 'POWER PATH  (B- -> SHUNT -> DSG FETs -> CHG FETs -> P-)'),
                  (106.68, 182.88, 'BQ76920 MONITOR / PROTECTION AFE'), (172.72, 182.88, 'SUPERVISOR MCU + STATUS'), (241.3, 139.7, 'ALARM BUZZER')):
    T(pl, x, y, s, 2.54, 97)
inst = ET.SubElement(sheet, 'instances')
ET.SubElement(inst, 'instance', {'part': 'FRAME1', 'gate': 'G$1', 'x': '0', 'y': '0'})
for (nm, (ln, dsn, dvn), val, at, sp, bp, pn) in P:
    gname = devinfo(ln, dsn, dvn)[0]
    a = {'part': nm, 'gate': gname, 'x': str(sp[0]), 'y': str(sp[1])}
    if sp[2] != 'R0': a['rot'] = sp[2]
    ET.SubElement(inst, 'instance', a)
ET.SubElement(sheet, 'busses')
ns = ET.SubElement(sheet, 'nets')
for net, segs in nets.items():
    ne = ET.SubElement(ns, 'net', {'name': net, 'class': NCLASS[net]})
    for s in segs:
        se = ET.SubElement(ne, 'segment')
        for (pa, gt, pin) in s['pinrefs']: ET.SubElement(se, 'pinref', {'part': pa, 'gate': gt, 'pin': pin})
        for (a, b, c, d) in s['wires']:
            ET.SubElement(se, 'wire', {'x1': str(a), 'y1': str(b), 'x2': str(c), 'y2': str(d), 'width': '0.1524', 'layer': '91'})
        for (x, y, rot) in s['labels']:
            ET.SubElement(se, 'label', {'x': str(x), 'y': str(y), 'size': '1.27', 'layer': '95', 'rot': rot})
ET.ElementTree(sroot).write(os.path.join(OUT, 'Robot_BMS.sch'), encoding='utf-8', xml_declaration=True)

# ======================= board =======================
broot, bdr = base()
B = ET.SubElement(bdr, 'board')
bp_ = ET.SubElement(B, 'plain')
R_C = 2.0
def outline():
    # rounded-corner outline on layer 20
    pts = [(R_C, 0, BW - R_C, 0), (BW, R_C, BW, BH - R_C), (BW - R_C, BH, R_C, BH), (0, BH - R_C, 0, R_C)]
    for (a, b, c, d) in pts: W(bp_, a, b, c, d, 0, 20)
    for (a, b, c, d) in ((BW - R_C, 0, BW, R_C), (BW, BH - R_C, BW - R_C, BH), (R_C, BH, 0, BH - R_C), (0, R_C, R_C, 0)):
        W(bp_, a, b, c, d, 0, 20, curve=90)
outline()
for (x, y) in HOLES:
    ET.SubElement(bp_, 'hole', {'x': str(x), 'y': str(y), 'drill': '2.7'})
    ET.SubElement(bp_, 'circle', {'x': str(x), 'y': str(y), 'radius': '2.6', 'width': '0.2', 'layer': '21'})
SILK = [(4.5, 13.0, 'B-', 1.4), (49.5, 13.2, 'P-', 1.4), (49.5, 23.6, 'P+', 1.4)]
for (x, y, t, s) in SILK: T(bp_, x, y, t, s, 21, 'center', font='vector', ratio=15)
T(bp_, 1.2, 21.6, 'BAL', 1.0, 21, font='vector', ratio=12)
T(bp_, 3.5, 36.0, 'NTC', 0.9, 21, font='vector', ratio=12)
T(bp_, 19.2, 43.0, 'WAKE', 0.9, 21, 'center', font='vector', ratio=12)
T(bp_, 30.0, 43.2, 'UPDI / UART', 0.8, 21, 'center', font='vector', ratio=12)
T(bp_, 39.2, 42.6, 'OK', 0.8, 21, 'center', font='vector', ratio=12)
T(bp_, 43.2, 42.6, 'FAULT', 0.8, 21, 'center', font='vector', ratio=12)
T(bp_, 27.0, 1.2, 'ROBOT BMS 3S  REV A', 1.1, 21, 'bottom-center', font='vector', ratio=12)
# bottom-side title
T(bp_, 27.0, 33.0, 'ROBOT BATTERY MANAGEMENT SYSTEM', 1.6, 22, 'center', rot='MR0', font='vector', ratio=12)
T(bp_, 27.0, 30.0, 'BQ76920 + ATtiny1614  |  3S  |  REV A', 1.2, 22, 'center', rot='MR0', font='vector', ratio=12)
T(bp_, 27.0, 27.4, 'AI-ASSISTED DESIGN - NOT TESTED', 1.0, 22, 'center', rot='MR0', font='vector', ratio=12)

bl = ET.SubElement(B, 'libraries')
for ln in used:
    e = build_lib(ln, board=True)
    if e is not None: bl.append(e)
ET.SubElement(B, 'attributes'); ET.SubElement(B, 'variantdefs')
cls = ET.SubElement(B, 'classes')
ET.SubElement(cls, 'class', {'number': '0', 'name': 'default', 'width': '0.254', 'drill': '0'})
ET.SubElement(cls, 'class', {'number': '1', 'name': 'supply', 'width': '0.3', 'drill': '0'})
ET.SubElement(cls, 'class', {'number': '2', 'name': 'power', 'width': '0.6', 'drill': '0'})
dr = ET.SubElement(B, 'designrules', {'name': 'robot_bms'})
for k, v in (('mdWireWire', '0.2mm'), ('mdWirePad', '0.2mm'), ('mdWireVia', '0.2mm'), ('mdPadPad', '0.2mm'), ('mdPadVia', '0.2mm'), ('mdViaVia', '0.2mm'),
             ('mdSmdPad', '0.2mm'), ('mdSmdVia', '0.2mm'), ('mdSmdSmd', '0.2mm'), ('msWidth', '0.2mm'), ('msDrill', '0.3mm'), ('rlMinViaOuter', '0.15mm'),
             ('mdCopperDimension', '0.3mm'), ('mdDrill', '0.25mm'), ('layerSetup', '(1*16)'), ('mtCopper', '0.07mm 0.07mm'), ('mtIsolate', '1.5mm'),
             ('rvViaOuter', '0.25'), ('rvViaInner', '0.25'), ('rlMinViaInner', '0.15mm'), ('rlMaxViaInner', '0.5mm'), ('rlMaxViaOuter', '0.5mm')):
    ET.SubElement(dr, 'param', {'name': k, 'value': v})
# autorouter: make the bottom layer expensive so it stays mostly a solid ground pour
ar = ET.SubElement(B, 'autorouter')
_def = ET.SubElement(ar, 'pass', {'name': 'Default'})
for k, v in (('RoutingGrid', '50mil'), ('AutoGrid', '1'), ('Efforts', '0'), ('TopRouterVariant', '1'), ('tpViaShape', 'round'),
             ('PrefDir.1', 'a'), ('PrefDir.16', 'a'), ('cfVia', '8'), ('cfNonPref', '5'), ('cfChangeDir', '2'), ('cfOrthStep', '2'),
             ('cfDiagStep', '3'), ('cfExtdStep', '0'), ('cfBonusStep', '1'), ('cfMalusStep', '1'), ('cfPadImpact', '4'), ('cfSmdImpact', '4'),
             ('cfBusImpact', '0'), ('cfHugging', '3'), ('cfAvoid', '4'), ('cfPolygon', '10'), ('cfBase.1', '0'), ('cfBase.16', '8'),
             ('mnVias', '20'), ('mnSegments', '9999'), ('mnExtdSteps', '9999'), ('mnRipupLevel', '10'), ('mnRipupSteps', '100'), ('mnRipupTotal', '100')):
    ET.SubElement(_def, 'param', {'name': k, 'value': v})
for nm, extra in (('Follow-me', ()), ('Busses', (('cfNonPref', '4'), ('cfBusImpact', '4'), ('cfHugging', '0'), ('mnVias', '0'))), ('Route', ()),
                  ('Optimize1', (('cfVia', '99'), ('cfExtdStep', '10'), ('cfHugging', '1'), ('mnExtdSteps', '1'), ('mnRipupLevel', '0'))),
                  ('Optimize2', (('cfNonPref', '0'), ('cfChangeDir', '6'), ('cfExtdStep', '0'), ('cfBonusStep', '2'), ('cfMalusStep', '2'), ('cfPadImpact', '2'), ('cfSmdImpact', '2'), ('cfHugging', '0'), ('mnExtdSteps', '15'), ('mnRipupLevel', '0')))):
    p_ = ET.SubElement(ar, 'pass', {'name': nm, 'refer': 'Default', 'active': 'yes'})
    for k, v in extra: ET.SubElement(p_, 'param', {'name': k, 'value': v})
els = ET.SubElement(B, 'elements')
padsig = {}
PADPOS = {}
PADRECT = {}
def pkg_el(ln, pkgname):
    return find(lib(ln)[1], 'package', pkgname)
for (nm, (ln, dsn, dvn), val, at, sp, bp, pn) in P:
    gname, pins, con, pkg, p3 = devinfo(ln, dsn, dvn)
    a = {'name': nm, 'library': ln, 'package': pkg, 'value': val, 'x': str(bp[0]), 'y': str(bp[1])}
    if lib_urn(ln): a['library_urn'] = lib_urn(ln)
    if p3: a['package3d_urn'] = p3
    if bp[2] != 'R0': a['rot'] = bp[2]
    e = ET.SubElement(els, 'element', a)
    allat = inherited(nm, ln, dsn, dvn); allat.update(at)
    for k, v in allat.items(): ET.SubElement(e, 'attribute', {'name': k, 'value': v, 'x': str(bp[0]), 'y': str(bp[1]), 'size': '1.27', 'layer': '27', 'display': 'off'})
    for pin, net in pn.items():
        for pad in con[pin]: padsig.setdefault(net, []).append((nm, pad))
    pe = pkg_el(ln, pkg)
    for c in pe:
        if c.tag in ('smd', 'pad'):
            dx, dy = rotv(float(c.get('x')), float(c.get('y')), bp[2])
            PADPOS[(nm, c.get('name'))] = (bp[0] + dx, bp[1] + dy)
            if c.tag == 'smd':
                w, h = float(c.get('dx')), float(c.get('dy'))
                if (float(c.get('rot', 'R0').lstrip('R') or 0) + float(bp[2].lstrip('MR') or 0)) % 180 == 90: w, h = h, w
            else:
                w = h = float(c.get('diameter') or float(c.get('drill')) * 1.8)
            PADRECT[(nm, c.get('name'))] = (bp[0] + dx, bp[1] + dy, w / 2, h / 2, c.tag)
# ---- power polygons and stitching vias
E = 0.7   # inset from board edge
def chamf(pts, c=2.2):
    # cut polygon vertices that sit in a rounded board corner
    out = []; n = len(pts)
    for i, (x, y) in enumerate(pts):
        if (x < 3 or x > BW - 3) and (y < 3 or y > BH - 3):
            for (qx, qy) in (pts[i - 1], pts[(i + 1) % n]):
                d = math.hypot(qx - x, qy - y)
                out.append((round(x + (qx - x) * c / d, 3), round(y + (qy - y) * c / d, 3)))
        else: out.append((x, y))
    return out
_GND = [(E, E), (13.0, E), (13.0, 7.0), (7.6, 7.0), (7.6, 17.4), (E, 17.4)]
_NSH = [(14.2, E), (19.4, E), (19.4, 17.4), (8.8, 17.4), (8.8, 9.8), (14.2, 9.8)]
_DRN = [(20.6, E), (38.4, E), (38.4, 17.4), (20.6, 17.4)]
_PKN = [(39.6, E), (BW - E, E), (BW - E, 14.6), (46.8, 14.6), (46.8, 16.6), (39.6, 16.6)]
POLY = {
  'GND':    [('1', 1, chamf(_GND)), ('16', 1, chamf(_GND)),
             ('16', 3, chamf([(E, E), (BW - E, E), (BW - E, BH - E), (E, BH - E)])),
             ('1', 3, chamf([(E, 20.6), (BW - E, 20.6), (BW - E, BH - E), (E, BH - E)]))],
  'NSHUNT': [('1', 1, _NSH), ('16', 1, _NSH)],
  'DRAIN':  [('1', 1, _DRN), ('16', 1, _DRN)],
  'PACKN':  [('1', 1, chamf(_PKN)), ('16', 1, chamf(_PKN))],
  'VBAT':   [('1', 1, [(44.2, 17.8), (BW - E, 17.8), (BW - E, 23.0), (44.2, 23.0)])],
}
VIAS = {
  'GND': [(7.0, 1.5), (9.5, 1.5), (12.0, 1.5), (12.2, 3.6), (9.0, 3.8), (6.5, 4.2), (1.5, 13.2), (4.5, 13.4), (6.8, 13.4)],
  'NSHUNT': [(14.8, 1.5), (14.8, 4.5), (14.8, 8.5), (14.8, 12.0), (10.0, 14.5), (12.5, 14.5), (10.0, 16.6)],
  'DRAIN': [(29.6, 2.0), (29.6, 4.5), (29.6, 7.0), (29.6, 9.4), (24.5, 9.1), (34.5, 9.1)],
  'PACKN': [(44.5, 4.0), (44.5, 8.0), (44.5, 12.0), (47.0, 13.6), (52.6, 13.8), (52.6, 5.5), (44.0, 1.5), (47.5, 1.5)],
}
# REGSRC (U1 pin 9) sits between fine-pitch pins: fan it out to a via so the router can reach it on the bottom
_r = PADPOS[('U1', '9')]
PREWIRE = {'VBAT': [(round(_r[0], 3), round(_r[1], 3), 19.7, round(_r[1], 3), 0.3)]}
VIAS['VBAT'] = [(19.7, round(_r[1], 3))]
_g = PADPOS[('U1', '3')]   # VSS: same treatment, stub to a ground via
PREWIRE['GND'] = [(round(_g[0], 3), round(_g[1], 3), 19.7, round(_g[1], 3), 0.3)]
# bottom-layer link from the VSS via westward to R4's ground fan-out via, clear of the U1 body (placed before autorouting
# so the router keeps this ground path open instead of boxing the via in)
BOTWIRE = {'GND': [(19.7, round(_g[1], 3), 16.7, 33.62), (16.7, 33.62, 13.963, 33.62)]}
VIAS['GND'] = VIAS['GND'] + [(19.7, round(_g[1], 3))]
# ---- GND fan-out: every small-signal GND pad on top gets a short stub to a via into the bottom GND pour,
# so ground does not depend on the autorouter finding a path through the dense AFE/MCU area
PADNET = {k: n for n, lst in padsig.items() for k in lst}
def _rect_d(px, py, r):
    cx, cy, hw, hh = r[:4]
    return math.hypot(max(abs(px - cx) - hw, 0), max(abs(py - cy) - hh, 0))
def _seg_rect_d(x1, y1, x2, y2, r):
    return min(_rect_d(x1 + (x2 - x1) * t / 20, y1 + (y2 - y1) * t / 20, r) for t in range(21))
FAN_VR, CLR = 0.3, 0.3          # fan-out via radius (0.6 mm pad, 0.3 mm drill) and required clearance
_allvias = [(x, y, 0.55) for n in VIAS for (x, y) in VIAS[n]]
FANOUT = []
for (el, pad), net in sorted(PADNET.items()):
    if net != 'GND' or PADRECT[(el, pad)][4] != 'smd': continue
    cx, cy, hw, hh, _ = PADRECT[(el, pad)]
    if cy < 19.5 or el in ('J3',): continue
    best = None
    for d in (0.0, 0.3, 0.6, 0.9, 1.2):
        for ang in range(0, 360, 45):
            ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            vx, vy = cx + ux * (hw + FAN_VR + 0.3 + d), cy + uy * (hh + FAN_VR + 0.3 + d)
            if not (1.5 < vx < BW - 1.5 and 20.5 < vy < BH - 1.5): continue
            ok = _rect_d(vx, vy, PADRECT[(el, pad)]) >= FAN_VR + 0.3   # keep the via off its own pad (SMD-via rule)
            for k, r in PADRECT.items():
                if not ok: break
                if PADNET.get(k) == 'GND':
                    if k != (el, pad) and _rect_d(vx, vy, r) < FAN_VR + 0.25: ok = False
                    continue
                if _rect_d(vx, vy, r) < FAN_VR + CLR or _seg_rect_d(cx, cy, vx, vy, r) < 0.15 + CLR: ok = False; break
            if ok:
                for (x, y, rr) in _allvias + [(f[2], f[3], FAN_VR) for f in FANOUT]:
                    if math.hypot(vx - x, vy - y) < rr + FAN_VR + CLR: ok = False; break
            if ok: best = (round(vx, 3), round(vy, 3)); break
        if best: break
    if best: FANOUT.append((el, pad, best[0], best[1], round(cx, 3), round(cy, 3)))
    else: print('no GND fan-out for', el, pad)
_r4 = [f for f in FANOUT if f[0] == 'R4'][0]
BOTWIRE['GND'] = [(19.7, round(_g[1], 3), 16.7, round(_r4[3], 3)), (16.7, round(_r4[3], 3), _r4[2], _r4[3])]
sg = ET.SubElement(B, 'signals')
for net in sorted(padsig):
    s = ET.SubElement(sg, 'signal', {'name': net, 'class': NCLASS[net]})
    for (el, pad) in padsig[net]: ET.SubElement(s, 'contactref', {'element': el, 'pad': pad})
    for (layer, rank, pts) in POLY.get(net, []):
        pg = ET.SubElement(s, 'polygon', {'width': '0.3', 'layer': layer, 'isolate': '0.3', 'thermals': 'no' if net != 'GND' or rank == 1 else 'yes', 'orphans': 'no', 'rank': str(rank)})
        for (x, y) in pts: ET.SubElement(pg, 'vertex', {'x': str(x), 'y': str(y)})
    for (x1, y1, x2, y2, w) in PREWIRE.get(net, []):
        ET.SubElement(s, 'wire', {'x1': str(x1), 'y1': str(y1), 'x2': str(x2), 'y2': str(y2), 'width': str(w), 'layer': '1'})
    for (x1, y1, x2, y2) in BOTWIRE.get(net, []):
        ET.SubElement(s, 'wire', {'x1': str(x1), 'y1': str(y1), 'x2': str(x2), 'y2': str(y2), 'width': '0.3', 'layer': '16'})
    if net == 'GND':
        for (el, pad, vx, vy, cx, cy) in FANOUT:
            ET.SubElement(s, 'wire', {'x1': str(cx), 'y1': str(cy), 'x2': str(vx), 'y2': str(vy), 'width': '0.3', 'layer': '1'})
            ET.SubElement(s, 'via', {'x': str(vx), 'y': str(vy), 'extent': '1-16', 'drill': '0.3', 'diameter': '0.6'})
    for (x, y) in VIAS.get(net, []):
        ET.SubElement(s, 'via', {'x': str(x), 'y': str(y), 'extent': '1-16', 'drill': '0.6', 'diameter': '1.1'})
ET.ElementTree(broot).write(os.path.join(OUT, 'Robot_BMS.brd'), encoding='utf-8', xml_declaration=True)

# ======================= placement check / preview =======================
import json
BOX = {}
for (nm, (ln, dsn, dvn), val, at, sp, bp, pn) in P:
    pkg = devinfo(ln, dsn, dvn)[3]; pe = pkg_el(ln, pkg)
    xs, ys = [], []
    for c in pe:
        if c.tag == 'smd':
            x, y, dx, dy = float(c.get('x')), float(c.get('y')), float(c.get('dx')), float(c.get('dy'))
            xs += [x - dx/2, x + dx/2]; ys += [y - dy/2, y + dy/2]
        elif c.tag == 'pad':
            x, y = float(c.get('x')), float(c.get('y')); d = float(c.get('diameter') or float(c.get('drill')) * 1.8)
            xs += [x - d/2, x + d/2]; ys += [y - d/2, y + d/2]
        elif c.tag == 'wire' and c.get('layer') in ('21', '51', '39'):
            xs += [float(c.get('x1')), float(c.get('x2'))]; ys += [float(c.get('y1')), float(c.get('y2'))]
        elif c.tag == 'circle' and c.get('layer') in ('21', '51', '39'):
            r = float(c.get('radius')); xs += [float(c.get('x')) - r, float(c.get('x')) + r]; ys += [float(c.get('y')) - r, float(c.get('y')) + r]
    pts = [rotv(x, y, bp[2]) for x in (min(xs), max(xs)) for y in (min(ys), max(ys))]
    BOX[nm] = (bp[0] + min(p[0] for p in pts), bp[1] + min(p[1] for p in pts), bp[0] + max(p[0] for p in pts), bp[1] + max(p[1] for p in pts))
issues = []
names = list(BOX)
for i in range(len(names)):
    a = BOX[names[i]]
    if a[0] < 0.3 or a[1] < 0.3 or a[2] > BW - 0.3 or a[3] > BH - 0.3: issues.append(('edge', names[i], [round(v, 2) for v in a]))
    for (hx, hy) in HOLES:
        if a[0] - 2.6 < hx < a[2] + 2.6 and a[1] - 2.6 < hy < a[3] + 2.6: issues.append(('hole', names[i], (hx, hy)))
    for j in range(i + 1, len(names)):
        b = BOX[names[j]]
        if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]: issues.append(('overlap', names[i], names[j]))
json.dump({'box': BOX, 'pads': {'%s.%s' % k: v for k, v in PADPOS.items()}, 'padsig': padsig}, open(os.path.join(OUT, 'layout_debug.json'), 'w'))
print('issues', len(issues)); [print(' ', x) for x in issues]
print('nets', len(padsig))
