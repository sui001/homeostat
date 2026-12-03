"""Generate how_it_outputs.svg: what a uniselector actually does with its wiper."""
import html, math, os

LIVE = '#e00000'; OFF = '#000000'; BRASS = '#c98a00'; LAMP = '#ffd400'
e = []


def ln(pts, col=OFF, w=3):
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')


def tx(x, y, t, size=16, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def circ(x, y, r, fill, stroke='#000', w=3):
    e.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')


def lamp(x, y, lit, label):
    if lit:
        for a in range(0, 360, 45):
            r = math.radians(a)
            ln([(x + 24 * math.cos(r), y + 24 * math.sin(r)), (x + 34 * math.cos(r), y + 34 * math.sin(r))], BRASS, 3)
    circ(x, y, 18, LAMP if lit else '#ffffff', LIVE if lit else OFF)
    d = 12
    ln([(x - d, y - d), (x + d, y + d)], LIVE if lit else OFF, 2.5)
    ln([(x - d, y + d), (x + d, y - d)], LIVE if lit else OFF, 2.5)
    if label:
        tx(x + 40 if lit else x + 24, y + 5, label, 14)


def battery(x, y, col_top, col_bot):
    # vertical battery: long plate (+) bottom, short plate (-) top
    ln([(x, y - 40), (x, y - 12)], col_top)
    ln([(x - 10, y - 12), (x + 10, y - 12)], OFF, 4)
    ln([(x - 20, y + 2), (x + 20, y + 2)], OFF, 4)
    ln([(x, y + 2), (x, y + 40)], col_bot)
    tx(x + 26, y - 6, '−', 18); tx(x + 26, y + 12, '+', 18)
    tx(x - 28, y + 6, 'battery', 13, 'end', 'normal')


def rotary_panel(ox, oy, pos):
    tx(ox + 230, oy + 4, f'Wiper on {pos}', 20, 'middle')
    px, py, r = ox + 260, oy + 260, 100
    angs = [150, 90, 30]
    cs = [(px + r * math.cos(math.radians(a)), py - r * math.sin(math.radians(a))) for a in angs]
    top = oy + 50
    # return rail
    ln([(ox + 60, top), (cs[2][0], top)], OFF)
    ln([(ox + 60, top), (cs[pos - 1][0], top)], LIVE)
    battery(ox + 60, oy + 230, LIVE, LIVE)
    ln([(ox + 60, oy + 190), (ox + 60, top)], LIVE)
    ln([(ox + 60, oy + 270), (ox + 60, oy + 330), (px, oy + 330), (px, py)], LIVE)
    for i, (cx, cy) in enumerate(cs):
        lit = (i + 1) == pos
        c = LIVE if lit else OFF
        ly = oy + 110
        ln([(cx, cy), (cx, ly + 18)], c)
        ln([(cx, ly - 18), (cx, top)], LIVE if lit else OFF)
        lamp(cx, ly, lit, '')
        circ(cx, cy, 11, BRASS)
        tx(cx + (18 if i == 2 else -18), cy + 22, str(i + 1), 16, 'middle', col=BRASS)
    # dark rail segments where no current flows are drawn over in black
    for i, (cx, cy) in enumerate(cs):
        if (i + 1) != pos:
            pass
    tcx, tcy = cs[pos - 1]
    ln([(px, py), (tcx + (px - tcx) * 0.12, tcy + (py - tcy) * 0.12)], LIVE, 9)
    circ(px, py, 12, '#ffffff', '#000', 4)
    tx(px + 20, py + 26, 'wiper', 14, col=LIVE)


def relay_panel(ox, oy):
    tx(ox, oy, 'The same thing with relays (what we are building)', 20)
    tx(ox, oy + 24, 'Each relay contact is one brass stud. The ESP closes exactly one at a time.', 15, weight='normal')
    top, bus, bot = oy + 70, ox + 160, oy + 380
    battery(ox + 80, oy + 230, LIVE, LIVE)
    ln([(ox + 80, oy + 190), (ox + 80, top), (ox + 520, top)], OFF)
    ln([(ox + 80, oy + 190), (ox + 80, top), (ox + 410, top)], LIVE)
    ln([(ox + 80, oy + 270), (ox + 80, bot), (bus, bot), (bus, oy + 150)], LIVE)
    tx(bus - 10, oy + 140, 'WIPER', 14, 'end', col=LIVE)
    for i in range(3):
        y = oy + 170 + i * 80
        lit = i == 1
        c = LIVE if lit else OFF
        circ(bus, y, 5, LIVE)
        ln([(bus, y), (bus + 40, y)], LIVE)
        circ(bus + 40, y, 4, '#000')
        if lit:
            ln([(bus + 40, y), (bus + 100, y)], LIVE, 4)
        else:
            ln([(bus + 40, y), (bus + 92, y - 22)], OFF, 4)
        circ(bus + 100, y, 4, '#000')
        lx = ox + 300 + i * 110
        ln([(bus + 100, y), (lx, y), (lx, top + 120 + 18)], c)
        lamp(lx, top + 120, lit, f'L{i + 1}')
        ln([(lx, top + 120 - 18), (lx, top)], c)
        tx(bus + 70, y + 26, f'relay P{i + 1}' + (' ON' if lit else ' off'), 13, 'middle', col=c)
    ln([(bus, oy + 150), (bus, oy + 330)], LIVE)


W, H = 1560, 1080
tx(30, 44, 'How a uniselector outputs anything', 28)
tx(30, 74, 'It makes no power of its own. It is a switch that picks ONE path for current to take.', 18, weight='normal')
tx(30, 98, 'Red = current flowing. Battery + goes into the wiper, out through whichever stud it touches, through that lamp, and home to battery −.', 16, weight='normal')
for k in range(3):
    rotary_panel(30 + k * 510, 150, k + 1)
tx(30, 530, 'Step 1 → 2: the wiper leaves stud 1 (lamp 1 goes OFF) and lands on stud 2 (lamp 2 goes ON). One move does both.', 17)
relay_panel(30, 600)

bx = 860
tx(bx, 600, 'So is it switching on/off, or closing a circuit?', 20)
lines = [
    'Same thing. Closing a circuit IS switching something on.',
    'Every step closes one circuit and opens the last one.',
    '',
    'What comes out of a stud is whatever you feed the wiper:',
    '  • 12 V in → 12 V on the chosen stud → lamp, motor, buzzer',
    '  • ground in → a "press" on another machine\'s input',
    '  • audio in → that sound goes to the chosen speaker',
    '  • nothing in → nothing out',
    '',
    'Old telephone exchange: your phone line went into the wiper,',
    'and the 25 studs were 25 other lines. Stepping picked who',
    'you were connected to. Voice went both ways through it.',
    '',
    'Several levels = several wipers on one shaft, so one step',
    'switches several separate circuits at once.',
]
for i, t in enumerate(lines):
    tx(bx, 640 + i * 26, t, 16, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'how_it_outputs.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
