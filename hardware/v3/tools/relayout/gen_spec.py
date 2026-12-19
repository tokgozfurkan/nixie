import json
H = 63.0; YB = 100 + H; DY = -3.6
P = {}
O = json.load(open('orig_pos.json'))
P.update({'H1': [98, 104, 0], 'H2': [198, 104, 0], 'H3': [98, YB - 4, 0], 'H4': [198, YB - 4, 0]})
Y1R, Y2R = 128.6, 133.6
def block(Ax, q42, r25, q92, r37, r33, r21, r29):
    P[r33] = [Ax, Y1R, 270]; P[r37] = [Ax - 3.2, Y1R, 90]; P[q92] = [Ax - 7.0, Y1R - 0.5, 0]
    P[r29] = [Ax - 10.6, Y1R, 90]; P[r25] = [Ax - 12.6, Y2R, 270]; P[q42] = [Ax - 9.0, Y2R + 0.6, 180]
    P[r21] = [Ax - 5.2, Y2R, 90]
block(115.15, 'Q2', 'R25', 'Q6', 'R37', 'R33', 'R21', 'R29')
block(138.15, 'Q3', 'R26', 'Q7', 'R38', 'R34', 'R22', 'R30')
block(164.90, 'Q4', 'R27', 'Q8', 'R39', 'R35', 'R23', 'R31')
block(189.15, 'Q5', 'R28', 'Q9', 'R40', 'R36', 'R24', 'R32')
P['R43'] = [123.85, 118.5, 90]; P['R44'] = [135.6, 123.6, 180]; P['R45'] = [168.8, 128.85, 270]; P['R46'] = [194.6, 117.5, 90]
# ---- K155ID1 in the bottom band, centred under the riser channel
P['U5'] = [152.71, 159.0, 180]
P['C23'] = [156.3, 158.6, 90]
# ---- flyback: original block + its routing, moved up
FLY = ['T1','Q1','R10','R42','C24','C11','C12','C13','C14','C4','D2','C9','C10','TP1','R51','TP4','TP5','U2','C5','C6','C7','C8',
       'C25','C26','R3','R4','R5','R6','R7','R8','R9','R11','R41']
for r in FLY:
    x, y, rot, side = O[r]; P[r] = [x, y + DY, rot, side]
