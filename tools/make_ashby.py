"""Generate ashby_machine.svg: the Ashby unknown machine around the 5-stud uniselector.

The stud-to-lamp wiring was rolled once at random, the way Ashby took values from
random-number tables, then kept only if every stud behaves differently and every
toggle position shows at least 3 lamp patterns:
    LED 1 <- toggle 1 pole A: up = studs {2},    down = studs {3, 5}
    LED 2 <- toggle 2 pole A: up = studs {3, 4}, down = studs {1, 5}
"""
import html, os

P5 = '#e00000'; GND = '#000000'; SIG = '#ff6a00'; CON = '#008a00'; LAMP = '#ffd400'; BUS = '#0050ff'
e = []
GROUPS = {'P': (480, [2], 'toggle 1 up'), 'Q': (560, [3, 5], 'toggle 1 down'),
          'R': (700, [3, 4], 'toggle 2 up'), 'U': (780, [1, 5], 'toggle 2 down')}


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


def ground(x, y):
    ln([(x, y), (x, y + 10)], GND)
    for i, h in enumerate((11, 6, 2)):
        ln([(x - h, y + 10 + i * 5), (x + h, y + 10 + i * 5)], GND)


def diode(x1, x2, y, col):
    m = (x1 + x2) / 2
    ln([(x1, y), (m - 8, y)], col, 2.5); ln([(m + 8, y), (x2, y)], col, 2.5)
    e.append(f'<polygon points="{m - 8},{y - 8} {m - 8},{y + 8} {m + 6},{y}" fill="{col}" stroke="{col}" stroke-width="1.5"/>')
    ln([(m + 7, y - 9), (m + 7, y + 9)], col, 3)


def led(x, y, label):
    e.append(f'<polygon points="{x - 13},{y - 10} {x + 13},{y - 10} {x},{y + 10}" fill="{LAMP}" stroke="#000" stroke-width="2.5"/>')
    ln([(x - 13, y + 10), (x + 13, y + 10)], '#000', 3)
    tx(x + 22, y + 6, label, 16)


def spdt(com, up, down, label):
    """One switch pole: COM below, two throws above. Lever drawn to 'up'."""
    dot(*com, '#000', 4); dot(*up, '#000', 4); dot(*down, '#000', 4, '#ffffff')
    ln([com, (com[0] + (up[0] - com[0]) * 0.85, com[1] + (up[1] - com[1]) * 0.85)], '#000', 3)
    if label:
        tx(com[0] - 14, com[1] + 5, label, 13, 'end')


W, H = 1600, 1360
tx(30, 44, 'Ashby unknown machine: 2 toggles, 2 lamps, a 5-stud uniselector hidden inside', 26)
tx(30, 72, "3-pin toggle version. Each toggle chooses which of its lamp's two LEDs can light, and every flip also steps the hidden stud.", 16, weight='normal')

# uniselector unit block
rect(40, 150, 260, 500, '#1a1a1a', '#000', 2.5, 10)
tx(170, 186, 'uniselector unit', 18, 'middle', col='#ffffff')
tx(170, 208, 'D1 mini + 4 relays', 13, 'middle', 'normal', '#ffffff')
tx(170, 226, '(wiring_unit_v03)', 13, 'middle', 'normal', '#ffd400')
upins = {'5V': 190, 'G': 240, 'COIL IN': 290, 'WIPER': 350}
studs = {n: 420 + (n - 1) * 45 for n in range(1, 6)}
for name, y in upins.items():
    tx(288, y + 5, name, 14, 'end', col='#ffffff'); dot(300, y, '#ffffff', 5, '#1a1a1a')
for n, y in studs.items():
    tx(288, y + 5, f'STUD {n}', 14, 'end', col='#ffffff'); dot(300, y, CON, 5, '#ffffff')

