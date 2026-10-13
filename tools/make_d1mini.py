"""Generate wiring_d1mini_chain.svg: the build from the parts Sui actually has."""
import html, os

P5 = '#e00000'; V33 = '#d4009a'; GND = '#000000'; SIG = '#ff6a00'; CON = '#008a00'; OPT = '#0050ff'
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


def term(x, y, label, col=CON):
    dot(x, y, col, 7, '#ffffff')
    tx(x + 14, y + 5, label, 15, col=col)


W, H = 1600, 980
tx(30, 44, 'Build v0.2: D1 mini + two relay modules, chained into 3 positions', 26)
tx(30, 72, 'Exactly the parts on the bench. No 12 V needed. Optional: the MOSFET board for a louder STEP later.', 16, weight='normal')

# D1 mini
rect(60, 160, 220, 400, '#cfe0ff')
tx(170, 192, 'Wemos D1 mini', 18, 'middle'); tx(170, 212, 'ESP8266, USB powered', 13, 'middle', 'normal')
pins = [('5V', 260, P5), ('3V3', 310, V33), ('G', 360, GND), ('D1', 410, SIG), ('D2', 450, SIG), ('D5', 500, SIG), ('D6', 540, SIG)]
for name, y, c in pins:
    tx(272, y + 5, name, 15, 'end')

# COIL IN button on D5
ln([(280, 500), (340, 500), (340, 640)], SIG)
dot(340, 640, '#000', 4); dot(340, 690, '#000', 4)
ln([(340, 690), (358, 646)], '#000', 3)
ln([(340, 690), (340, 720)], GND); ln([(326, 720), (354, 720)], GND); ln([(331, 726), (349, 726)], GND); ln([(336, 732), (344, 732)], GND)
tx(360, 670, 'COIL IN button (D5 to G)', 14)
tx(360, 690, 'tap = step, hold = self-drive', 13, weight='normal')

# relay A: 5 V module
ax, ay = 560, 150
rect(ax, ay, 300, 200, '#1a1a1a', '#000', 2.5)
rect(ax + 70, ay + 40, 150, 120, '#2f7fd8', '#000', 2)
tx(ax + 145, ay + 95, 'relay A', 17, 'middle', col='#ffffff'); tx(ax + 145, ay + 117, 'SRD-05VDC (5 V)', 12, 'middle', 'normal', '#ffffff')
for i, (lab, c) in enumerate([('S', SIG), ('+', P5), ('−', GND)]):
    y = ay + 60 + i * 40
    tx(ax + 12, y + 5, lab, 16, col='#ffffff')
ln([(280, 410), (420, 410), (420, ay + 60), (ax, ay + 60)], SIG)
ln([(280, 260), (400, 260), (400, ay + 100), (ax, ay + 100)], P5)
ln([(280, 360), (440, 360), (440, ay + 140), (ax, ay + 140)], GND)
# relay A contacts
for i, lab in enumerate(['NO', 'COM', 'NC']):
    y = ay + 60 + i * 40
    tx(ax + 290, y + 5, lab, 14, 'end', col='#ffffff')
    dot(ax + 300, y, CON, 6, '#ffffff')

# relay B: 3 V opto module
bx, by = 560, 450
rect(bx, by, 300, 200, '#1a1a1a', '#000', 2.5)
rect(bx + 70, by + 40, 150, 120, '#2f7fd8', '#000', 2)
tx(bx + 145, by + 95, 'relay B', 17, 'middle', col='#ffffff'); tx(bx + 145, by + 117, 'SRD-03VDC (3 V, opto)', 12, 'middle', 'normal', '#ffffff')
for i, lab in enumerate(['VCC', 'IN', 'GND']):
    y = by + 60 + i * 40
    tx(bx + 12, y + 5, lab, 14, col='#ffffff')
ln([(280, 310), (380, 310), (380, by + 60), (bx, by + 60)], V33)
ln([(280, 450), (460, 450), (460, by + 100), (bx, by + 100)], SIG)
ln([(440, 360), (440, by + 140), (bx, by + 140)], GND); dot(440, 360, GND, 4)
tx(bx + 150, by + 190, 'jumper: HIGH trigger', 12, 'middle', col='#ffd400')
for i, lab in enumerate(['NO', 'COM', 'NC']):
    y = by + 60 + i * 40
    tx(bx + 290, y + 5, lab, 14, 'end', col='#ffffff')
    dot(bx + 300, y, CON, 6, '#ffffff')

# contact chain
# A COM -> WIPER terminal
ln([(ax + 300, ay + 100), (1150, ay + 100)], CON, 4); term(1150, ay + 100, 'WIPER (feed it anything)')
# A NC -> stud 1
ln([(ax + 300, ay + 140), (1000, ay + 140), (1000, 380), (1150, 380)], CON, 4); term(1150, 380, 'STUD 1')
# A NO -> B COM
ln([(ax + 300, ay + 60), (950, ay + 60), (950, by + 100), (bx + 300, by + 100)], CON, 4)
tx(960, 340, 'A NO → B COM', 14, col=CON)
# B NC -> stud 2, B NO -> stud 3
ln([(bx + 300, by + 140), (1150, by + 140)], CON, 4); term(1150, by + 140, 'STUD 2')
ln([(bx + 300, by + 60), (1050, by + 60), (1050, 470), (1150, 470)], CON, 4); term(1150, 470, 'STUD 3')
tx(1150, 230, 'the uniselector\'s output', 15, col=CON)

# optional MOSFET board
rect(560, 720, 300, 120, '#e6ffe6', '#000', 2, 8, '8 5')
tx(710, 752, 'optional: MOSFET board', 15, 'middle'); tx(710, 774, 'PWM1 ← D6, GND1 ← G', 13, 'middle', 'normal')
tx(710, 796, 'OUT1+/OUT1− → a loud 12 V coil', 13, 'middle', 'normal'); tx(710, 818, 'DC+/DC− ← 12 V supply = STEP', 13, 'middle', 'normal')
ln([(280, 540), (360, 540), (360, 600), (500, 600), (500, 760), (560, 760)], SIG, 3, '8 5')

notes = [
    'Position 1: A off, B off.  Position 2: A on.  Position 3: A and B on.  Back to 1: A drops first, then B, so stud 2 never flashes on the way past.',
    'D1, D2, D5, D6 are the D1 mini pins that behave at boot. D3, D4 and D8 are boot-strapping pins, so they stay unused.',
    'Relay B\'s coil runs from the D1 mini\'s 3V3, relay A\'s from 5V (USB). Check the terminal names printed on relay B before screwing down.',
    'Onboard blue LED blinks on every step. Position is saved to flash a few seconds after the last step, so it survives unplugging.',
]
for i, t in enumerate(notes):
    tx(30, 880 + i * 24, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'wiring_d1mini_chain.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