# ---- logic, right of U5
P['U3'] = [166.5, 150.5, 270]
P['Y1'] = [164.0, 141.0, 0]
P['C18'] = [167.9, 137.2, 0]; P['C19'] = [164.0, 137.2, 0]
# Z3, under the MCU (63 mm board): AVCC/AREF caps under their pins; HV-sense R49/C27 under pins 19/21;
# decaps and the HV divider in two rows; button under PC0; ISP header (SMD) on the back
P['C16'] = [164.5, 157.45, 270]; P['C28'] = [166.1, 157.45, 90]
P['R49'] = [166.1, 160.0, 0]; P['C27'] = [166.1, 161.7, 0]
P['C23'] = [157.3, 159.75, 180]; P['C17'] = [160.65, 159.75, 0]
P['R47'] = [157.1, 161.8, 0]; P['R48'] = [161.0, 161.8, 0]
P['SW1'] = [170.0, 159.7, 270]
P['J2'] = [162.6, 158.6, 180, 'B']
P['R13'] = [159.1, 147.4, 90]; P['D3'] = [159.1, 143.8, 270]
# Z1, top right: USB-C + CH340 on the back; CC resistors, decaps and the reset parts on the top over them
P['J1'] = [183.0, 141.2, 0, 'B']; P['U1'] = [194.6, 142.6, 0, 'B']; P['F1'] = [183.0, 146.3, 0, 'B']
P['R1'] = [185.3, 139.2, 90]; P['R2'] = [181.6, 138.6, 90]
P['D1'] = [179.6, 146.4, 0]; P['C15'] = [186.4, 146.6, 0]; P['TP2'] = [186.0, 144.4, 0]; P['TP3'] = [199.0, 124.0, 0]
P['C2'] = [194.6, 144.6, 0]; P['C1'] = [196.2, 149.4, 180]; P['C3'] = [193.0, 151.0, 180]; P['R12'] = [191.6, 148.1, 270]
# right edge: MSF header (pin 1 at the top), receiver supply filter above it, PON series and TCO pull-down on the lines
P['J3'] = [200.6, 146.0, 0]; P['R18'] = [197.6, 145.6, 90]; P['C22'] = [197.6, 140.4, 90]
P['R19'] = [196.5, 152.5, 0]; P['R20'] = [194.2, 154.3, 0]
# Z2, lower right: RTC on the top (SDA/SCL on its left, crystal on its right), supercap on the back
P['U4'] = [178.6, 157.6, 180]; P['C21'] = [183.5, 156.8, 0, 'B']; P['Y2'] = [182.6, 161.6, 0]
P['R15'] = [173.6, 154.4, 0]; P['R16'] = [173.0, 158.9, 90]; P['C20'] = [178.8, 161.6, 0]
P['D4'] = [189.6, 154.4, 180]; P['R17'] = [191.25, 157.5, 270]
P['R50'] = [188.4, 161.8, 0]; P['D5'] = [192.3, 161.8, 180]
missing = sorted(set(O) - set(P) - {'N1','N2','N3','N4','J3'})
print('not placed:', missing)
EXCL = []
DELETE = [['+5V', 139.3, 150.4, 142.7, 150.4],
          ['HV_RAW', 138.2, 142.45, 139.0, 143.25], ['HV_RAW', 139.0, 143.25, 139.0, 145.3], ['HV_RAW', 128.55, 142.45, 138.2, 142.45],
          ['HV_RAW', 128.1, 142.9, 128.55, 142.45], ['HV_RAW', 127.0, 144.0, 128.1, 142.9], ['+5V', 113.19, 138.08, 113.19, 139.19], ['+5V', 113.28, 139.28, 113.19, 139.19], ['+5V', 113.275, 139.275, 113.475, 139.475], ['+5V', 113.475, 139.475, 113.475, 139.875], ['+5V', 113.475, 139.875, 114.675, 141.075]]
DELETE_VIAS = [['HV_RAW', 138.2, 142.45], ['HV_RAW', 128.1, 142.9]]
SETNET = [['U5', '9', '/Signal/K0'], ['U5', '10', '/Signal/K3'], ['U5', '11', '/Signal/K5'], ['U5', '13', '/Signal/K7'], ['U5', '14', '/Signal/K6'], ['U5', '15', '/Signal/K4'], ['U5', '16', '/Signal/K1'], ['U5', '1', '/Signal/K2'], ['U5', '2', '/Signal/K9'], ['U5', '8', '/Signal/K8'], ['U3', '1', '/Signal/AN1'], ['U3', '9', '/Signal/AN2'], ['U3', '10', '/Signal/AN3'], ['U3', '32', '/Signal/AN4'], ['U3', '12', '/Signal/BCD_C'], ['U3', '13', '/Signal/BCD_B'], ['U3', '14', '/Signal/BCD_D'], ['U3', '15', '/Signal/BCD_A'], ['J2', '4', '/Signal/BCD_A'], ['R13', '1', '/Signal/DBG'], ['U3', '25', 'Net-(J3-Pin_4)'], ['U3', '26', 'Net-(U3-PC2)']]
SWAP = {r: 'Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder' for r in ('C15', 'C16', 'C17', 'C23')}
SWAP['J2'] = 'Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical_SMD'
SWAP.update({r: 'Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder' for r in ('R15', 'R16')})
SWAP.update({r: 'Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder' for r in ('C1', 'C2', 'C3', 'C20')})
SWAP.update({r: 'Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder' for r in ('R12', 'R1', 'R2', 'R20')})
SWAP.update({r: 'Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder' for r in ('R47', 'R48')})
spec = {'remove_fp': ['TP6'], 'swapfp': SWAP, 'delete_vias': DELETE_VIAS, 'setnet': SETNET, 'delete': DELETE, 'outline': [94, 202, 100, YB], 'place': P, 'fill': True, 'ycut': 126.4,
        'keep': [{'rect': [94, 139.5, 143.2, 168], 'd': [0, DY]}]}
json.dump(spec, open('spec.json', 'w'), indent=0)
print(len(P), 'placed')