# supply and 5V rail
rect(1180, 120, 300, 90, '#ffd9d9')
tx(1330, 152, '5 V supply, 1 A or more', 16, 'middle'); tx(1330, 174, 'phone charger is fine', 13, 'middle', 'normal')
tx(1192, 196, '+', 16, col=P5); tx(1470, 200, '−', 16, 'end')
ln([(1180, 190), (300, 190)], P5, 3.5)
ln([(370, 190), (370, 350), (300, 350)], P5, 3.5); dot(370, 190, P5, 4)
tx(380, 344, '5V feeds the wiper', 13, col=P5)
ln([(1460, 210), (1460, 225)], GND); ground(1460, 225)
ln([(300, 240), (320, 240), (320, 252)], GND); ground(320, 252)

# stud lines and the diode matrix
for n, y in studs.items():
    ln([(300, y), (850, y)], CON, 3)
for g, (bx, members, desc) in GROUPS.items():
    ln([(bx, 395), (bx, 830)], BUS, 3.5)
    tx(bx, 385, g, 16, 'middle', col=BUS)
    for n in members:
        y = studs[n]
        dot(bx - 46, y, CON, 4)
        ln([(bx - 46, y), (bx - 46, y + 18)], CON, 2.5)
        diode(bx - 46, bx, y + 18, CON)
        dot(bx, y + 18, BUS, 4)
tx(870, 425, '← studs', 13, col=CON)
tx(40, 680, 'One diode per stud in a group,', 13, col=CON)
tx(40, 698, 'stripe towards the blue bus.', 13, col=CON)

# lamps: two LEDs per lamp, one per bus, resistor on the long-leg side
for g, (bx, members, desc) in GROUPS.items():
    rect(bx - 8, 830, 16, 40, '#ffffff', '#000', 2.5, 2)
    ln([(bx, 870), (bx, 890)], BUS, 3)
    e.append(f'<polygon points="{bx - 12},{890} {bx + 12},{890} {bx},{908}" fill="{LAMP}" stroke="#000" stroke-width="2.5"/>')
    ln([(bx - 12, 908), (bx + 12, 908)], '#000', 3)
    ln([(bx, 908), (bx, 960)], '#000', 3)
    tx(bx + 14, 900, 'long', 11, weight='normal'); tx(bx + 14, 922, 'short', 11, weight='normal')
tx(470, 846, '220 Ω', 12, 'end', 'normal')
for (gu, gd, cx, lamp, tname) in (('P', 'Q', 520, 'lamp 1', 'toggle 1'), ('R', 'U', 740, 'lamp 2', 'toggle 2')):
    xu, xd = GROUPS[gu][0], GROUPS[gd][0]
    rect(xu - 30, 878, xd - xu + 60, 42, 'none', '#c98a00', 2.5, 18, '6 4')
    tx(xu - 36, 904, lamp, 13, 'end', col='#c98a00')
    # toggle: throws at the bottom of each LED, COM below to GND
    dot(xu, 960, '#000', 4); dot(xd, 960, '#000', 4, '#ffffff')
    dot(cx, 1015, '#000', 4)
    ln([(cx, 1015), (cx + (xu - cx) * 0.85, 1015 + (960 - 1015) * 0.85)], '#000', 3)
    tx(xu - 8, 980, 'up', 12, 'end', 'normal'); tx(xd + 8, 980, 'down', 12, 'start', 'normal')
    tx(cx + 14, 1032, tname + ' COM', 13)
    ln([(cx, 1015), (cx, 1040)], GND); ground(cx, 1040)
tx(40, 760, 'Each lamp = two LEDs under one cover.', 13, col='#c98a00')
tx(40, 778, 'The toggle grounds one or the other,', 13, col='#c98a00', weight='normal')
tx(40, 796, 'so only the LED matching its position', 13, col='#c98a00', weight='normal')
tx(40, 814, 'can light.', 13, col='#c98a00', weight='normal')

