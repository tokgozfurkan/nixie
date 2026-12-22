import sys, os, uuid
sys.path.insert(0, os.path.dirname(__file__))
import gensheet as g
import draw as d

V3 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
g.PROJ_LIBS['nixie_v3'] = os.path.join(V3, 'nixie_v3.kicad_sym')
ROOT = 'd39cdb75-b991-4f97-926d-f038fb7cb99a'
PWR_SHEET, SIG_SHEET = 'a1f0c0de-0001-4b6e-9a3e-5e7a1c0d0001', 'a1f0c0de-0002-4b6e-9a3e-5e7a1c0d0002'
PWR_FILE_UUID, SIG_FILE_UUID = 'b2f0c0de-0001-4b6e-9a3e-5e7a1c0d0001', 'b2f0c0de-0002-4b6e-9a3e-5e7a1c0d0002'

R1206 = 'Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder'
R0603 = 'Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder'
R0805 = 'Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder'
R2512 = 'Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder'
C1206 = 'Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder'
C1210 = 'Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder'
C0603 = 'Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder'

OWN, JLC, HAND = 'Owned stock (hand-solder)', 'JLCPCB', 'Hand-sourced'
SPEC = {}
def S(refs, lcsc, mpn, src):
    for r in (refs if isinstance(refs, list) else [refs]):
        SPEC[r] = {'LCSC': lcsc, 'MPN': mpn, 'Source': src}
rng = lambda p, a, b: [f'{p}{i}' for i in range(a, b + 1)]
# JLCPCB basic parts (no per-part fee)
S(['R5', 'R9', 'R12'] + rng('R', 29, 36), 'C17902', '1206W4F1002T5E', JLC)
S(rng('R', 43, 48), 'C17927', '1206W4F1004T5E', JLC); S('R49', 'C31850', '0603WAF2202T5E', JLC); S('C27', 'C57112', '0603B103K500NT', JLC)
S('R50', 'C21190', '0603 1k 1%', JLC); S('D5', 'C2297', 'KT-0805G', JLC)
S('C28', 'C14663', 'CC0603KRX7R9BB104', JLC); S('SW1', 'C720477', 'TS-1088-AR02016', JLC)
S(['C1', 'C2', 'C3', 'C5', 'C15', 'C16', 'C17', 'C20', 'C23'], 'C24497', 'CL31B104KBCNNNC', JLC)
S(['C6', 'C8'], 'C1729', '0805 22nF X7R', JLC); S('C7', 'C1790', '0805 100pF C0G', JLC)
S(['R7', 'R41'], 'C17733', '0805W8F5103T5E', JLC + ' (preferred)'); S('R8', 'C22961', '0603WAF2203T5E', JLC); S(['R11', 'R42'], 'C17958', '1206 22R 1%', JLC); S('C24', 'C76654', 'C3216C0G2J221JT000N', 'Hand-solder (buy from LCSC)')
S('C4', 'C13585', 'CL31A106KBHNNNE', JLC); S('C25', 'C15850', 'CL21A106KAYNNNE', JLC); S('C26', 'C14663', 'CC0603KRX7R9BB104', JLC); S(['C11', 'C12', 'C13', 'C14', 'C22'], 'C12891', 'CL31A226KAHNNNE', JLC)
S(['C18', 'C19'], 'C1653', 'CL10C220JB8NNNC', JLC); S(['R13', 'R17', 'R19'], 'C21190', '0603 1k 1%', JLC)
S('D3', 'C2286', 'KT-0603R', JLC); S('D4', 'C81598', '1N4148W', JLC)
S(['R3', 'R20'] + rng('R', 25, 28), 'C17900', '1206W4F1003T5E', JLC); S('R4', 'C4410', '1206W4F1001T5E', JLC); S(['R15', 'R16'] + rng('R', 21, 24) + rng('R', 37, 40), 'C17936', '1206W4F4701T5E', JLC)
S('R18', 'C17901', '1206W4F1000T5E', JLC); S(['R1', 'R2'], 'C27834', '0805 5.1k', JLC); S('D1', 'C7420377', 'SMBJ6.5CA', JLC)
S('Y2', 'C32346', 'Q13FC13500004', JLC)
# JLCPCB preferred (no fee) / extended (fee)
S(rng('Q', 2, 5), 'C20069138', 'MMBTA42', JLC + ' (preferred)'); S(rng('Q', 6, 9), 'C20069146', 'MMBTA92', JLC + ' (preferred)')
S('U3', 'C14877', 'ATMEGA328P-AU', OWN)   # owned stock: ATmega328P-AU or 328PB-AU, see README
S('J1', 'C32713014', 'TYPE-C 16P LTH15.0 143', 'Hand-solder (buy from LCSC)'); S('F1', 'C126818', '1206L110THYR', 'Hand-solder (buy from LCSC)')   # J1 15 mm tall: mouth level with the inside of the case's back cover
S('U1', 'C84681', 'CH340C', 'Hand-solder (buy from LCSC)'); S('U4', 'C22396389', 'PCF8563T(UMW)', 'Hand-solder (buy from LCSC)')
# owned stock, hand-soldered
S('U2', 'C117124', 'LT3757', OWN); S('T1', 'C7938441', 'Coilcraft DA2032-AL', OWN); S('Q1', 'C67277', 'IRLR3110ZTRPBF', OWN)
S('D2', 'C962640', 'RFN1LAM6STR', OWN); S('R10', 'C7467448', 'FRL2512JR020TS', OWN); S(['C9', 'C10'], 'C976240', 'FM31X224K251EEG', OWN)
S('R6', 'C229316', 'AC1206FR-07140KL', OWN); S('U5', '', 'K155ID1 (in a DIP-16 socket)', OWN); S('Y1', 'C5265724', 'HY16M49SOB2T02', OWN)
# bought separately
S(rng('N', 1, 4), '', 'IN-12A', HAND); S('C21', '', 'EECS0HD224H 0.22F 5.5V coin supercap, H type, D10.5x6, 10mm pitch', HAND)
S('J2', 'C42431837', 'PH2.54-2X3P-H25', 'Hand-solder (buy from LCSC)')
# J3: no connector (no height for one under the case panel). A 6-way 2.54 mm lead (S108520017, 30 cm, housings both
# ends) is cut at one end; its housing goes on the receiver's 6 pins, 4 wires are soldered flat into J3's holes.
S('J3', 'C385827', 'S108520017 (6-way lead, one housing cut off)', 'Hand-solder (buy from LCSC)'); S(['TP1', 'TP2', 'TP3', 'TP4', 'TP5', 'TP6'], '', 'test pad', 'PCB only')
S('R51', 'C280031', 'CR-06JL7----0R', OWN)   # fit after HV bring-up (README)
C0805 = 'Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder'


