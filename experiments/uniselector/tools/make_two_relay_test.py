"""Generate two_relay_test.svg: two Finder 26.04.8.012 step relays, one LED per contact.

Terminal order as printed on the case (label face, screws at the bottom): 2 4 A2 A1 3 1.
Contact 1 = 1-2, contact 2 = 3-4. Coil = A1-A2.
Each LED shows one contact, so the board reads out the relay's step sequence directly.
"""
import html, os

COIL = '#7a1fd6'; P5 = '#e00000'; GND = '#000000'; CON = '#008a00'; LAMP = '#ffd400'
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
    ln([(x, y), (x, y + 8)], GND, 3)
    for i, h in enumerate((11, 7, 3)):
        ln([(x - h, y + 8 + i * 5), (x + h, y + 8 + i * 5)], GND, 3)


def hop_h(x1, x2, y, hx, col):
    """Horizontal wire from x1 to x2 (x1 > x2) at y, hopping over a vertical wire at hx."""
    ln([(x1, y), (hx + 10, y)], col)
    e.append(f'<path d="M {hx + 10} {y} A 10 10 0 0 0 {hx - 10} {y}" fill="none" stroke="{col}" stroke-width="3.5"/>')
    ln([(hx - 10, y), (x2, y)], col)


TERMS = ['2', '4', 'A2', 'A1', '3', '1']
TY = 330  # terminal row


def relay(x0, name):
    rect(x0, 160, 320, TY - 160, '#f3ecff', COIL, 3, 12)
    tx(x0 + 160, 200, name, 20, 'middle', col=COIL)
    tx(x0 + 160, 224, 'Finder 26.04.8.012', 14, 'middle', 'normal')
    tx(x0 + 160, 244, 'drawn from the label face', 12, 'middle', 'normal', '#555')
    pins = {}
    for i, t in enumerate(TERMS):
        x = x0 + 30 + i * 52
        col = COIL if t.startswith('A') else CON
        tx(x, TY - 14, t, 16, 'middle', col=col)
        dot(x, TY, col, 7, '#ffffff')
        pins[t] = (x, TY)
    return pins


def led_leg(x, label):
    """From a contact's out terminal straight down: 220R, LED, ground."""
    ln([(x, TY + 7), (x, 460)], CON)
    rect(x - 8, 460, 16, 40, '#ffffff', '#000', 2.5, 2)
    ln([(x, 500), (x, 513)], '#000', 3)
    e.append(f'<polygon points="{x - 13},{513} {x + 13},{513} {x},{535}" fill="{LAMP}" stroke="#000" stroke-width="2.5"/>')
    ln([(x - 13, 536), (x + 13, 536)], '#000', 3)
    ln([(x, 536), (x, 552)], GND, 3)
    ground(x, 552)
    tx(x, 600, label, 13, 'middle', col=CON)


def switch_v(x, ytop, ybot, label, side=1):
    dot(x, ytop, '#000', 5); dot(x, ybot, '#000', 5)
    e.append(f'<line x1="{x}" y1="{ybot}" x2="{x - 24 * side}" y2="{ytop + 8}" stroke="#000" stroke-width="3.5"/>')
    a = 'start' if side > 0 else 'end'
    tx(x + 16 * side, (ytop + ybot) // 2, label, 15, a)
    tx(x + 16 * side, (ytop + ybot) // 2 + 18, 'spring-return', 12, a, 'normal')


W, H = 1400, 1010
tx(30, 42, 'Two step relays: wiring + step test (one LED per contact)', 26)
tx(30, 70, 'Flick a switch: its relay steps once and stays. Its two LEDs show which contacts are now closed.', 16, weight='normal')

X = relay(380, 'relay X')
Y = relay(800, 'relay Y')

# ---- 5 V side (red): contact "in" ends 1 and 3
rect(1110, 88, 260, 58, '#ffd9d9', P5, 3, 10)
tx(1240, 112, '5 V USB charger', 16, 'middle', col=P5)
tx(1240, 132, '+ = red wires,  − = every ground', 12, 'middle', 'normal', P5)
# feed to X: over the top, down the gap between the relays
ln([(1110, 117), (760, 117), (760, 380), (X['3'][0], 380)], P5)
ln([(X['1'][0], 380), (X['1'][0], TY + 7)], P5); dot(X['1'][0], 380, P5, 4)
ln([(X['3'][0], 380), (X['3'][0], TY + 7)], P5)
# feed to Y: down the right side
ln([(1290, 146), (1290, 380), (Y['3'][0], 380)], P5)
ln([(Y['1'][0], 380), (Y['1'][0], TY + 7)], P5); dot(Y['1'][0], 380, P5, 4)
ln([(Y['3'][0], 380), (Y['3'][0], TY + 7)], P5)

# ---- LEDs (green): contact "out" ends 2 and 4
led_leg(X['2'][0], 'X 1–2')
led_leg(X['4'][0], 'X 3–4')
led_leg(Y['2'][0], 'Y 1–2')
led_leg(Y['4'][0], 'Y 3–4')

# ---- coil side (purple): 12 V supply bottom centre
rect(690, 700, 200, 100, '#f3ecff', COIL, 3, 10)
tx(790, 738, '12 V supply', 18, 'middle', col=COIL)
tx(790, 758, 'see note 1', 12, 'middle', 'normal', COIL)
tx(802, 718, 'T1', 12, 'start', col=COIL); tx(802, 794, 'T2', 12, 'start', col=COIL)
dot(790, 700, COIL, 5); dot(790, 800, COIL, 5)

SW1, SW2 = 730, 1190
# X A1 -> switch 1 -> T1
ln([(X['A1'][0], TY + 7), (X['A1'][0], 420), (SW1, 420), (SW1, 500)], COIL)
switch_v(SW1, 500, 570, 'switch 1', -1)
ln([(SW1, 570), (SW1, 660), (790, 660), (790, 700)], COIL)
dot(790, 660, COIL, 5)
# Y A1 -> switch 2 -> T1 (hops over Y A2)
ln([(Y['A1'][0], TY + 7), (Y['A1'][0], 420), (SW2, 420), (SW2, 500)], COIL)
switch_v(SW2, 500, 570, 'switch 2', 1)
ln([(SW2, 570), (SW2, 660)], COIL)
hop_h(SW2, 790, 660, Y['A2'][0], COIL)
# A2s -> T2 along the bottom
ln([(X['A2'][0], TY + 7), (X['A2'][0], 860), (Y['A2'][0], 860), (Y['A2'][0], TY + 7)], COIL)
ln([(790, 800), (790, 860)], COIL); dot(790, 860, COIL, 5)
tx(560, 884, 'coil return: both A2 to T2', 13, 'start', 'normal', COIL)

notes = [
    '1. Coil supply: the part code says 12 V AC. If you use 12 V DC, keep every pulse short (a flick, never held).',
    '2. Resistors are 220 Ω. LED long leg (anode) towards the resistor. Purple and red/green sides never touch.',
    '3. Wires that cross without a dot are not joined. The hop is where switch 2\'s wire jumps over Y A2.',
    '4. Test: from power-on, flick switch 1 and write down the X LEDs after each flick until the pattern repeats.',
]
for i, t in enumerate(notes):
    tx(30, 920 + i * 22, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'two_relay_test.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
