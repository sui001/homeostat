"""Generate step_relay_options.svg: two ways to combine Finder 26.08 step relays, as a thinking picture.

26.08 contact sequence (Finder 26 series datasheet): step 1 none, 2 c1, 3 none, 4 c2.  c1 = terminals 1-2, c2 = 3-4.
"""
import html, math, os

AC = '#7a1fd6'; P5 = '#e00000'; CON = '#008a00'; LAMP = '#ffd400'
e = []
C1 = {1: 0, 2: 1, 3: 0, 4: 0}
C2 = {1: 0, 2: 0, 3: 0, 4: 1}


def ln(pts, col, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"{d}/>')


def arrow(x1, y1, x2, y2, col, w=3.5, dash=None):
    ln([(x1, y1), (x2, y2)], col, w, dash)
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - 14 * math.cos(a - 0.4), y2 - 14 * math.sin(a - 0.4))
    p2 = (x2 - 14 * math.cos(a + 0.4), y2 - 14 * math.sin(a + 0.4))
    e.append(f'<polygon points="{x2},{y2} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{col}"/>')


def tx(x, y, t, size=15, anchor='start', weight='bold', col='#000'):
    e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')


def rect(x, y, w, h, fill, stroke='#000', sw=2, rx=8):
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def circ(x, y, r, fill, stroke='#000', w=2.5):
    e.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')


def dial(x, y, name, pos):
    circ(x, y, 52, '#f3ecff', AC, 3)
    for k in range(1, 5):
        a = math.radians(90 - (k - 1) * 90)
        px, py = x + 36 * math.cos(a), y - 36 * math.sin(a)
        circ(px, py, 10, '#ffd400' if k == pos else '#ffffff', '#000', 2)
        tx(px, py + 4, str(k), 12, 'middle')
    a = math.radians(90 - (pos - 1) * 90)
    ln([(x, y), (x + 22 * math.cos(a), y - 22 * math.sin(a))], '#000', 4)
    circ(x, y, 5, '#000', '#000', 1)
    tx(x, y + 76, name, 15, 'middle', col=AC)


def lamp(x, y, on, label=None):
    circ(x, y, 13, LAMP if on else '#ffffff', '#000', 2.5)
    if label:
        tx(x, y + 30, label, 12, 'middle')


def button(x, y, label):
    rect(x, y - 20, 90, 40, '#ffffff', '#000', 2.5, 8)
    tx(x + 45, y + 5, label, 14, 'middle')


def contact_box(x, y, label):
    rect(x, y - 16, 70, 32, '#eafbe9', CON, 2.5, 6)
    tx(x + 35, y + 5, label, 14, 'middle', col=CON)


W, H = 1600, 1080
tx(30, 44, 'Combining step relays: two ways to think about it', 28)
tx(30, 74, 'Each 26.08 is a little dial: a pulse turns it one step, 1 → 2 → 3 → 4 → 1, and it stays put with no power. Its two contacts open and close as it turns.', 16, weight='normal')
tx(30, 98, '26.08 contacts per step (datasheet):  1 none,  2 c1,  3 none,  4 c2.   c1 = terminals 1–2,  c2 = 3–4.', 15, weight='normal')

# ---------------- panel 1: cascade
rect(20, 120, 770, 900, '#ffffff', '#000', 1.5, 14)
tx(40, 158, '1. Cascade: an odometer', 22)
button(60, 270, 'input')
dial(300, 270, 'dial A', 4)
dial(560, 270, 'dial B', 2)
arrow(150, 270, 240, 270, AC)
tx(195, 255, 'every', 13, 'middle', col=AC); tx(195, 296, 'pulse', 13, 'middle', col=AC)
arrow(360, 270, 500, 270, AC, 3.5, '9 6')
tx(430, 245, 'carry', 14, 'middle', col=AC)
tx(430, 300, 'only when A', 12, 'middle', 'normal', AC)
tx(430, 316, 'is on step 4', 12, 'middle', 'normal', AC)
tx(300, 375, 'uses A\'s c2 (closed only on step 4)', 12, 'middle', col='#e00000')
tx(560, 375, 'B\'s contacts → the LEDs', 12, 'middle', col=CON)

