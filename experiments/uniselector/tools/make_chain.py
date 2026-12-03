"""Generate relay_chain.svg: two SPDT relays chained into a 3-position selector."""
import html, math, os

LIVE = '#e00000'; OFF = '#000000'; BRASS = '#c98a00'; LAMP = '#ffd400'; CTL = '#0050ff'
e = []


def ln(pts, col=OFF, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{d}/>')


def tx(x, y, t, size=16, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def circ(x, y, r, fill, stroke='#000', w=2.5):
    e.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')


def rect(x, y, w, h, fill, stroke='#000', sw=2, rx=8, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def lamp(x, y, lit, label):
    if lit:
        for a in range(0, 360, 45):
            r = math.radians(a)
            ln([(x + 24 * math.cos(r), y + 24 * math.sin(r)), (x + 34 * math.cos(r), y + 34 * math.sin(r))], BRASS)
    c = LIVE if lit else OFF
    circ(x, y, 18, LAMP if lit else '#ffffff', c, 3)
    ln([(x - 12, y - 12), (x + 12, y + 12)], c, 2.5); ln([(x - 12, y + 12), (x + 12, y - 12)], c, 2.5)
    tx(x + 42, y + 5, label, 15, col=c)


def spdt(x, y, on, live, name):
    """COM at (x, y). NC above-right, NO below-right. Returns (nc, no) points."""
    nc, no = (x + 80, y - 45), (x + 80, y + 45)
    rect(x - 30, y - 80, 150, 160, 'none', CTL if on else OFF, 2, 10, '7 5')
    tx(x + 45, y - 88, f'relay {name}: ' + ('ON' if on else 'off'), 14, 'middle', col=CTL if on else OFF)
    tx(x - 8, y + 26, 'COM', 12, 'end'); tx(nc[0] + 4, nc[1] - 12, 'NC', 12); tx(no[0] + 4, no[1] + 24, 'NO', 12)
    tip = no if on else nc
    ln([(x, y), (x + (tip[0] - x) * 0.92, y + (tip[1] - y) * 0.92)], LIVE if live else OFF, 6)
    circ(x, y, 6, '#ffffff', '#000', 3)
    circ(nc[0], nc[1], 5, BRASS); circ(no[0], no[1], 5, BRASS)
    return nc, no


def panel(ox, oy, pos):
    a_on, b_on = pos >= 2, pos == 3
    tx(ox + 230, oy, f'Position {pos}', 20, 'middle')
    tx(ox + 230, oy + 22, f'A {"ON" if a_on else "off"}, B {"ON" if b_on else "off"}', 14, 'middle', 'normal', CTL)
    ca = (ox + 70, oy + 150)
    ln([(ox + 10, ca[1]), ca], LIVE, 4)
    tx(ox + 10, ca[1] - 12, 'WIPER', 13, col=LIVE)
    nca, noa = spdt(ca[0], ca[1], a_on, True, 'A')
    cb = (ox + 230, oy + 280)
    live_b = a_on
    ln([noa, (noa[0] + 30, noa[1]), (noa[0] + 30, cb[1]), cb], LIVE if live_b else OFF, 3)
    ncb, nob = spdt(cb[0], cb[1], b_on, live_b, 'B')
    lx = ox + 420
    lamps = [(nca, oy + 105, pos == 1, 'lamp 1'), (ncb, oy + 235, pos == 2, 'lamp 2'), (nob, oy + 325, pos == 3, 'lamp 3')]
    for pt, ly, lit, lab in lamps:
        ln([pt, (pt[0] + 20, pt[1]), (pt[0] + 20, ly), (lx - 18, ly)], LIVE if lit else OFF, 3)
        lamp(lx, ly, lit, lab)


W, H = 1600, 640
tx(30, 44, 'Two SPDT relays = a 3-position selector', 28)
tx(30, 74, 'Each relay already picks between two studs (NC or NO). Chain the second off the first and there is only ever ONE path for current.', 17, weight='normal')
for k in range(3):
    panel(30 + k * 520, 130, k + 1)
notes = [
    'Wiper = COM of relay A. Stud 1 = A\'s NC. A\'s NO feeds B\'s COM. Stud 2 = B\'s NC. Stud 3 = B\'s NO.',
    'Step 1 → 2 → 3 → 1: A on, then B on, then both off. Each SPDT is break-before-make by itself, so two studs can never be live at once.',
    'Every relay added adds one position: N relays give N + 1 positions.',
]
for i, t in enumerate(notes):
    tx(30, 560 + i * 26, t, 16, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'relay_chain.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
