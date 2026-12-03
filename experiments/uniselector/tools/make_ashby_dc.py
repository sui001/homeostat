"""Generate ashby_dc.svg: the 26.04 Ashby box on ONE DC supply, with a flyback diode on each coil.

Same logic as ashby_no_mcu.svg (LED 1 = X 1-2 OR Y 3-4, LED 2 = X 3-4 AND Y 1-2).
Coil is 12 V AC, 17 ohm. On DC: 5 V = 0.29 A (marginal, measured too weak on Sui's bench 18 Nov),
9 V = 0.53 A (steps, sticks), 12 V = 0.7 A: the demo build (pulses only), LEDs on 680 ohm.
"""
import html, os

AC = '#7a1fd6'; P5 = '#e00000'; GND = '#000000'; CON = '#008a00'; LAMP = '#ffd400'
e = []


def ln(pts, col, w=3.5):
    p = ' '.join(f'{x},{y}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')


def tx(x, y, t, size=15, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def rect(x, y, w, h, fill, stroke='#000', sw=2.5, rx=8):
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def dot(x, y, col, r=6, fill=None):
    e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill or col}" stroke="{col}" stroke-width="2.5"/>')


def ground(x, y):
    ln([(x, y), (x, y + 10)], GND, 3)
    for i, h in enumerate((12, 7, 3)):
        ln([(x - h, y + 10 + i * 5), (x + h, y + 10 + i * 5)], GND, 3)


def flag5(x, y):
    ln([(x, y), (x + 30, y)], P5, 3)
    rect(x + 30, y - 12, 40, 24, '#ffffff', P5, 2.5, 4)
    tx(x + 50, y + 5, '+V', 13, 'middle', col=P5)


def spring_toggle(x, y, label):
    dot(x, y, '#000', 5); dot(x + 70, y, '#000', 5)
    e.append(f'<line x1="{x}" y1="{y}" x2="{x + 62}" y2="{y - 22}" stroke="#000" stroke-width="3.5"/>')
    tx(x + 35, y - 34, label, 15, 'middle')
    tx(x + 35, y + 24, 'spring-return', 12, 'middle', 'normal')


def relay(x, y, name):
    rect(x, y, 260, 200, '#f3ecff', AC, 3, 12)
    tx(x + 130, y + 36, name, 18, 'middle', col=AC)
    tx(x + 130, y + 58, 'Finder 26.04.8.012 (AC coil, run on DC)', 12, 'middle', 'normal')
    for lab, dy in (('A1', 50), ('A2', 150)):
        dot(x, y + dy, AC, 6, '#ffffff'); tx(x + 14, y + dy + 5, lab, 14, col=AC)
    pins = {}
    for lab, dy in (('1', 30), ('2', 70), ('3', 130), ('4', 170)):
        dot(x + 260, y + dy, CON, 6, '#ffffff'); tx(x + 246, y + dy + 5, 'terminal ' + lab, 13, 'end', col=CON)
        pins[lab] = (x + 260, y + dy)
    pins['A1'] = (x, y + 50); pins['A2'] = (x, y + 150)
    return pins


def led(x, y, label):
    e.append(f'<polygon points="{x - 14},{y - 12} {x + 14},{y - 12} {x},{y + 10}" fill="{LAMP}" stroke="#000" stroke-width="2.5"/>')
    ln([(x - 14, y + 11), (x + 14, y + 11)], '#000', 3)
    tx(x + 22, y + 6, label, 17)


W, H = 1400, 940
tx(30, 44, 'Ashby box on one DC supply: 2 switches, 2 step relays, 2 LEDs', 26)
tx(30, 72, 'Each flick sends a short pulse to one relay, which turns one step and stays there. The relays\' contacts decide the LEDs.', 16, weight='normal')

# one DC supply
rect(40, 140, 170, 130, '#ffd9d9', P5, 3, 10)
tx(125, 172, 'DC supply', 18, 'middle', col=P5)
tx(125, 194, '12 V', 14, 'middle', 'normal', P5)
tx(125, 214, '(5 V too weak, 9 V sticks)', 12, 'middle', 'normal', P5)
tx(125, 232, '1 A or more', 12, 'middle', 'normal', P5)
tx(222, 175, '+', 18, 'start', col=P5); tx(222, 262, '−', 20, 'start', col=GND)
dot(210, 180, P5, 5); dot(210, 250, GND, 5)

X = relay(520, 140, 'relay X')
Y = relay(520, 440, 'relay Y')

# coil feed: + -> switch -> A1
ln([(210, 180), (260, 180), (260, 490)], P5)
ln([(260, 190), (300, 190)], P5); spring_toggle(300, 190, 'switch 1'); ln([(370, 190), X['A1']], P5)
ln([(260, 490), (300, 490)], P5); spring_toggle(300, 490, 'switch 2'); ln([(370, 490), Y['A1']], P5)
dot(260, 190, P5, 4)
# coil return: A2 -> supply −
ln([X['A2'], (470, 290), (470, 640)], GND)
ln([Y['A2'], (470, 590)], GND); dot(470, 590, GND, 4)
ln([(470, 640), (230, 640), (230, 250), (210, 250)], GND)
tx(240, 670, 'coil return to −', 13, col=GND)


