"""Generate ashby_machine.svg: 2 switches, 2 LEDs, the 5-stud uniselector hidden inside.

The switches only make the uniselector step. The LEDs hang off the studs, and
which stud lights which LED is the random part, fixed in the wiring:
    stud 1: dark   stud 2: LED 1   stud 3: both   stud 4: LED 2   stud 5: LED 1
Starts dark, and no two steps in a row look the same (including 5 -> 1).
"""
import html, os

P5 = '#e00000'; GND = '#000000'; SIG = '#ff6a00'; CON = '#008a00'; LAMP = '#ffd400'
e = []


def ln(pts, col, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p = ' '.join(f'{x},{y}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"{d}/>')


def tx(x, y, t, size=15, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def rect(x, y, w, h, fill, stroke='#000', sw=2.5, rx=8):
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def dot(x, y, col='#000', r=5, fill=None):
    e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill or col}" stroke="{col}" stroke-width="2.5"/>')


def ground(x, y):
    ln([(x, y), (x, y + 10)], GND)
    for i, h in enumerate((11, 6, 2)):
        ln([(x - h, y + 10 + i * 5), (x + h, y + 10 + i * 5)], GND)


def diode_down(x, y1, y2):
    m = (y1 + y2) / 2
    ln([(x, y1), (x, m - 8)], CON, 3); ln([(x, m + 8), (x, y2)], CON, 3)
    e.append(f'<polygon points="{x - 9},{m - 8} {x + 9},{m - 8} {x},{m + 6}" fill="{CON}" stroke="{CON}" stroke-width="1.5"/>')
    ln([(x - 10, m + 7), (x + 10, m + 7)], CON, 3)


def led(x, y, label):
    """LED pointing down: long leg at top, short leg at bottom."""
    e.append(f'<polygon points="{x - 14},{y - 12} {x + 14},{y - 12} {x},{y + 10}" fill="{LAMP}" stroke="#000" stroke-width="2.5"/>')
    ln([(x - 14, y + 11), (x + 14, y + 11)], '#000', 3)
    tx(x + 24, y + 6, label, 17)
    tx(x - 22, y - 8, 'long', 12, 'end', 'normal'); tx(x - 22, y + 16, 'short', 12, 'end', 'normal')


def toggle(x, y, label):
    """3-pin toggle on its side: middle pin at (x, y), outer pins up and down."""
    dot(x, y, '#000', 5); dot(x + 50, y - 22, '#000', 5); dot(x + 50, y + 22, '#000', 5, '#ffffff')
    ln([(x, y), (x + 45, y - 19)], '#000', 3.5)
    tx(x + 25, y - 34, label, 15, 'middle')
    tx(x - 10, y - 8, 'middle', 12, 'end', 'normal')


W, H = 1600, 1110
tx(30, 44, 'Ashby unknown machine: 2 switches, 2 LEDs, a 5-stud uniselector hidden inside', 26)
tx(30, 72, 'Flip either switch, either way: the uniselector steps one stud. The LEDs show the stud through random wiring, never the switches.', 16, weight='normal')

# uniselector unit block
rect(40, 150, 260, 470, '#1a1a1a', '#000', 2.5, 10)
tx(170, 186, 'uniselector unit', 18, 'middle', col='#ffffff')
tx(170, 208, 'D1 mini + 4 relays', 13, 'middle', 'normal', '#ffffff')
tx(170, 226, '(wiring_unit_v03)', 13, 'middle', 'normal', '#ffd400')
upins = {'5V': 190, 'G': 240, 'COIL IN': 290, 'WIPER': 340}
studs = {n: 400 + (n - 1) * 48 for n in range(1, 6)}
for name, y in upins.items():
    tx(288, y + 5, name, 14, 'end', col='#ffffff'); dot(300, y, '#ffffff', 5, '#1a1a1a')
for n, y in studs.items():
    tx(288, y + 5, f'STUD {n}', 14, 'end', col='#ffffff'); dot(300, y, CON, 5, '#ffffff')

# supply, 5V rail, wiper feed
rect(1220, 120, 300, 90, '#ffd9d9')
tx(1370, 152, '5 V supply, 1 A or more', 16, 'middle'); tx(1370, 174, 'phone charger is fine', 13, 'middle', 'normal')
tx(1232, 198, '+', 16, col=P5); tx(1508, 198, '−', 16, 'end')
ln([(1220, 190), (300, 190)], P5, 3.5)
ln([(370, 190), (370, 340), (300, 340)], P5, 3.5); dot(370, 190, P5, 4)
tx(380, 334, '5V feeds the wiper', 13, col=P5)
ln([(1500, 210), (1500, 222)], GND); ground(1500, 222)
ln([(300, 240), (320, 240), (320, 250)], GND); ground(320, 250)

# LED nets: LED 1 net at x=700, LED 2 net at x=860
N1, N2 = 700, 860
tx(30, 660, 'Stud 1 is not connected: dark.', 13, col=CON)
ln([(300, studs[2]), (N1, studs[2])], CON, 3.5); dot(N1, studs[2], CON, 4)
ln([(300, studs[5]), (N1, studs[5])], CON, 3.5); dot(N1, studs[5], CON, 4)
ln([(300, studs[4]), (N2, studs[4])], CON, 3.5); dot(N2, studs[4], CON, 4)
y3 = studs[3]
ln([(300, y3), (780, y3)], CON, 3.5); dot(620, y3, CON, 4)
diode_down(620, y3, y3 + 26)
ln([(620, y3 + 26), (N1, y3 + 26)], CON, 3); dot(N1, y3 + 26, CON, 4)
diode_down(780, y3, y3 + 26)
ln([(780, y3 + 26), (N2, y3 + 26)], CON, 3); dot(N2, y3 + 26, CON, 4)
tx(330, y3 - 10, 'stud 3 lights both, so it goes through two diodes', 13, col=CON)
tx(330, y3 + 22, '(stripe end towards the LEDs)', 12, col=CON, weight='normal')
for x, top, lab in ((N1, studs[2], 'LED 1'), (N2, studs[4], 'LED 2')):
    ln([(x, top), (x, 660)], CON, 3.5)
    rect(x - 9, 660, 18, 46, '#ffffff', '#000', 2.5, 2)
    tx(x + 16, 690, '220 Ω', 13, weight='normal')
    ln([(x, 706), (x, 738)], '#000', 3)
    led(x, 750, lab)
    ln([(x, 761), (x, 790)], GND); ground(x, 790)

# table
rect(1020, 270, 500, 300, '#ffffff', '#000', 1.5, 10)
tx(1040, 302, 'The random wiring', 17)
tx(1040, 334, 'stud', 14); tx(1160, 334, 'LED 1', 14); tx(1260, 334, 'LED 2', 14)
for n, (a, b) in {1: (0, 0), 2: (1, 0), 3: (1, 1), 4: (0, 1), 5: (1, 0)}.items():
    y = 334 + n * 28
    tx(1040, y, str(n), 15)
    tx(1160, y, 'ON' if a else 'off', 15, col='#e00000' if a else '#000', weight='bold' if a else 'normal')
    tx(1260, y, 'ON' if b else 'off', 15, col='#e00000' if b else '#000', weight='bold' if b else 'normal')
tx(1040, 520, 'Starts dark. No two steps in a row look the same.', 13, weight='normal')
tx(1040, 542, 'Re-roll by moving stud wires between the LEDs.', 13, weight='normal')

# switches -> SuperMini -> COIL IN
rect(1220, 700, 220, 220, '#cfe6ff')
tx(1330, 730, 'ESP32-S3', 16, 'middle'); tx(1330, 750, 'SuperMini', 16, 'middle')
tx(1330, 770, 'flip → one pulse', 12, 'middle', 'normal')
for name, y in (('GP3', 800), ('GP4', 850), ('GP5', 900)):
    tx(1228, y + 5, name, 14)
tx(1432, 805, '5V', 14, 'end'); tx(1432, 880, 'GND', 14, 'end')
ln([(1440, 875), (1470, 875), (1470, 885)], GND); ground(1470, 885)
ln([(1520, 165), (1560, 165), (1560, 800), (1440, 800)], P5, 3)
for y, lab, gp in ((770, 'switch 1', 800), (850, 'switch 2', 850)):
    toggle(1060, y + 22, lab)
    ln([(1110, y), (1180, y), (1180, gp), (1220, gp)], SIG, 3)
    ln([(1060, y + 22), (1030, y + 22), (1030, y + 32)], GND); ground(1030, y + 32)
tx(1130, 970, 'third pin unused', 12, 'middle', 'normal')
ln([(1220, 900), (1200, 900), (1200, 945), (960, 945), (960, 110), (340, 110), (340, 290), (300, 290)], SIG, 3.5)
tx(650, 104, 'GP5 → COIL IN: one pulse per flip', 13, 'middle', col=SIG)

notes = [
    'Switches: middle pin to GND, one outer pin to the SuperMini (GP3 or GP4), the other outer pin unused. Any flip, either way, is one step.',
    'LEDs: long leg through the 220 Ω to the studs, short leg to GND.',
    'Wires that cross without a dot are not joined.',
    'Honest limit: the lamps follow the hidden stud only, so they repeat every 5 flips. People who do not count will not see it; a note-taker will.',
]
for i, t in enumerate(notes):
    tx(30, 990 + i * 26, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'ashby_machine.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