def part(sh, lib, ref, x, y, val, fp, rot=0, **kw):
    return sh.part(lib, ref, x, y, val, fp, rot=rot, fields=SPEC.get(ref), **kw)

def Rs(sh, ref, x, y, val, fp=R1206, rot=0):
    return part(sh, 'Device:R', ref, x, y, val, fp, rot)

def Cs(sh, ref, x, y, val, fp=C1206, rot=0, lib='Device:C'):
    return part(sh, lib, ref, x, y, val, fp, rot)


# =============================================================== POWER SHEET
P = d.Sheet(os.path.join(V3, 'power.kicad_sch'), 'nixie-v3', f'/{ROOT}/{PWR_SHEET}', 'A3', PWR_FILE_UUID)
J1 = part(P, 'Connector:USB_C_Receptacle_USB2.0_16P', 'J1', 38.1, 101.6, 'USB-C 16P', 'nixie_v3:USB_C_Receptacle_SHOUHAN_TYPE-C-16P-LTH10.5_Vertical')
P.wire(J1.p('A7'), (58.42, 99.06), (60.96, 99.06)); P.wire(J1.p('B7'), (58.42, 101.6), (58.42, 99.06)); P.label('USB_DM', 60.96, 99.06, 0, True)
P.wire(J1.p('A6'), (58.42, 104.14), (60.96, 104.14)); P.wire(J1.p('B6'), (58.42, 106.68), (58.42, 104.14)); P.label('USB_DP', 60.96, 104.14, 0, True)
P.nc(J1, 'A8', 'B8')
P.power('GND', 38.1, 124.46); P.wire(J1.p('SH'), (38.1, 124.46))
R1 = Rs(P, 'R1', 91.44, 99.06, '5.1k', R0805); P.wire(J1.p('A5'), (91.44, 91.44), R1.p('1')); P.gnd(R1, '2')
R2 = Rs(P, 'R2', 78.74, 99.06, '5.1k', R0805); P.wire(J1.p('B5'), (78.74, 93.98), R2.p('1')); P.gnd(R2, '2')
F1 = part(P, 'Device:Polyfuse', 'F1', 85.09, 86.36, '1.1A hold', 'Fuse:Fuse_1206_3216Metric', rot=90)
P.wire(J1.p('A4'), (71.12, 86.36), F1.p('1')); P.power('PWR_FLAG', 71.12, 86.36); P.label('VBUS', 63.5, 86.36, 0)
P.wire(F1.p('2'), (101.6, 86.36), (119.38, 86.36), (127.0, 86.36), (134.62, 86.36))
D1 = part(P, 'Device:D_TVS', 'D1', 101.6, 90.17, 'SMBJ6.5CA', 'Diode_SMD:D_SMB', rot=90); P.gnd(D1, '1')
C4 = Cs(P, 'C4', 119.38, 90.17, '10uF'); P.gnd(C4, '2')
P.power('PWR_FLAG', 127.0, 86.36); P.power('+5V', 134.62, 86.36)
P.power('GND', 147.32, 93.98); P.power('PWR_FLAG', 147.32, 93.98)