def flyback(r):
    """Diode across the coil, stripe (cathode) on A1."""
    x = r['A1'][0] - 28
    y1, y2 = r['A1'][1], r['A2'][1]
    dot(x, y1, '#000', 4); dot(x, y2, '#000', 4)
    ym = (y1 + y2) // 2
    ln([(x, y2), (x, ym + 12)], '#000', 3)
    e.append(f'<polygon points="{x - 12},{ym + 12} {x + 12},{ym + 12} {x},{ym - 8}" fill="#cfcfcf" stroke="#000" stroke-width="2.5"/>')
    ln([(x - 12, ym - 9), (x + 12, ym - 9)], '#000', 4)
    ln([(x, ym - 9), (x, y1)], '#000', 3)
    tx(x - 32, ym - 6, 'diode', 12, 'end')
    tx(x - 32, ym + 10, 'stripe up', 11, 'end', 'normal')


flyback(X)
flyback(Y)

# LED side runs from the same supply
rect(1060, 110, 260, 100, '#ffd9d9', P5, 3, 10)
tx(1190, 140, 'same DC supply', 16, 'middle', col=P5)
tx(1190, 162, '+V tags = supply +', 13, 'middle', 'normal', P5)
tx(1190, 182, 'every ground = supply −', 13, 'middle', 'normal', P5)

# LED wiring
flag5(X['1'][0], X['1'][1])
flag5(X['3'][0], X['3'][1])
flag5(Y['3'][0], Y['3'][1])
# LED 1 = X 1-2 OR Y 3-4 (parallel)
ln([X['2'], (1000, X['2'][1]), (1000, 720)], CON)
ln([Y['4'], (1000, Y['4'][1])], CON); dot(1000, Y['4'][1], CON, 4)
# LED 2 = X 3-4 AND Y 1-2 (series)
ln([X['4'], (880, X['4'][1]), (880, Y['1'][1]), Y['1']], CON)
ln([Y['2'], (920, Y['2'][1]), (920, 650), (1180, 650), (1180, 720)], CON)
tx(1010, 360, 'LED 1 lights if X 1–2', 13, col=CON)
tx(1010, 378, 'OR Y 3–4 is closed', 13, col=CON)
tx(870, 384, 'LED 2: X 3–4', 13, 'end', col=CON)
tx(870, 402, 'THEN Y 1–2', 13, 'end', col=CON)
tx(870, 420, '(both must be closed)', 12, 'end', col=CON, weight='normal')
for x, lab in ((1000, 'LED 1'), (1180, 'LED 2')):
    rect(x - 9, 720, 18, 44, '#ffffff', '#000', 2.5, 2)
    tx(x + 16, 748, '680 Ω', 13, weight='normal')
    ln([(x, 764), (x, 788)], '#000', 3)
    led(x, 800, lab)
    ln([(x, 811), (x, 834)], GND, 3); ground(x, 834)
tx(1080, 900, 'R = 680 Ω (e.g. 470 + 220 in series), about 14 mA', 13, 'middle', 'normal')

# 26.04 step sequence panel
rect(40, 690, 400, 150, '#f7f7f7', '#888', 2, 8)
tx(55, 714, 'Finder 26.04 step sequence (datasheet)', 14)
for i, (st, c12, c34) in enumerate((('step 1', 'open', 'open'), ('step 2', 'CLOSED', 'CLOSED'),
                                    ('step 3', 'open', 'CLOSED'), ('step 4', 'CLOSED', 'open'))):
    yy = 740 + i * 22
    tx(55, yy, st, 13, weight='normal')
    tx(150, yy, '1–2 ' + c12, 13, weight='bold' if c12 == 'CLOSED' else 'normal', col=CON if c12 == 'CLOSED' else '#777')
    tx(290, yy, '3–4 ' + c34, 13, weight='bold' if c34 == 'CLOSED' else 'normal', col=CON if c34 == 'CLOSED' else '#777')
tx(55, 832, 'then back to step 1. Check yours on the two-relay test board.', 12, weight='normal', col='#555')

notes = [
    'Diodes: 1N5408, 1N5819 or 1N5822, stripe on A1. Backwards = a short every flick. Wires crossing without a dot are not joined.',
    'Coil on DC: flick only (0.1–0.5 s). At 12 V a coil draws 0.7 A: a held switch overheats it. A hung relay frees with a finger flick. Terminal order: 2 4 A2 A1 3 1.',
    'Y 1 is fed only through X 3–4, never from +V: that series link is the AND for LED 2.',
]
for i, t in enumerate(notes):
    tx(30, 860 + i * 24, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'ashby_dc.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
