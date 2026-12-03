"""Generate ashby_no_mcu.svg: the Ashby box with two Finder 26.04 step relays and no microcontroller.

26.04 sequence (Finder 26 series datasheet, sequence table): step 1 none, 2 both, 3 contact 3-4 only,
4 contact 1-2 only. Which single contact comes first is read off the symbols; the two-relay test board confirms it.
LED 1 = X(1-2) OR Y(3-4), LED 2 = X(3-4) AND Y(1-2): each flick changes the lamps in 10 of 16 states.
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
    tx(x + 50, y + 5, '5V', 13, 'middle', col=P5)


def spring_toggle(x, y, label):
    dot(x, y, '#000', 5); dot(x + 70, y, '#000', 5)
    e.append(f'<line x1="{x}" y1="{y}" x2="{x + 62}" y2="{y - 22}" stroke="#000" stroke-width="3.5"/>')
    tx(x + 35, y - 34, label, 15, 'middle')
    tx(x + 35, y + 24, 'spring-return', 12, 'middle', 'normal')


def relay(x, y, name):
    rect(x, y, 260, 200, '#f3ecff', AC, 3, 12)
    tx(x + 130, y + 36, name, 18, 'middle', col=AC)
    tx(x + 130, y + 58, 'Finder 26.04.8.012, 12 V AC', 12, 'middle', 'normal')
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
tx(30, 44, 'Ashby box, no microcontroller: 2 switches, 2 step relays, 2 LEDs', 26)
tx(30, 72, 'Each flick sends a short pulse to one relay, which turns one step and stays there. The relays\' contacts decide the LEDs.', 16, weight='normal')

# 12 V AC plug pack
rect(50, 150, 150, 120, '#f3ecff', AC, 3, 10)
tx(125, 192, '12 V AC', 18, 'middle', col=AC); tx(125, 214, 'plug pack', 14, 'middle', 'normal', AC)
tx(125, 236, '2 A or more', 12, 'middle', 'normal', AC)
dot(200, 180, AC, 5); dot(200, 250, AC, 5)

X = relay(520, 140, 'relay X')
Y = relay(520, 440, 'relay Y')

# coil feed: plug pack -> switch -> A1
ln([(200, 180), (260, 180), (260, 490)], AC)
ln([(260, 190), (300, 190)], AC); spring_toggle(300, 190, 'switch 1'); ln([(370, 190), X['A1']], AC)
ln([(260, 490), (300, 490)], AC); spring_toggle(300, 490, 'switch 2'); ln([(370, 490), Y['A1']], AC)
dot(260, 190, AC, 4)
# coil return: A2 -> plug pack
ln([X['A2'], (470, 290), (470, 640)], AC)
ln([Y['A2'], (470, 590)], AC); dot(470, 590, AC, 4)
ln([(470, 640), (230, 640), (230, 250), (200, 250)], AC)
tx(240, 670, 'coil return', 13, col=AC)

# 5 V supply
rect(1080, 120, 220, 90, '#ffd9d9', P5, 3, 10)
tx(1190, 160, '5 V USB charger', 16, 'middle', col=P5)
tx(1190, 184, '+ = 5V    − = GND', 13, 'middle', 'normal', P5)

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
    tx(x + 16, 748, '220 Ω', 13, weight='normal')
    ln([(x, 764), (x, 788)], '#000', 3)
    led(x, 800, lab)
    ln([(x, 811), (x, 834)], GND, 3); ground(x, 834)
tx(1080, 900, 'all GND to the charger −', 13, 'middle', 'normal')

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
    'Wires that cross without a dot are not joined.',
    'Case terminal order (label face): 2 4 A2 A1 3 1. Flick and hold for at least 0.1 s (the datasheet\'s minimum pulse).',
    'The AC side (purple) and the 5 V side (red and green) never touch. The relay is the only link between them.',
]
for i, t in enumerate(notes):
    tx(30, 860 + i * 24, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'ashby_no_mcu.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