# SuperMini: reads each toggle's "up" throw, pulses COIL IN
rect(1200, 1000, 220, 200, '#cfe6ff')
tx(1310, 1030, 'ESP32-S3', 16, 'middle'); tx(1310, 1050, 'SuperMini', 16, 'middle')
tx(1310, 1070, 'flip → one pulse', 12, 'middle', 'normal')
for name, y in (('GP3', 1100), ('GP4', 1130), ('GP5', 1170)):
    tx(1208, y + 5, name, 14)
tx(1412, 1105, '5V', 14, 'end'); tx(1412, 1170, 'GND', 14, 'end')
ln([(1420, 1165), (1450, 1165), (1450, 1175)], GND); ground(1450, 1175)
ln([(1480, 165), (1540, 165), (1540, 1100), (1420, 1100)], P5, 3)
# sense wires from each toggle's up throw (= short leg of that LED)
ln([(480, 940), (440, 940), (440, 1100), (1200, 1100)], SIG, 3); dot(480, 940, SIG, 4)
ln([(700, 940), (660, 940), (660, 1130), (1200, 1130)], SIG, 3); dot(700, 940, SIG, 4)
tx(1060, 1094, 'GP3 ← toggle 1 up pin', 12, 'end', col=SIG)
tx(1060, 1124, 'GP4 ← toggle 2 up pin', 12, 'end', col=SIG)
# GP5 -> COIL IN
ln([(1200, 1170), (930, 1170), (930, 110), (340, 110), (340, 290), (300, 290)], SIG, 3.5)
tx(640, 104, 'GP5 → COIL IN: one pulse per flip', 13, 'middle', col=SIG)

# the rolled wiring table
rect(960, 255, 520, 390, '#ffffff', '#000', 1.5, 10)
tx(980, 285, 'The rolled wiring (5 studs × 4 toggle positions)', 15)
cols = ['stud', 'both up', '1 down', '2 down', 'both down']
for j, c in enumerate(cols):
    tx(990 + j * 98, 320, c, 13)
C = ((1, 1), (0, 1), (1, 0), (0, 0))
for n in range(1, 6):
    y = 320 + n * 30
    tx(990, y, str(n), 14)
    for j, (a, b) in enumerate(C):
        l1 = n in GROUPS['P' if a else 'Q'][1]
        l2 = n in GROUPS['R' if b else 'U'][1]
        v = ('1' if l1 else '·') + '  ' + ('2' if l2 else '·')
        tx(1088 + j * 98, y, v, 15, col='#e00000' if (l1 or l2) else '#000', weight='bold' if (l1 or l2) else 'normal')
tx(980, 500, '1 = LED 1 on, 2 = LED 2 on, · = off.', 13, weight='normal')
tx(980, 522, 'Starts dark: both up, wiper on stud 1.', 13, weight='normal')
tx(980, 544, 'Every stud behaves differently, and every', 13, weight='normal')
tx(980, 562, 'toggle position shows 3 or 4 lamp patterns.', 13, weight='normal')
tx(980, 590, 'Re-roll any time: change which studs get a', 13, weight='normal')
tx(980, 608, 'diode on which bus. Ashby used random tables.', 13, weight='normal')

notes = [
    "3-pin toggles: COM to GND, the two outer pins to the short legs of that lamp's two LEDs. LED long legs go through 220 Ω to their bus.",
    "The SuperMini reads each toggle's up pin with its internal pull-up: LOW when the toggle grounds it, HIGH when it doesn't. Never above 3.3 V there.",
    "Which outer pin is up is opposite to the lever on most toggles. If a lamp is lit with both up and the wiper on stud 1, swap that toggle's two outer wires.",
    "Shared grounds: supply −, SuperMini GND, uniselector G, toggle COMs. The uniselector knows nothing about lamps; the pattern lives in the diodes.",
]
for i, t in enumerate(notes):
    tx(30, 1240 + i * 26, t, 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'ashby_machine.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
