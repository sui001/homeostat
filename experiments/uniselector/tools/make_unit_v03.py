"""Generate wiring_unit_v03.svg: the uniselector unit grown to 4 relays (5 studs)."""
import html, os

P5 = '#e00000'; V33 = '#d4009a'; GND = '#000000'; SIG = '#ff6a00'; CON = '#008a00'
e = []


def ln(pts, col, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p = ' '.join(f'{x},{y}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"{d}/>')


def tx(x, y, t, size=15, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def rect(x, y, w, h, fill, stroke='#000', sw=2.5, rx=8, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def dot(x, y, col='#000', r=5, fill=None):
    e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill or col}" stroke="{col}" stroke-width="2.5"/>')


def term(x, y, label):
    dot(x, y, CON, 7, '#ffffff')
    tx(x + 14, y + 5, label, 15, col=CON)


def relay(x, y, name, sub, pins):
    rect(x, y, 300, 170, '#1a1a1a')
    rect(x + 70, y + 30, 150, 110, '#2f7fd8', '#000', 2)
    tx(x + 145, y + 82, name, 17, 'middle', col='#ffffff')
    tx(x + 145, y + 104, sub, 12, 'middle', 'normal', '#ffffff')
    for i, lab in enumerate(pins):
        tx(x + 10, y + 55 + i * 40, lab, 14, col='#ffffff')
    out = {}
    for i, lab in enumerate(['NO', 'COM', 'NC']):
        yy = y + 50 + i * 40
        tx(x + 288, yy + 5, lab, 14, 'end', col='#ffffff')
        dot(x + 300, yy, CON, 6, '#ffffff')
        out[lab] = (x + 300, yy)
    return out


W, H = 1600, 1180
tx(30, 44, 'Uniselector unit v0.3: D1 mini + four relay modules = 5 studs', 26)
tx(30, 72, 'Build v0.2 plus relay D. The three 3 V coils get their own 3.3 V buck, so the D1 mini\'s regulator only runs the D1 mini.', 16, weight='normal')

RX = 620
ys = [120, 330, 540, 750]
A = relay(RX, ys[0], 'relay A', 'SRD-05VDC (5 V)', ['S', '+', '−'])
B = relay(RX, ys[1], 'relay B', 'SRD-03VDC (3 V, opto)', ['VCC', 'IN', 'GND'])
C = relay(RX, ys[2], 'relay C', 'SRD-03VDC (3 V, opto)', ['VCC', 'IN', 'GND'])
D = relay(RX, ys[3], 'relay D', 'SRD-03VDC (3 V, opto)', ['VCC', 'IN', 'GND'])
for y in ys[1:]:
    tx(RX + 150, y + 162, 'jumper: HIGH trigger', 12, 'middle', col='#ffd400')

# D1 mini
rect(60, 140, 220, 560, '#cfe0ff')
tx(170, 172, 'Wemos D1 mini', 18, 'middle'); tx(170, 192, 'uniselector firmware v0.3', 13, 'middle', 'normal')
pins = {'5V': 240, 'G': 300, 'D1': 380, 'D2': 440, 'D6': 500, 'D7': 560, 'D5': 620, 'D0': 670}
for name, y in pins.items():
    tx(272, y + 5, name, 15, 'end')

# buck
rect(60, 800, 220, 110, '#ffe2b8')
tx(170, 834, 'buck converter', 16, 'middle'); tx(170, 856, 'set to 3.3 V first', 13, 'middle', 'normal')
tx(70, 890, 'IN+ IN−', 13); tx(270, 890, 'OUT+ OUT−', 13, 'end')

# 5V rail: D1 mini 5V -> relay A + and buck IN+
ln([(280, 240), (330, 240), (330, ys[0] + 90), (RX, ys[0] + 90)], P5)
ln([(330, 240), (330, 780), (40, 780), (40, 880), (60, 880)], P5); dot(330, 240, P5, 4)
tx(200, 774, '5V → buck IN+', 12, col=P5)
# 3.3 V rail from buck OUT+ to B/C/D VCC
ln([(280, 880), (360, 880), (360, ys[1] + 50), (RX, ys[1] + 50)], V33, 3.5)
for y in ys[2:]:
    ln([(360, y + 50), (RX, y + 50)], V33, 3.5); dot(360, y + 50, V33, 4)
tx(368, 875, '3.3 V rail (buck OUT+)', 12, col=V33)
# ground rail
ln([(280, 300), (390, 300)], GND)
ln([(390, ys[0] + 130), (390, 930), (60, 930), (60, 905)], GND)
for y in ys:
    ln([(390, y + 130), (RX, y + 130)], GND)
    dot(390, y + 130, GND, 4)
dot(390, 300, GND, 4)
tx(70, 948, 'buck IN− and OUT− to G', 12)
# signals
ln([(280, 380), (310, 380), (310, ys[0] + 50), (RX, ys[0] + 50)], SIG)
for name, rel_y, x in (('D2', ys[1], 420), ('D6', ys[2], 440), ('D7', ys[3], 460)):
    ln([(280, pins[name]), (x, pins[name]), (x, rel_y + 90), (RX, rel_y + 90)], SIG)
# COIL IN and STEP
ln([(280, 620), (300, 620), (300, 730), (180, 730)], SIG)
tx(30, 735, 'COIL IN →', 13, col=SIG)
tx(30, 752, '(from the Ashby box)', 12, col=SIG)
ln([(280, 670), (290, 670)], SIG, 3, '6 4')
tx(170, 690, 'D0 = STEP (optional, MOSFET board)', 11, 'middle', 'normal')

# contact chain
TX_ = 1220
ln([A['COM'], (TX_, A['COM'][1])], CON, 4); term(TX_, A['COM'][1], 'WIPER')
tx(TX_, A['COM'][1] - 30, 'the uniselector\'s output', 15, col=CON)
ln([A['NC'], (TX_, A['NC'][1])], CON, 4); term(TX_, A['NC'][1], 'STUD 1')
ln([A['NO'], (980, A['NO'][1]), (980, B['COM'][1]), B['COM']], CON, 4)
ln([B['NC'], (TX_, B['NC'][1])], CON, 4); term(TX_, B['NC'][1], 'STUD 2')
ln([B['NO'], (1010, B['NO'][1]), (1010, C['COM'][1]), C['COM']], CON, 4)
ln([C['NC'], (TX_, C['NC'][1])], CON, 4); term(TX_, C['NC'][1], 'STUD 3')
ln([C['NO'], (1040, C['NO'][1]), (1040, D['COM'][1]), D['COM']], CON, 4)
ln([D['NC'], (TX_, D['NC'][1])], CON, 4); term(TX_, D['NC'][1], 'STUD 4')
ln([D['NO'], (TX_, D['NO'][1])], CON, 4); term(TX_, D['NO'][1], 'STUD 5')
tx(990, 315, 'A NO → B COM', 13, col=CON)
tx(1020, 525, 'B NO → C COM', 13, col=CON)
tx(1050, 735, 'C NO → D COM', 13, col=CON)

notes = [
    'Power: a 5 V supply of 1 A or more (a phone charger is fine) into the D1 mini\'s USB or 5V pin. Four coils plus two boards is too close to a laptop port\'s 500 mA.',
    'Set the buck to 3.3 V with a meter BEFORE connecting the relays. A 3 V coil on 5 V will cook.',
    'Positions: 1 none on, 2 A, 3 A+B, 4 A+B+C, 5 all four. Back to 1: A drops first, so no stud flashes on the way past.',
    'Relay D takes D7, so the optional STEP output moves to D0 (firmware v0.3). D3, D4 and D8 stay unused (boot pins).',
]
for i, t in enumerate(notes):
    tx(30, 1010 + i * 26, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'wiring_unit_v03.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