U2 = part(P, 'nixie_v3:LT3757', 'U2', 190.5, 152.4, 'LT3757', 'nixie_v3:MSOP-10-1EP_LT3757_HandSolder')
P.wire(U2.p('10'), (170.18, 142.24)); P.wire(U2.p('8'), (170.18, 147.32), (170.18, 142.24)); P.wire((170.18, 142.24), (170.18, 134.62), (170.18, 132.08)); P.power('+5V', 170.18, 132.08)
P.wire((170.18, 134.62), (160.02, 134.62), (149.86, 134.62))
C26 = Cs(P, 'C26', 160.02, 138.43, '100nF', C0603); C25 = Cs(P, 'C25', 149.86, 138.43, '10uF', C0805)
P.gnd(C26, '2'); P.gnd(C25, '2')
R4 = Rs(P, 'R4', 148.59, 152.4, '1k', rot=90); R3 = Rs(P, 'R3', 154.94, 156.21, '100k')
P.wire(U2.p('9'), (154.94, 152.4), R4.p('2')); P.gnd(R3, '2'); P.label('HV_SHDN', 165.1, 152.4, 0); P.lab(R4, '1', 'HV_EN', glob=True, L=5.08)
C5 = Cs(P, 'C5', 144.78, 182.88, '100nF'); P.wire(U2.p('3'), (162.56, 157.48), (162.56, 175.26), (144.78, 175.26), C5.p('1')); P.gnd(C5, '2')
R6 = Rs(P, 'R6', 157.48, 182.88, '140k'); P.wire(U2.p('4'), (165.1, 162.56), (165.1, 177.8), (157.48, 177.8), R6.p('1')); P.gnd(R6, '2')
C7 = Cs(P, 'C7', 180.34, 176.53, '100pF', C0805); P.wire(U2.p('1'), (170.18, 167.64), (170.18, 172.72)); P.gnd(C7, '2')
R5 = Rs(P, 'R5', 170.18, 176.53, '10k'); C6 = Cs(P, 'C6', 170.18, 184.15, '22nF', C0805); P.wire((170.18, 172.72), C7.p('1')); P.gnd(C6, '2')
P.wire(U2.p('5'), U2.p('11')); P.gnd(U2, '11')
Q1 = part(P, 'Transistor_FET:Q_NMOS_GDS', 'Q1', 218.44, 142.24, 'IRLR3110Z', 'Package_TO_SOT_SMD:TO-252-2')
P.wire(U2.p('7'), Q1.p('1'))
R11 = Rs(P, 'R11', 215.9, 152.4, '22', rot=90); C8 = Cs(P, 'C8', 208.28, 156.21, '22nF', C0805)
P.wire(U2.p('6'), (208.28, 152.4), R11.p('1')); P.gnd(C8, '2')
R10 = Rs(P, 'R10', 220.98, 156.21, '20m', R2512); P.wire(R11.p('2'), (220.98, 152.4)); P.wire(Q1.p('3'), (220.98, 152.4)); P.gnd(R10, '2')
R9 = Rs(P, 'R9', 238.76, 171.45, '10k'); R8 = Rs(P, 'R8', 238.76, 163.83, '220k', R0603); R7 = Rs(P, 'R7', 238.76, 156.21, '510k', R0805)
R41 = Rs(P, 'R41', 238.76, 148.59, '510k', R0805)
P.wire(U2.p('2'), (238.76, 167.64)); P.gnd(R9, '2'); P.lab(R41, '1', 'HV_RAW')   # divider stays on the supply side of the R51 link
T1 = part(P, 'nixie_v3:DA2032-AL', 'T1', 246.38, 119.38, 'DA2032-AL', 'nixie_v3:DA2032')
P.wire(T1.p('10'), T1.p('9')); P.wire(T1.p('9'), T1.p('8')); P.wire(T1.p('8'), T1.p('7'))
P.wire(T1.p('10'), (228.6, 101.6)); P.power('+5V', 228.6, 101.6)
P.wire(T1.p('6'), T1.p('5')); P.wire(T1.p('5'), T1.p('4')); P.wire(T1.p('4'), T1.p('3'))
P.wire(T1.p('3'), (220.98, 132.08), Q1.p('2')); P.wire((220.98, 132.08), (220.98, 128.27))
R42 = Rs(P, 'R42', 217.17, 128.27, '22', rot=90); C24 = Cs(P, 'C24', 205.74, 128.27, '220pF 630V', rot=90); P.wire(R42.p('1'), C24.p('2'))
P.wire(C24.p('1'), (196.85, 128.27), (196.85, 133.35)); P.power('GND', 196.85, 133.35)
for i, x in enumerate([190.5, 200.66, 210.82, 220.98]):
    c = Cs(P, f'C{11 + i}', x, 111.76, '22uF'); P.vcc(c, '1'); P.gnd(c, '2')