# odometer strip
tx(40, 430, 'What happens, pulse by pulse:', 16)
xs = [150 + i * 38 for i in range(16)]
tx(40, 470, 'pulse', 13); tx(40, 505, 'dial A', 13, col=AC); tx(40, 540, 'dial B', 13, col=AC)
tx(40, 580, 'LED 1', 13); tx(40, 620, 'LED 2', 13)
for i, x in enumerate(xs):
    a = i % 4 + 1
    b = (i // 4) % 4 + 1
    tx(x, 470, str(i + 1), 12, 'middle', 'normal')
    tx(x, 505, str(a), 15, 'middle', col=AC)
    tx(x, 540, str(b), 15, 'middle', col=AC)
    lamp(x, 575, C1[b])
    lamp(x, 615, C2[b])
for k in range(1, 4):
    x = xs[4 * k] - 19
    ln([(x, 455), (x, 632)], '#000', 1.5, '4 4')
tx(40, 680, 'The LEDs only change every 4th flip, because only B drives them.', 15, col='#e00000')
tx(40, 704, 'Three flips in a row with no visible change is a pattern people notice.', 14, weight='normal')
tx(40, 750, '2 dials = 16 states, 3 dials = 64. Always the same order.', 15)
tx(40, 776, 'Both switches would just pulse dial A, so which switch you flip does not matter.', 14, weight='normal')
tx(40, 830, 'Good for: a long count before repeating.', 15, col=CON)
tx(40, 856, 'Weak for: the 2-LED box, unless the relays had more contacts.', 15, col='#e00000')

# ---------------- panel 2: side by side
rect(810, 120, 770, 900, '#ffffff', '#000', 1.5, 14)
tx(830, 158, '2. Side by side: one dial per switch', 22)
button(850, 230, 'switch 1')
button(850, 360, 'switch 2')
dial(1060, 230, 'dial X', 2)
dial(1060, 380, 'dial Y', 3)
arrow(940, 230, 1000, 230, AC)
arrow(940, 360, 1003, 372, AC)
# contact logic
tx(1180, 205, 'LED 1 = X c1 OR Y c1  (parallel)', 14, col=CON)
contact_box(1180, 240, 'X c1'); contact_box(1180, 290, 'Y c1')
ln([(1160, 240), (1180, 240)], P5, 3); ln([(1160, 290), (1180, 290)], P5, 3); ln([(1160, 240), (1160, 290)], P5, 3)
tx(1150, 270, '5V', 12, 'end', col=P5)
ln([(1250, 240), (1280, 240), (1280, 290), (1250, 290)], CON, 3)
arrow(1280, 265, 1330, 265, CON, 3)
lamp(1350, 265, 1, 'LED 1')
tx(1180, 335, 'LED 2 = X c2 OR Y c2  (parallel)', 14, col=CON)
contact_box(1180, 370, 'X c2'); contact_box(1180, 420, 'Y c2')
ln([(1160, 370), (1180, 370)], P5, 3); ln([(1160, 420), (1180, 420)], P5, 3); ln([(1160, 370), (1160, 420)], P5, 3)
tx(1150, 400, '5V', 12, 'end', col=P5)
ln([(1250, 370), (1280, 370), (1280, 420), (1250, 420)], CON, 3)
arrow(1280, 395, 1330, 395, CON, 3)
lamp(1350, 395, 0, 'LED 2')
tx(1180, 462, 'Each contact used once. No diodes.', 13, weight='normal')
tx(1180, 480, 'Either switch changes the lamps in 12 of 16 states.', 13, weight='normal')

# 4x4 grid
gx, gy, cs = 1000, 540, 92
tx(830, 490, 'All 16 states. Switch 1 moves you right, switch 2 moves you down (wrapping).', 15)
tx(gx + 2 * cs, gy - 30, 'dial X step', 13, 'middle', col=AC)
tx(gx - 50, gy + 2 * cs + 5, 'dial Y', 13, 'end', col=AC)
tx(gx - 50, gy + 2 * cs + 23, 'step', 13, 'end', col=AC)
for xi in range(1, 5):
    tx(gx + (xi - 0.5) * cs, gy + 4, '', 12)
    tx(gx + (xi - 0.5) * cs, gy - 0 + 2, '', 12)
for xi in range(1, 5):
    tx(gx + (xi - 0.5) * cs, gy - 8, str(xi), 14, 'middle', col=AC)
for yi in range(1, 5):
    tx(gx - 14, gy + (yi - 0.5) * cs + 5, str(yi), 14, 'end', col=AC)
for yi in range(1, 5):
    for xi in range(1, 5):
        x, y = gx + (xi - 1) * cs, gy + (yi - 1) * cs
        l1 = C1[xi] or C1[yi]
        l2 = C2[xi] or C2[yi]
        here = (xi, yi) == (2, 3)
        rect(x, y, cs, cs, '#fff3c4' if here else '#ffffff', '#000', 3 if here else 1.5, 0)
        lamp(x + cs / 2 - 18, y + cs / 2, l1)
        lamp(x + cs / 2 + 18, y + cs / 2, l2)
arrow(gx + 1.5 * cs + 22, gy + 2.5 * cs - 30, gx + 2.5 * cs - 22, gy + 2.5 * cs - 30, '#000', 2.5)
arrow(gx + 1.5 * cs + 30, gy + 2.5 * cs + 30, gx + 1.5 * cs + 30, gy + 3.5 * cs - 30, '#000', 2.5)
tx(gx + 4 * cs + 14, gy + 2.5 * cs - 4, 'shaded = you', 13)
tx(gx + 4 * cs + 14, gy + 2.5 * cs + 14, 'are here (X 2, Y 3)', 13, weight='normal')
tx(830, 940, '16 states, and where you go depends on which switch you flip.', 15, col=CON)
tx(830, 966, 'Push buttons: no microcontroller at all. Toggles: the SuperMini makes the pulses.', 14, weight='normal')
tx(830, 992, 'Change the OR / AND choices to reshape the grid.', 14, weight='normal')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Segoe UI, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
       + '\n'.join(e) + '\n</svg>\n')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images', 'step_relay_options.svg')
open(out, 'w', encoding='utf-8').write(svg)
print(out)
