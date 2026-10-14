"""Generate ashby_machine.svg: two toggles, two LEDs, the 4-stud uniselector hidden inside."""
import html, math, os

P5 = '#e00000'; GND = '#000000'; SIG = '#ff6a00'; CON = '#008a00'; LAMP = '#ffd400'; BRASS = '#c98a00'
e = []


def ln(pts, col, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"{d}/>')


def tx(x, y, t, size=15, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def rect(x, y, w, h, fill, stroke='#000', sw=2.5, rx=8, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def dot(x, y, col='#000', r=5, fill=None):
    e.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill or col}" stroke="{col}" stroke-width="2.5"/>')


def ground(x, y):
    ln([(x, y), (x, y + 12)], GND)
    for i, h in enumerate((12, 7, 3)):
        ln([(x - h, y + 12 + i * 5), (x + h, y + 12 + i * 5)], GND)


def diode(x1, x2, y):
    """Horizontal diode pointing right, between x1 and x2."""
    m = (x1 + x2) / 2
    ln([(x1, y), (m - 9, y)], CON, 3); ln([(m + 9, y), (x2, y)], CON, 3)
    e.append(f'<polygon points="{m - 9},{y - 9} {m - 9},{y + 9} {m + 7},{y}" fill="{CON}" stroke="{CON}" stroke-width="2"/>')
    ln([(m + 8, y - 10), (m + 8, y + 10)], CON, 3)


def led(x, y, label, lit=False):
    """LED pointing down: anode at (x, y-20), cathode at (x, y+20)."""
    if lit:
        for a in range(0, 360, 45):
            r = math.radians(a)
            ln([(x + 26 * math.cos(r), y + 26 * math.sin(r)), (x + 36 * math.cos(r), y + 36 * math.sin(r))], BRASS)
    e.append(f'<polygon points="{x - 13},{y - 10} {x + 13},{y - 10} {x},{y + 10}" fill="{LAMP if lit else "#ffffff"}" stroke="#000" stroke-width="2.5"/>')
    ln([(x - 13, y + 10), (x + 13, y + 10)], '#000', 3)
    tx(x + 22, y + 5, label, 16)


def toggle(x, y, label):
    dot(x, y, '#000', 4); dot(x + 40, y - 18, '#000', 4); dot(x + 40, y + 18, '#000', 4, '#ffffff')
    ln([(x, y), (x + 36, y - 16)], '#000', 3)
    tx(x + 20, y - 30, label, 14, 'middle')


W, H = 1600, 1060
tx(30, 44, 'Ashby unknown machine: 2 toggles, 2 LEDs, a 4-stud uniselector hidden inside', 26)
tx(30, 72, 'Every flip of either toggle, either way, steps the uniselector one stud. The LEDs show which stud it is on, through copper, not code.', 16, weight='normal')

# D1 mini
rect(60, 140, 220, 380, '#cfe0ff')
tx(170, 172, 'Wemos D1 mini', 18, 'middle'); tx(170, 192, 'uniselector firmware', 13, 'middle', 'normal')
for name, y in (('5V', 240), ('G', 290), ('D5', 380), ('D7', 480)):
    tx(272, y + 5, name, 15, 'end')
tx(170, 340, 'D1, D2, D6 → relays', 13, 'middle', 'normal')
tx(170, 358, 'as in build v0.2', 13, 'middle', 'normal')

# toggles
for y, name, pin in ((380, 'toggle 1', 'D5'), (480, 'toggle 2', 'D7')):
    ln([(280, y), (400, y)], SIG)
    toggle(400, y, name)
    ln([(440, y + 18), (480, y + 18), (480, 560)], GND)
ln([(480, 560), (480, 570)], GND); ground(480, 570)
tx(500, 600, 'Toggle COM to the pin, one end to G.', 13, weight='normal')
tx(500, 618, 'Either flip, either way = one step.', 13, weight='normal')
ln([(280, 290), (300, 290), (300, 620)], GND); ground(300, 620)

# hidden uniselector box
ux, uy = 620, 150
rect(ux, uy, 300, 400, '#1a1a1a', '#000', 2.5, 10)
tx(ux + 150, uy + 40, 'the uniselector', 18, 'middle', col='#ffffff')
tx(ux + 150, uy + 62, '3 chained relays, build v0.2', 13, 'middle', 'normal', '#ffffff')
tx(ux + 150, uy + 84, '(hidden inside the box)', 13, 'middle', 'normal', '#ffd400')
pts = {'WIPER': uy + 130, 'STUD 1': uy + 190, 'STUD 2': uy + 250, 'STUD 3': uy + 310, 'STUD 4': uy + 370}
for name, y in pts.items():
    tx(ux + 285, y + 5, name, 14, 'end', col='#ffffff')
    dot(ux + 300, y, CON, 6, '#ffffff')

# 5V feeds the wiper
ln([(280, 240), (560, 240), (560, 110), (1000, 110), (1000, pts['WIPER']), (ux + 300, pts['WIPER'])], P5, 3.5)
tx(800, 102, '5V feeds the wiper', 14, 'middle', col=P5)

# LEDs
L1x, L2x, Ly = 1300, 1460, 500
ax1, ax2 = L1x, L2x  # anode rails come down to the LEDs
# stud 1 -> LED1 anode rail
ln([(ux + 300, pts['STUD 1']), (L1x, pts['STUD 1']), (L1x, Ly - 20)], CON, 3.5)
# stud 2 and stud 4 tied -> LED2 anode rail
ln([(ux + 300, pts['STUD 2']), (L2x, pts['STUD 2']), (L2x, Ly - 20)], CON, 3.5)
ln([(ux + 300, pts['STUD 4']), (1060, pts['STUD 4']), (1060, 660), (1560, 660), (1560, pts['STUD 2']), (L2x, pts['STUD 2'])], CON, 3.5)
dot(L2x, pts['STUD 2'], CON, 4)
tx(1100, 654, 'stud 4 joins stud 2', 13, col=CON)
# stud 3 -> two diodes -> both anodes
s3 = pts['STUD 3']
ln([(ux + 300, s3), (1100, s3)], CON, 3.5); dot(1100, s3, CON, 4)
ln([(1100, s3), (1100, s3 - 40), (1180, s3 - 40)], CON, 3)
diode(1180, 1260, s3 - 40); ln([(1260, s3 - 40), (L1x, s3 - 40)], CON, 3); dot(L1x, s3 - 40, CON, 4)
ln([(1100, s3), (1180, s3)], CON, 3)
diode(1180, 1260, s3); ln([(1260, s3), (1400, s3), (1400, s3 - 20), (L2x, s3 - 20)], CON, 3); dot(L2x, s3 - 20, CON, 4)
tx(1220, s3 - 58, 'D1', 13, 'middle', col=CON); tx(1220, s3 + 26, 'D2', 13, 'middle', col=CON)
tx(1100, s3 + 60, 'stud 3 lights both,', 13, col=CON)
tx(1100, s3 + 76, 'through two diodes', 13, col=CON)

for x, lab in ((L1x, 'LED 1'), (L2x, 'LED 2')):
    led(x, Ly, lab)
    ln([(x, Ly + 10), (x, Ly + 40)], '#000', 3)
    rect(x - 8, Ly + 40, 16, 40, '#ffffff', '#000', 2.5, 2)
    tx(x + 14, Ly + 66, '220 Ω', 12, weight='normal')
    ln([(x, Ly + 80), (x, Ly + 100)], GND); ground(x, Ly + 100)

# truth table
ty = 730
tx(30, ty, 'What the LEDs show', 20)
rows = [('stud', 'LED 1', 'LED 2'), ('1', 'ON', 'off'), ('2', 'off', 'ON'), ('3', 'ON', 'ON'), ('4', 'off', 'ON')]
for i, r in enumerate(rows):
    y = ty + 34 + i * 30
    for j, v in enumerate(r):
        col = '#e00000' if v == 'ON' else '#000'
        tx(40 + j * 110, y, v, 16, weight='bold' if i == 0 or v == 'ON' else 'normal', col=col)
tx(30, ty + 200, 'Never dark, and never the same twice in a row.', 15)

nx = 520
tx(nx, ty, 'Why it works as an unknown machine', 20)
notes = [
    'The person at the box sees toggles and lamps, and looks for a rule linking them.',
    'There isn\'t one. The lamps follow the hidden stud, which moves on every flip.',
    'So the same toggle positions give different lamps each time they come round.',
    '',
    'Honest limit: 4 studs repeat every 4 flips, so a patient person cracks it.',
    'Ashby\'s 25-position selectors took far longer to see through. A 4th relay',
    '(you have one) makes 5 studs; it needs a 3.3 V buck for the coils first.',
    '',
    'No diodes on hand? Wire stud 3 to LED 1 only: LED 1, 2, 1, 2. Still never dark.',
]
for i, t in enumerate(notes):
    tx(nx, ty + 34 + i * 26, t, 15, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'ashby_machine.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
