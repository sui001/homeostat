"""Generate both_sides.svg: control side and switched side in one picture, joined by relays."""
import html, math, os

CTL = '#0050ff'; SW = '#e00000'; OFF = '#000000'; BRASS = '#c98a00'; LAMP = '#ffd400'; SIG = '#ff6a00'
e = []


def ln(pts, col=OFF, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{d}/>')


def tx(x, y, t, size=16, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def rect(x, y, w, h, fill, stroke='#000', sw=2.5, rx=8, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def circ(x, y, r, fill, stroke='#000', w=2.5):
    e.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')


def lamp(x, y, lit):
    if lit:
        for a in range(0, 360, 45):
            r = math.radians(a)
            ln([(x + 24 * math.cos(r), y + 24 * math.sin(r)), (x + 34 * math.cos(r), y + 34 * math.sin(r))], BRASS)
    c = SW if lit else OFF
    circ(x, y, 18, LAMP if lit else '#ffffff', c, 3)
    ln([(x - 12, y - 12), (x + 12, y + 12)], c, 2.5); ln([(x - 12, y + 12), (x + 12, y - 12)], c, 2.5)


def flag(x, y, label, col):
    ln([(x, y), (x, y - 14)], col, 3)
    rect(x - 26, y - 34, 52, 20, '#ffffff', col, 2.5, 4)
    tx(x, y - 19, label, 12, 'middle', col=col)


def coil(x, y, active, label):
    c = CTL if active else OFF
    rect(x, y - 16, 70, 32, '#cfdcff' if active else '#ffffff', c, 3, 6)
    for i in range(5):                       # winding
        xx = x + 10 + i * 12
        ln([(xx, y - 10), (xx + 6, y + 10)], c, 2)
    tx(x + 35, y + 34, label, 13, 'middle', col=c)


W, H = 1600, 1000
tx(30, 44, 'Both sides at once: what flips the switch, and what the switch switches', 28)
tx(30, 74, 'Right now the wiper is on 2. Blue = current in the control circuit. Red = current in the switched circuit. Black = no current.', 17, weight='normal')

# zones
rect(20, 100, 790, 760, '#eef4ff', CTL, 2, 12)
rect(810, 100, 770, 760, '#eefbee', '#008a00', 2, 12)
tx(40, 132, 'CONTROL SIDE: decides which magnet pulls', 19, col=CTL)
tx(40, 154, 'ESP + ULN2003 + relay coils, 12 V. In a real uniselector this is the coil and ratchet.', 14, weight='normal')
tx(830, 132, 'SWITCHED SIDE: the uniselector\'s output', 19, col='#008a00')
tx(830, 154, 'Wiper + contacts + whatever you hang on them. In a real one: the wiper arm and studs.', 14, weight='normal')

rows = {'STEP': 230, 'P1': 380, 'P2': 520, 'P3': 660}
active = 'P2'

# input button -> ESP
by = 300
ln([(70, by), (120, by)], SIG); circ(70, by, 4, '#000'); circ(40, by, 4, '#000')
ln([(40, by), (70, by - 16)], OFF, 3)
tx(30, by - 30, 'COIL IN', 13)
ln([(40, by), (40, by + 22)], OFF); ln([(28, by + 22), (52, by + 22)], OFF); ln([(33, by + 27), (47, by + 27)], OFF)

rect(120, 190, 160, 540, '#cfe6ff')
tx(200, 220, 'ESP32-S3', 16, 'middle'); tx(200, 240, 'decides', 13, 'middle', 'normal')
tx(128, by + 5, 'GP1', 13)
rect(390, 190, 150, 540, '#ffe2b8')
tx(465, 215, 'ULN2003', 16, 'middle'); tx(465, 235, 'muscle', 13, 'middle', 'normal')

gp = {'STEP': 3, 'P1': 4, 'P2': 5, 'P3': 6}
for k, (name, y) in enumerate(rows.items()):
    act = name == active
    sc = SIG if act else OFF
    cc = CTL if act else OFF
    w = 5 if act else 2.5
    tx(272, y + 5, f'GP{gp[name]}' + (' HIGH' if act else ''), 13, 'end', col=SIG if act else OFF)
    ln([(280, y), (390, y)], sc, w)
    tx(398, y + 5, f'IN{k + 1}', 12); tx(532, y + 5, f'OUT{k + 1}', 12, 'end')
    ln([(540, y), (650, y)], cc, w)
    coil(650, y, act, 'STEP coil' if name == 'STEP' else f'coil {name}')
    ln([(720, y), (750, y)], cc, w)
    flag(750, y, '+12V', CTL if act else OFF)
tx(470, 790, 'Current in the blue loop: 12 V → coil P2 → ULN OUT3 → ground.', 14, 'middle', col=CTL)
tx(470, 812, 'The ULN only connects a coil to ground when the ESP says so.', 14, 'middle', 'normal')
tx(685, rows['STEP'] + 54, 'noise only: has no contact', 13, 'middle', col=OFF, weight='normal')

# relay boxes straddling the line
for name in ('P1', 'P2', 'P3'):
    y = rows[name]
    act = name == active
    rect(630, y - 50, 360, 100, 'none', '#000', 2.5, 10, '9 5')
    tx(640, y - 58, f'relay {name}: one part', 13, col='#000')
ln([(810, 170), (810, 850)], '#000', 3, '4 6')
tx(800, 885, 'No wire crosses this line. The coil\'s magnetism closes the contact.', 15, 'middle')

# switched side
bus = 850
ret = 1300
batx = 1460
top, bot = 300, 780
for k, name in enumerate(('P1', 'P2', 'P3')):
    y = rows[name]
    act = name == active
    c = SW if act else OFF
    circ(bus, y, 5, SW)
    ln([(bus, y), (880, y)], SW, 4)
    circ(880, y, 5, '#000')
    if act:
        ln([(880, y), (950, y)], SW, 6)
        ln([(782, y - 22), (905, y - 22)], CTL, 2.5, '5 4')
        tx(912, y - 18, 'magnet pulls', 12, 'start', col=CTL)
    else:
        ln([(880, y), (942, y - 26)], OFF, 4)
    circ(950, y, 5, '#000')
    tx(915, y + 30, f'contact {k + 1}' + (' CLOSED' if act else ' open'), 13, 'middle', col=c)
    ln([(950, y), (1160, y)], c, 5 if act else 2.5)
    lamp(1180, y, act)
    tx(1180, y - 42, f'lamp {k + 1}', 13, 'middle', col=c)
    ln([(1198, y), (ret, y)], c, 5 if act else 2.5)
    circ(ret, y, 5, c)

# wiper bus and battery loop
ln([(bus, rows['P1']), (bus, rows['P2'])], OFF, 4)
ln([(bus, rows['P2']), (bus, bot), (batx, bot), (batx, 570)], SW, 5)
ln([(bus, rows['P3']), (bus, rows['P3'])], SW, 4)
tx(bus - 8, rows['P1'] - 30, 'WIPER', 15, 'start', col=SW)
ln([(ret, rows['P1']), (ret, top)], OFF, 2.5)
ln([(ret, rows['P2']), (ret, rows['P1'])], SW, 5)
ln([(ret, rows['P2']), (ret, rows['P3'])], OFF, 2.5)
# battery vertical, - on top
ln([(batx, 530), (batx, top), (ret, top)], SW, 5)
ln([(batx - 12, 538), (batx + 12, 538)], OFF, 5)
ln([(batx - 24, 556), (batx + 24, 556)], OFF, 5)
ln([(batx, 530), (batx, 538)], SW, 5); ln([(batx, 556), (batx, 570)], SW, 5)
tx(batx + 32, 543, '−', 18); tx(batx + 32, 564, '+', 18)
tx(batx - 34, 552, 'battery', 14, 'end', 'normal')
tx(batx - 34, 574, '(any supply,', 12, 'end', 'normal')
tx(batx - 34, 590, 'not the 12 V)', 12, 'end', 'normal')
# patch: segment of return rail from P1 to top carries current
ln([(ret, rows['P1']), (ret, top)], SW, 5)
tx(1200, 820, 'Current in the red loop: battery + → wiper → contact 2 → lamp 2 → battery −.', 14, 'middle', col=SW)

notes = [
    'Next pulse on COIL IN: the ESP sets GP5 LOW (coil P2 lets go, contact 2 springs open, lamp 2 off), waits 15 ms, then sets GP6 HIGH',
    '(coil P3 pulls, contact 3 closes, lamp 3 on). The STEP coil fires at the same time just to make the chunk.',
]
for i, t in enumerate(notes):
    tx(30, 925 + i * 24, t, 15, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'both_sides.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