D2 = part(P, 'Device:D', 'D2', 271.78, 114.3, 'RFN1LAM6S', 'Diode_SMD:D_SOD-128', rot=180)
P.wire(T1.p('12'), D2.p('2')); P.gnd(T1, '1')
P.wire(D2.p('1'), (281.94, 114.3), (299.72, 114.3), (312.42, 114.3), (320.04, 114.3), (327.66, 114.3))
C9 = Cs(P, 'C9', 281.94, 118.11, '220nF 250V'); C10 = Cs(P, 'C10', 299.72, 118.11, '220nF 250V'); P.gnd(C9, '2'); P.gnd(C10, '2')
P.label('HV_RAW', 320.04, 114.3, 0)
# R51: 0R link from the supply to the display's +200V. Left out for flyback bring-up (the feedback divider R41 is on the
# supply side, so the output stays regulated) and to isolate a fault in the anode switches.
R51 = Rs(P, 'R51', 312.42, 110.49, '0')
P.wire(R51.p('1'), (312.42, 104.14), (325.12, 104.14)); P.power('+200V', 312.42, 104.14); P.power('PWR_FLAG', 325.12, 104.14, rot=180)
part(P, 'Connector:TestPoint', 'TP1', 327.66, 114.3, 'HV', 'TestPoint:TestPoint_Pad_D1.5mm', in_bom=False)
# scope ground points beside the flyback (probe-tip ground springs): TP4 south of Q1, TP5 west of R11
for i, x in ((4, 337.82), (5, 345.44)):
    t = part(P, 'Connector:TestPoint', f'TP{i}', x, 124.46, 'GND', 'TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm', in_bom=False); P.gnd(t, '1')
P.text('USB INPUT', 25.4, 71.12, 2.5); P.text('HV SUPPLY', 157.48, 78.74, 2.5)
pj, pp, pt = P.render()

