"""Generate wiring_d1mini_chain.svg: the build from the parts Sui actually has."""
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
    """Module 300x170 at (x, y). Control pins at y+50/90/130 on the left,
    NO/COM/NC on the right at the same heights. Returns right-hand points."""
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


W, H = 1600, 1080
tx(30, 44, 'Build v0.2: D1 mini + three relay modules, chained into 4 positions', 26)
tx(30, 72, 'Exactly the parts on the bench. No 12 V needed. Optional: the MOSFET board for a louder STEP later.', 16, weight='normal')

# D1 mini
rect(60, 140, 220, 470, '#cfe0ff')
tx(170, 172, 'Wemos D1 mini', 18, 'middle'); tx(170, 192, 'ESP8266, USB powered', 13, 'middle', 'normal')
pins = {'5V': 240, '3V3': 290, 'G': 340, 'D1': 400, 'D2': 450, 'D6': 500, 'D5': 550, 'D7': 590}
for name, y in pins.items():
    tx(272, y + 5, name, 15, 'end')

RX = 620
A = relay(RX, 120, 'relay A', 'SRD-05VDC (5 V)', ['S', '+', '−'])
B = relay(RX, 350, 'relay B', 'SRD-03VDC (3 V, opto)', ['VCC', 'IN', 'GND'])
C = relay(RX, 580, 'relay C', 'SRD-03VDC (3 V, opto)', ['VCC', 'IN', 'GND'])
tx(RX + 150, 350 + 162, 'jumper: HIGH trigger', 12, 'middle', col='#ffd400')
tx(RX + 150, 580 + 162, 'jumper: HIGH trigger', 12, 'middle', col='#ffd400')

# power and ground rails (vertical), then taps into each module
ln([(280, 240), (330, 240)], P5); ln([(330, 240), (330, 210), (RX, 210)], P5)          # 5V -> A +
ln([(280, 290), (360, 290), (360, 400), (RX, 400)], V33)                                 # 3V3 -> B VCC
ln([(360, 400), (360, 630), (RX, 630)], V33); dot(360, 400, V33, 4)                      # 3V3 -> C VCC
ln([(280, 340), (390, 340)], GND)
ln([(390, 250), (390, 710)], GND)
ln([(390, 250), (RX, 250)], GND); ln([(390, 480), (RX, 480)], GND); ln([(390, 710), (RX, 710)], GND)
dot(390, 340, GND, 4); dot(390, 480, GND, 4)
# signals
ln([(280, 400), (310, 400), (310, 170), (RX, 170)], SIG)                                 # D1 -> A S
ln([(280, 450), (420, 450), (420, 440), (RX, 440)], SIG)                                 # D2 -> B IN
ln([(280, 500), (440, 500), (440, 670), (RX, 670)], SIG)                                 # D6 -> C IN

# COIL IN button on D5
ln([(280, 550), (330, 550), (330, 830)], SIG)
dot(330, 830, '#000', 4); dot(330, 880, '#000', 4)
ln([(330, 880), (348, 836)], '#000', 3)
ln([(330, 880), (330, 905)], GND); ln([(316, 905), (344, 905)], GND); ln([(321, 911), (339, 911)], GND); ln([(326, 917), (334, 917)], GND)
tx(352, 860, 'COIL IN button (D5 to G)', 14)
tx(352, 880, 'tap = step, hold = self-drive', 13, weight='normal')

# contact chain
TX_ = 1220
ln([A['COM'], (TX_, A['COM'][1])], CON, 4); term(TX_, A['COM'][1], 'WIPER (feed it anything)')
tx(TX_, A['COM'][1] - 30, 'the uniselector\'s output', 15, col=CON)
ln([A['NC'], (TX_, A['NC'][1])], CON, 4); term(TX_, A['NC'][1], 'STUD 1')
ln([A['NO'], (980, A['NO'][1]), (980, B['COM'][1]), B['COM']], CON, 4)
ln([B['NC'], (TX_, B['NC'][1])], CON, 4); term(TX_, B['NC'][1], 'STUD 2')
ln([B['NO'], (1010, B['NO'][1]), (1010, C['COM'][1]), C['COM']], CON, 4)
ln([C['NC'], (TX_, C['NC'][1])], CON, 4); term(TX_, C['NC'][1], 'STUD 3')
ln([C['NO'], (1100, C['NO'][1]), (1100, C['NO'][1] - 0)], CON, 4)
ln([C['NO'], (TX_, C['NO'][1])], CON, 4); term(TX_, C['NO'][1], 'STUD 4')
tx(990, 330, 'A NO → B COM', 13, col=CON)
tx(1020, 560, 'B NO → C COM', 13, col=CON)

# optional MOSFET board
rect(RX, 810, 300, 120, '#e6ffe6', '#000', 2, 8, '8 5')
tx(RX + 150, 842, 'optional: MOSFET board', 15, 'middle')
tx(RX + 150, 864, 'PWM1 ← D7, GND1 ← G', 13, 'middle', 'normal')
tx(RX + 150, 886, 'OUT1+/OUT1− → a loud 12 V coil', 13, 'middle', 'normal')
tx(RX + 150, 908, 'DC+/DC− ← 12 V supply = STEP', 13, 'middle', 'normal')
ln([(280, 590), (300, 590), (300, 790), (560, 790), (560, 850), (RX, 850)], SIG, 3, '8 5')

notes = [
    'Position 1: none on.  2: A.  3: A + B.  4: A + B + C.  Back to 1: A drops first, then B, then C, so studs 2 and 3 never flash on the way past.',
    'D1, D2, D5, D6, D7 are D1 mini pins that behave at boot. D3, D4 and D8 are boot-strapping pins, so they stay unused.',
    'Relay A\'s coil runs from 5V (USB), B and C from 3V3. WiFi is switched off in the firmware so the 3V3 regulator has room for two coils.',
    'Check the terminal names printed on relays B and C before screwing down. Onboard blue LED blinks on every step.',
]
for i, t in enumerate(notes):
    tx(30, 980 + i * 24, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'wiring_d1mini_chain.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
