"""Generate ashby_144.svg: no microcontroller, 4 step relays, 144 hidden states.

Switch 1 fires X4 (Finder 26.08, 4 steps) and X3 (26.06, 3 steps) together; switch 2 fires
Y4 and Y3. 4 and 3 share no factor, so each switch has 12 positions: 12 x 12 = 144.
Contact sequences from the Finder 26 series datasheet (c1 = terminals 1-2, c2 = 3-4):
    26.08: 1 none, 2 c1, 3 none, 4 c2        26.06: 1 none, 2 c2, 3 both
LED logic (found by search over all ladder wirings, each contact used once):
    LED 1 = (X4 c1 AND Y4 c1) OR (X3 c1 AND X3 c2)
    LED 2 = (X4 c2 AND Y4 c2) OR (Y3 c1 AND Y3 c2)
Each switch alone changes the lamps in 100 of 144 states. The earlier wiring, drawn from guessed
sequences, managed only 62 of 144 with the real ones.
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


def dot(x, y, col, r=5, fill=None):
    e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill or col}" stroke="{col}" stroke-width="2.5"/>')


def ground(x, y):
    ln([(x, y), (x, y + 10)], GND, 3)
    for i, h in enumerate((12, 7, 3)):
        ln([(x - h, y + 10 + i * 5), (x + h, y + 10 + i * 5)], GND, 3)


def ac_return(x, y):
    ln([(x, y), (x - 30, y)], AC, 3)
    rect(x - 128, y - 12, 98, 24, '#ffffff', AC, 2.5, 4)
    tx(x - 79, y + 5, 'AC return', 12, 'middle', col=AC)


def spring_toggle(x, y, label):
    dot(x, y, '#000', 5); dot(x + 70, y, '#000', 5)
    e.append(f'<line x1="{x}" y1="{y}" x2="{x + 62}" y2="{y - 22}" stroke="#000" stroke-width="3.5"/>')
    tx(x + 35, y - 34, label, 15, 'middle')
    tx(x + 35, y + 24, 'spring-return', 12, 'middle', 'normal')


def relay(x, y, name, part):
    rect(x, y, 230, 170, '#f3ecff', AC, 3, 12)
    tx(x + 120, y + 34, name, 20, 'middle', col=AC)
    tx(x + 120, y + 56, part, 12, 'middle', 'normal')
    for lab, dy in (('A1', 45), ('A2', 125)):
        dot(x, y + dy, AC, 6, '#ffffff'); tx(x + 14, y + dy + 5, lab, 14, col=AC)
    for lab, dy in (('1–2', 75), ('3–4', 125)):
        dot(x + 230, y + dy, CON, 6, '#ffffff'); tx(x + 216, y + dy + 5, lab, 14, 'end', col=CON)
    return {'A1': (x, y + 45), 'A2': (x, y + 125)}


def cbox(x, y, label):
    """A contact in the ladder: 80 wide, centred on y."""
    rect(x, y - 17, 80, 34, '#eafbe9', CON, 2.5, 6)
    tx(x + 40, y + 5, label, 14, 'middle', col=CON)


def resistor_led(x, y, label):
    rect(x, y - 9, 46, 18, '#ffffff', '#000', 2.5, 2)
    tx(x + 23, y - 16, '220 Ω', 12, 'middle', 'normal')
    ln([(x + 46, y), (x + 80, y)], '#000', 3)
    e.append(f'<polygon points="{x + 80},{y - 14} {x + 80},{y + 14} {x + 102},{y}" fill="{LAMP}" stroke="#000" stroke-width="2.5"/>')
    ln([(x + 103, y - 14), (x + 103, y + 14)], '#000', 3)
    ln([(x + 103, y), (x + 130, y), (x + 130, y + 10)], GND, 3); ground(x + 130, y + 10)
    tx(x + 91, y + 36, label, 16, 'middle')


W, H = 1600, 1180
tx(30, 44, 'Ashby box, 144 hidden states, no microcontroller', 26)
tx(30, 72, 'Each switch fires a 4-step and a 3-step relay together. They only line up again every 12 flicks, so 12 × 12 = 144 hidden states.', 16, weight='normal')

# plug pack
rect(40, 150, 150, 120, '#f3ecff', AC, 3, 10)
tx(115, 192, '12 V AC', 18, 'middle', col=AC); tx(115, 214, 'plug pack, 2 A', 13, 'middle', 'normal', AC)
dot(190, 180, AC, 5); dot(190, 250, AC, 5)
tx(115, 292, 'lower terminal = AC return', 12, 'middle', col=AC)

X4 = relay(560, 130, 'X4', 'Finder 26.08.8.012 (4 steps)')
X3 = relay(560, 330, 'X3', 'Finder 26.06.8.012 (3 steps)')
Y4 = relay(560, 590, 'Y4', 'Finder 26.08.8.012 (4 steps)')
Y3 = relay(560, 790, 'Y3', 'Finder 26.06.8.012 (3 steps)')

# coil feed
ln([(190, 180), (240, 180), (240, 760)], AC)
ln([(240, 300), (280, 300)], AC); dot(240, 300, AC, 4); spring_toggle(280, 300, 'switch 1')
ln([(350, 300), (410, 300)], AC)
ln([(410, X4['A1'][1]), (410, X3['A1'][1])], AC); dot(410, 300, AC, 4)
ln([(410, X4['A1'][1]), X4['A1']], AC); ln([(410, X3['A1'][1]), X3['A1']], AC)
ln([(240, 760), (280, 760)], AC); spring_toggle(280, 760, 'switch 2')
ln([(350, 760), (410, 760)], AC)
ln([(410, Y4['A1'][1]), (410, Y3['A1'][1])], AC); dot(410, 760, AC, 4)
ln([(410, Y4['A1'][1]), Y4['A1']], AC); ln([(410, Y3['A1'][1]), Y3['A1']], AC)
for r in (X4, X3, Y4, Y3):
    ac_return(*r['A2'])
tx(60, 400, 'Switch 1 fires X4 and X3', 14, col=AC)
tx(60, 420, 'at the same time.', 14, col=AC, weight='normal')
tx(60, 860, 'Switch 2 fires Y4 and Y3', 14, col=AC)
tx(60, 880, 'at the same time.', 14, col=AC, weight='normal')

# ladder on the right
LX = 930
rect(880, 120, 690, 720, '#ffffff', '#000', 1.5, 12)
tx(900, 152, 'LED wiring, ladder style', 18)
tx(900, 174, 'Each green box is one relay contact: wire its two terminals in that spot.', 13, weight='normal')
ln([(LX, 210), (LX, 640)], P5, 4)
rect(LX - 26, 190, 52, 22, '#ffffff', P5, 2.5, 4); tx(LX, 206, '5V', 13, 'middle', col=P5)
tx(LX - 34, 206, '', 12)


def rung(y1, y2, a, b, c, d, led):
    for y, p, q in ((y1, a, b), (y2, c, d)):
        ln([(LX, y), (LX + 40, y)], P5, 3)
        cbox(LX + 40, y, p)
        ln([(LX + 120, y), (LX + 160, y)], CON, 3)
        cbox(LX + 160, y, q)
        ln([(LX + 240, y), (LX + 280, y)], CON, 3)
    dot(LX, y1, P5, 4); dot(LX, y2, P5, 4)
    ln([(LX + 280, y1), (LX + 280, y2)], CON, 3)
    ym = (y1 + y2) // 2
    dot(LX + 280, ym, CON, 4)
    ln([(LX + 280, ym), (LX + 320, ym)], CON, 3)
    resistor_led(LX + 320, ym, led)


rung(260, 340, 'X4 1–2', 'Y4 1–2', 'X3 1–2', 'X3 3–4', 'LED 1')
tx(960, 400, 'LED 1 = (X4 1–2 and Y4 1–2) or (X3 1–2 and X3 3–4)', 14, col=CON)
rung(480, 560, 'X4 3–4', 'Y4 3–4', 'Y3 1–2', 'Y3 3–4', 'LED 2')
tx(960, 620, 'LED 2 = (X4 3–4 and Y4 3–4) or (Y3 1–2 and Y3 3–4)', 14, col=CON)
tx(900, 670, 'Boxes in a row are in series: both must be closed.', 13, weight='normal')
tx(900, 690, 'The two rows of a rung are in parallel: either one lights it.', 13, weight='normal')
tx(900, 710, "Top rows tie the two switches together; bottom rows close when that 3-step relay is on step 3.", 13, weight='normal')
tx(900, 750, 'Across all 144 states:', 14)
tx(900, 772, '56 dark,  34 LED 1 only,  34 LED 2 only,  20 both.', 14, weight='normal')
tx(900, 804, 'Either switch on its own changes the lamps in 100 of the 144 states.', 13, weight='normal')

notes = [
    'Purple = 12 V AC coils. Every "AC return" goes back to the plug pack\'s second terminal. Red and green = the 5 V USB charger side; all GND to its −.',
    'Sequences from the Finder datasheet: 26.08  1 none, 2 (1–2), 3 none, 4 (3–4).   26.06  1 none, 2 (3–4), 3 both.  Confirm on the test board.',
    'To reset: flick each switch until all four relays read step 1 (use the meter, or mark the relays). Re-scramble any time by swapping which contacts sit in which box.',
]
for i, t in enumerate(notes):
    tx(30, 1080 + i * 26, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'ashby_144.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