# ============================================================== SIGNAL SHEET
G = d.Sheet(os.path.join(V3, 'signal.kicad_sch'), 'nixie-v3', f'/{ROOT}/{SIG_SHEET}', 'A2', SIG_FILE_UUID)
# --- USB serial
U1 = part(G, 'Interface_USB:CH340C', 'U1', 63.5, 76.2, 'CH340C', 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm')
G.lab(U1, '5', 'USB_DP', glob=True, L=5.08); G.lab(U1, '6', 'USB_DM', glob=True, L=5.08)
C1 = Cs(G, 'C1', 43.18, 59.69, '100nF')
G.wire(U1.p('16'), (60.96, 55.88), (60.96, 53.34)); G.wire((60.96, 55.88), C1.p('1')); G.power('+5V', 60.96, 53.34); G.gnd(C1, '2')
C2 = Cs(G, 'C2', 81.28, 54.61, '100nF'); G.wire(U1.p('4'), (63.5, 50.8), C2.p('1')); G.gnd(C2, '2')
G.lab(U1, '2', 'MCU_RXD', L=5.08); G.lab(U1, '3', 'MCU_TXD', L=5.08)
C3 = Cs(G, 'C3', 81.28, 83.82, '100nF', rot=90); G.wire(U1.p('13'), C3.p('1'))
R12 = Rs(G, 'R12', 87.63, 80.01, '10k'); G.wire(C3.p('2'), R12.p('2'), (95.25, 83.82)); G.label('MCU_RESET', 95.25, 83.82, 0); G.vcc(R12, '1')
TP2 = part(G, 'Connector:TestPoint', 'TP2', 35.56, 99.06, 'TP +5V', 'TestPoint:TestPoint_Pad_D1.5mm', rot=180, in_bom=False); G.vcc(TP2, '1')
TP3 = part(G, 'Connector:TestPoint', 'TP3', 45.72, 96.52, 'TP GND', 'TestPoint:TestPoint_Pad_D1.5mm', in_bom=False); G.gnd(TP3, '1')
G.nc(U1, '7', '8', '9', '10', '11', '12', '14', '15'); G.gnd(U1, '1')
# --- MCU with crystal, OE pull-up, MSF connector, LED, ISP header
G.offset(-45.72, 0)
U3 = part(G, 'MCU_Microchip_ATmega:ATmega328P-A', 'U3', 203.2, 134.62, 'ATmega328P-AU', 'Package_QFP:TQFP-32_7x7mm_P0.8mm')
G.wire(U3.p('4'), (203.2, 91.44), (203.2, 78.74), (203.2, 76.2)); G.wire(U3.p('18'), (205.74, 91.44), (203.2, 91.44)); G.power('+5V', 203.2, 76.2)
G.wire((203.2, 78.74), (190.5, 78.74), (180.34, 78.74), (170.18, 78.74))
for ref, x in (('C15', 190.5), ('C16', 180.34), ('C17', 170.18)):
    c = Cs(G, ref, x, 82.55, '100nF'); G.gnd(c, '2')
G.power('GND', 203.2, 172.72)
G.nc(U3, '22')
C28 = Cs(G, 'C28', 180.34, 101.6, '100nF', C0603, rot=90); G.wire(C28.p('2'), (185.42, 101.6), (185.42, 104.14), U3.p('20')); G._power('GND', *C28.p('1'), rot=270)   # AREF
G.lab(U3, '23', 'BTN', L=5.08)
# HV sense: +200V / (2x 1M + 22k) = 2.18 V on ADC6
R47 = Rs(G, 'R47', 162.56, 97.79, '1M'); R48 = Rs(G, 'R48', 162.56, 105.41, '1M'); G.vcc(R47, '1', net='+200V')
R49 = Rs(G, 'R49', 162.56, 113.03, '22k', R0603); C27 = Cs(G, 'C27', 172.72, 113.03, '10nF', C0603)
G.wire(R48.p('2'), C27.p('1'), U3.p('19'))   # R47-R48-R49 pins touch end to end, as R41-R7-R8-R9
G.gnd(R49, '2'); G.gnd(C27, '2'); G.label('HV_SENSE', 177.8, 109.22, 0)
G.lab(U3, '24', 'MSF_LED', L=5.08)
# BCD inputs of the K155ID1 are wired PB0=C, PB1=B, PB2=D, PB3=A: the MCU's left pin column (PB0 at the top) then
# faces U5's pads (C, B, D, A from top to bottom) in the same order, so the four lines run side by side without
# crossing. The firmware writes the BCD bits in this order (10-entry table).
for pin, net, glob in (('12', 'BCD_C', 0), ('13', 'BCD_B', 0), ('14', 'BCD_D', 0), ('15', 'BCD_A', 0), ('16', 'MISO', 0), ('17', 'SCK', 0),
                       ('1', 'AN1', 0), ('9', 'AN2', 0), ('10', 'AN3', 0), ('32', 'AN4', 0),   # pins chosen so the anode lines leave the MCU without crossing
                       ('27', 'SDA', 0), ('28', 'SCL', 0), ('29', 'MCU_RESET', 0), ('30', 'MCU_RXD', 0), ('31', 'MCU_TXD', 0), ('2', 'HV_EN', 1)):
    G.lab(U3, pin, net, glob=bool(glob), L=5.08)
Y1 = part(G, 'Device:Crystal', 'Y1', 238.76, 123.19, '16MHz', 'Crystal:Crystal_HC49-4H_Vertical', rot=90, flip_fields=True)
C18 = Cs(G, 'C18', 256.54, 119.38, '22pF', C0603, rot=90); C19 = Cs(G, 'C19', 246.38, 127.0, '22pF', C0603, rot=90)
G.wire(U3.p('7'), Y1.p('2'), C18.p('1')); G._power('GND', *C18.p('2'), rot=90)
G.wire(U3.p('8'), (231.14, 121.92), (231.14, 127.0), Y1.p('1'), C19.p('1')); G._power('GND', *C19.p('2'), rot=90)
G.label('XTAL1', 228.6, 119.38, 0); G.label('XTAL2', 231.14, 127.0, 0)
J3 = part(G, 'Connector_Generic:Conn_01x04', 'J3', 279.4, 129.54, 'MSF RX', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical')
R19 = Rs(G, 'R19', 261.62, 132.08, '1k', R0603, rot=90)
G.wire(U3.p('25'), R19.p('1')); G.wire(R19.p('2'), J3.p('3'))
R20 = Rs(G, 'R20', 252.73, 138.43, '100k'); G.wire(U3.p('26'), R20.p('1'), J3.p('4')); G.gnd(R20, '2')
G._power('GND', *J3.p('2'), rot=270)
R18 = Rs(G, 'R18', 264.16, 114.3, '100', rot=90); C22 = Cs(G, 'C22', 274.32, 118.11, '22uF')
G.wire(J3.p('1'), (269.24, 127.0), (269.24, 114.3), R18.p('2')); G.wire((269.24, 114.3), C22.p('1')); G.gnd(C22, '2'); G.vcc(R18, '1')
R13 = Rs(G, 'R13', 231.14, 170.18, '1k', R0603, rot=90)
D3 = part(G, 'Device:LED', 'D3', 242.57, 170.18, 'RED', 'LED_SMD:LED_0603_1608Metric_Pad1.05x0.95mm_HandSolder', rot=180)
# Status LED on PB4/MISO (moved from PD7 in layout review: a short route to J2.1 instead of 41 mm past the crystal)
G.lab(U3, '11', 'DBG')   # PD7: spare pin on test pad TP6, for timing measurements
TP6 = part(G, 'Connector:TestPoint', 'TP6', 228.6, 160.02, 'DBG', 'TestPoint:TestPoint_Pad_D1.0mm', in_bom=False); G.lab(TP6, '1', 'DBG')
G.wire((223.52, 170.18), R13.p('1')); G.label('MISO', 223.52, 170.18, 180); G.wire(R13.p('2'), D3.p('2')); G.gnd(D3, '1')
R50 = Rs(G, 'R50', 231.14, 180.34, '1k', R0603, rot=90)
D5 = part(G, 'Device:LED', 'D5', 242.57, 180.34, 'GREEN', 'LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder', rot=180)
G.wire((223.52, 180.34), R50.p('1')); G.label('MSF_LED', 223.52, 180.34, 180); G.wire(R50.p('2'), D5.p('2')); G.gnd(D5, '1')
SW1 = part(G, 'Switch:SW_Push', 'SW1', 233.68, 190.5, 'BTN', 'Button_Switch_SMD:SW_SPST_TS-1088-xR020')   # spare button for development
G.wire((223.52, 190.5), SW1.p('1')); G.label('BTN', 223.52, 190.5, 180); G.gnd(SW1, '2')
J2 = part(G, 'Connector_Generic:Conn_02x03_Odd_Even', 'J2', 246.38, 203.2, 'ISP', 'Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical')
G.lab(J2, '1', 'MISO'); G.lab(J2, '3', 'SCK'); G.lab(J2, '5', 'MCU_RESET'); G.lab(J2, '4', 'BCD_A'); G.vcc(J2, '2'); G.gnd(J2, '6')
# --- RTC
G.offset(-38.1, 0)
dx, dy = 66.04, 15.24
U4 = part(G, 'Timer_RTC:PCF8563T', 'U4', 279.4 + dx, 101.6 + dy, 'PCF8563T', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
Y2 = part(G, 'Device:Crystal', 'Y2', 261.62 + dx, 101.6 + dy, '32.768kHz', 'Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm', rot=90)
G.wire(U4.p('1'), (261.62 + dx, 96.52 + dy), Y2.p('2')); G.wire(U4.p('2'), (261.62 + dx, 106.68 + dy), Y2.p('1'))
R16 = Rs(G, 'R16', 294.64 + dx, 92.71 + dy, '4.7k'); G.wire(U4.p('6'), R16.p('2'), (302.26 + dx, 96.52 + dy)); G.label('SCL', 302.26 + dx, 96.52 + dy, 0); G.vcc(R16, '1')
R15 = Rs(G, 'R15', 312.42 + dx, 95.25 + dy, '4.7k'); G.wire(U4.p('5'), R15.p('2'), (317.5 + dx, 99.06 + dy)); G.label('SDA', 317.5 + dx, 99.06 + dy, 0); G.vcc(R15, '1')
G.nc(U4, '3', '7'); G.gnd(U4, '4')
R17 = Rs(G, 'R17', 243.84 + dx, 81.28 + dy, '1k', R0603, rot=90)
G.wire(U4.p('8'), (279.4 + dx, 81.28 + dy), (274.32 + dx, 81.28 + dy), (264.16 + dx, 81.28 + dy), (251.46 + dx, 81.28 + dy), R17.p('2'))
C21 = Cs(G, 'C21', 251.46 + dx, 85.09 + dy, '0.22F', 'nixie_v3:C_Supercap_Coin_H_D10.5mm_P10.00mm', lib='Device:C_Polarized')
C20 = Cs(G, 'C20', 264.16 + dx, 85.09 + dy, '100nF'); G.gnd(C21, '2'); G.gnd(C20, '2')
G.power('PWR_FLAG', 274.32 + dx, 81.28 + dy); G.label('VRTC', 279.4 + dx, 81.28 + dy, 0)
D4 = part(G, 'Device:D', 'D4', 233.68 + dx, 81.28 + dy, '1N4148W', 'Diode_SMD:D_SOD-123', rot=180)
G.wire(D4.p('1'), R17.p('1')); G.vcc(D4, '2')
G.offset(0, 0)
# --- display: one K155ID1 drives the cathodes of all four tubes (multiplexed)
U5 = part(G, 'nixie_v3:K155ID1', 'U5', 40.64, 283.21, 'K155ID1', 'Package_DIP:DIP-16_W7.62mm_Socket')
for pin, net in (('3', 'BCD_A'), ('6', 'BCD_B'), ('7', 'BCD_C'), ('4', 'BCD_D')):
    G.lab(U5, pin, net, L=5.08)
G.wire(U5.p('5'), (40.64, 259.08), (40.64, 256.54)); G.power('+5V', 40.64, 256.54); G.gnd(U5, '12')
C23 = Cs(G, 'C23', 25.4, 264.16, '100nF'); G.wire(C23.p('1'), (25.4, 259.08), (40.64, 259.08)); G.gnd(C23, '2')
DIGITS = '0123456789'
# Which K155ID1 output drives which cathode is free (the firmware maps digit -> BCD code through a table), so the
# outputs are assigned in the order the cathode risers reach U5 on the PCB: no crossings in the riser channel.
# Digit d is lit by BCD code K155_CODE[d] (output number of the pin).
K155_PIN = ['9', '16', '1', '10', '15', '11', '14', '13', '8', '2']
K155_OUT = {d: U5.p(n) for d, n in zip(DIGITS, K155_PIN)}
TUBE_ORDER = '1234567890'           # IN-12A cathode pins, top to bottom
bus = {d: [K155_OUT[d]] for d in DIGITS}
for t in range(4):
    tx, ty = 101.6 + 96.52 * t, 238.76
    N = part(G, 'nixie_v3:IN-12A', f'N{t + 1}', tx, ty, 'IN-12A', 'nixie_v3:IN-12')
    for i, dg in enumerate(TUBE_ORDER):
        px, py = N.p(dg)
        xi = px - 2.54 * (10 - i)
        ry = K155_OUT[dg][1]
        G.wire(N.p(dg), (xi, py), (xi, ry))
        bus[dg].append((xi, ry))
    # anode switch: MMBTA42 current sink (4.7k emitter resistor) pulls the MMBTA92 base
    ax, ay = N.p('A')
    ra = Rs(G, f'R{33 + t}', ax + 7.62, ay, '10k', rot=90)
    rs = Rs(G, f'R{37 + t}', ax + 16.51, ay, '4.7k', rot=90)
    qh = part(G, 'Transistor_BJT:MMBTA92', f'Q{6 + t}', ax + 24.13, ay - 5.08, 'MMBTA92', 'Package_TO_SOT_SMD:SOT-23', rot=180)
    G.wire(N.p('A'), (ax + 2.54, ay), ra.p('1')); G.wire(ra.p('2'), rs.p('1')); G.wire(rs.p('2'), qh.p('3')); G.vcc(qh, '2', net='+200V')
    rpd = Rs(G, f'R{43 + t}', ax + 2.54, ay + 6.35, '1M')     # anode pull-down: off tube's anode to 0 V (no ghosting)
    G.wire((ax + 2.54, ay), rpd.p('1')); G.gnd(rpd, '2')
    bx, by = qh.p('1')
    rbe = Rs(G, f'R{29 + t}', bx + 5.08, by - 3.81, '10k')
    rc = Rs(G, f'R{25 + t}', bx + 5.08, by + 3.81, '100k')
    G.wire(qh.p('1'), (bx + 5.08, by)); G.vcc(rbe, '1', net='+200V')
    ql = part(G, 'Transistor_BJT:MMBTA42', f'Q{2 + t}', bx + 2.54, by + 12.7, 'MMBTA42', 'Package_TO_SOT_SMD:SOT-23')
    re_ = Rs(G, f'R{21 + t}', bx + 5.08, by + 21.59, '4.7k')
    G.lab(ql, '1', f'AN{t + 1}', L=5.08); G.gnd(re_, '2')
for dg in DIGITS:
    G.wire(*bus[dg]); G.label(f'K{dg}', K155_OUT[dg][0] + 2.54, K155_OUT[dg][1], 0)
G.text('USB SERIAL', 30.48, 40.64, 2.5); G.text('MCU', 119.38, 40.64, 2.5); G.text('RTC', 259.08, 40.64, 2.5)
G.text('DISPLAY', 30.48, 203.2, 2.5)
gj, gp, gt = G.render()

# ================================================================ ROOT SHEET
def sheet_block(uid, name, fname, x, y, w, h, page):
    return f'''\t(sheet
\t\t(at {x} {y})
\t\t(size {w} {h})
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(fields_autoplaced yes)
\t\t(stroke
\t\t\t(width 0.1524)
\t\t\t(type solid)
\t\t)
\t\t(fill
\t\t\t(color 0 0 0 0.0000)
\t\t)
\t\t(uuid "{uid}")
\t\t(property "Sheetname" "{name}"
\t\t\t(at {x} {y - 0.635} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t\t(justify left bottom)
\t\t\t)
\t\t)
\t\t(property "Sheetfile" "{fname}"
\t\t\t(at {x} {y + h + 0.635} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t\t(justify left top)
\t\t\t)
\t\t)
\t\t(instances
\t\t\t(project "nixie-v3"
\t\t\t\t(path "/{ROOT}"
\t\t\t\t\t(page "{page}")
\t\t\t\t)
\t\t\t)
\t\t)
\t)'''

def txt(s, x, y, size=1.5):
    return f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{g.U()}")\n\t)'

root = '\n'.join([
    f'(kicad_sch\n\t(version 20250610)\n\t(generator "konnect")\n\t(generator_version "10.0")\n\t(uuid "{ROOT}")\n\t(paper "A4")\n\t(lib_symbols\n\t)',
    sheet_block(PWR_SHEET, 'Power', 'power.kicad_sch', 30.48, 60.96, 60.96, 30.48, 2),
    sheet_block(SIG_SHEET, 'Signal', 'signal.kicad_sch', 114.3, 60.96, 60.96, 30.48, 3),
    '\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)'])
open(os.path.join(V3, 'nixie-v3.kicad_sch'), 'w', encoding='utf-8', newline='\n').write(root + '\n')

for name, (j, p, t) in (('power', (pj, pp, pt)), ('signal', (gj, gp, gt))):
    print(f'{name}: junctions={len(j)} problems={len(p)}')
    for x in p[:20]:
        print('   PROBLEM', x)
    print('   pin-pin contacts:', sorted(set(tuple(sorted(v)) for v in t.values()))[:60])
