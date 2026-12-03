"""Generate the two uniselector wiring diagrams as SVG."""
import html, sys, os

P12 = '#e00000'; GND = '#000000'; SDA = '#0050ff'; SCL = '#008c8c'
V33 = '#d4009a'; SIG = '#ff6a00'; COIL = '#7a1fd6'; CON = '#008a00'


class S:
    def __init__(s, w, h):
        s.w, s.h, s.e = w, h, []

    def line(s, pts, col, w=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        p = ' '.join(f'{x},{y}' for x, y in pts)
        s.e.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"{d}/>')

    def rect(s, x, y, w, h, fill, stroke='#000', sw=2.5, rx=8):
        s.e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(s, x, y, t, size=16, anchor='start', weight='bold', col='#000'):
        s.e.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{html.escape(t)}</text>')

    def dot(s, x, y, col='#000', r=5, fill=None):
        f = fill if fill else col
        s.e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{col}" stroke-width="2.5"/>')

    def ground(s, x, y):
        s.line([(x, y), (x, y + 14)], GND)
        for i, half in enumerate((13, 8, 3)):
            s.line([(x - half, y + 14 + i * 5), (x + half, y + 14 + i * 5)], GND, 3)

    def flag(s, x, y, label, col=P12):
        s.line([(x, y), (x, y - 16)], col)
        s.rect(x - 30, y - 38, 60, 22, '#ffffff', col, 2.5, 4)
        s.text(x, y - 22, label, 13, 'middle', col=col)

    def switch(s, xb, y, label):
        """Relay contact: wiper bus at xb, bank terminal to the right."""
        s.dot(xb, y, CON, 4.5)
        s.line([(xb, y), (xb + 20, y)], CON)
        s.dot(xb + 20, y, CON, 3.5)
        s.line([(xb + 20, y), (xb + 58, y - 13)], CON)
        s.dot(xb + 62, y, CON, 3.5)
        s.line([(xb + 62, y), (xb + 80, y)], CON)
        s.dot(xb + 86, y, CON, 6, '#ffffff')
        s.text(xb + 97, y + 5, label, 14, col=CON)

    def save(s, path):
        body = '\n'.join(s.e)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" '
               f'viewBox="0 0 {s.w} {s.h}" font-family="Segoe UI, Arial, sans-serif">\n'
               f'<rect width="100%" height="100%" fill="#ffffff"/>\n{body}\n</svg>\n')
        open(path, 'w', encoding='utf-8').write(svg)


def coil(s, x, y, label, step=False):
    if step:
        s.rect(x, y - 20, 70, 40, '#ffd400', '#000', 3, 6)
        s.text(x + 35, y + 6, label, 15, 'middle')
    else:
        s.rect(x, y - 14, 70, 28, '#ead9ff', '#000', 2.5, 6)
        s.text(x + 35, y + 5, label, 14, 'middle')


def legend(s, x, y):
    items = [(P12, '+12 V'), (GND, 'GND'), (V33, '3V3'), (SDA, 'SDA'), (SCL, 'SCL'),
             (SIG, 'logic signal'), (COIL, 'coil drive (sinks to GND)'), (CON, 'relay contact / wiper')]
    for i, (c, t) in enumerate(items):
        xx = x + (i % 4) * 230; yy = y + (i // 4) * 26
        s.line([(xx, yy), (xx + 34, yy)], c, 5)
        s.text(xx + 42, yy + 5, t, 14)
    s.line([(x + 920, y), (x + 954, y)], '#000', 2, '6 4')
    s.text(x + 962, y + 5, 'mechanical link (same armature)', 14)


# --------------------------------------------------------------------------
def diagram_pca(path):
    s = S(1640, 1290)
    s.text(30, 44, 'Uniselector v0, option 1: SuperMini → PCA9685 → 2× ULN2803 → relay bank', 26)
    s.text(30, 72, '15 positions × 2 levels, plus one STEP coil that only makes the noise. Pins drawn by function, not header position.', 16, weight='normal')
    legend(s, 30, 100)

    row = lambda i: 220 + i * 40 + (80 if i >= 8 else 0)

    # input
    s.text(30, 172, 'COIL IN: button, rotary dial, or another unit\'s bank.', 14, weight='normal')
    s.text(30, 190, 'Pulse = 1 step. Hold = self-drive (interrupter).', 14, weight='normal')
    gy = 240
    s.line([(200, gy), (150, gy)], SIG)
    s.dot(150, gy, '#000', 4); s.dot(100, gy, '#000', 4)
    s.line([(100, gy), (145, gy - 18)], '#000', 3)
    s.line([(122, gy - 9), (122, gy - 26), (110, gy - 26), (134, gy - 26)], '#000', 3)
    s.line([(100, gy), (70, gy), (70, gy + 10)], GND)
    s.ground(70, gy + 10)

    # ESP
    s.rect(200, 200, 180, 290, '#cfe6ff')
    s.text(290, 228, 'ESP32-S3', 17, 'middle'); s.text(290, 248, 'SuperMini', 17, 'middle')
    s.text(208, gy + 5, 'GP1', 14); s.text(260, gy + 22, '(pull-up)', 12, weight='normal')
    pins = [('GP9 SDA', 300, SDA), ('GP10 SCL', 340, SCL), ('3V3', 390, V33), ('GND', 440, GND)]
    for name, y, c in pins:
        s.text(372, y + 5, name, 14, 'end')
        s.line([(380, y), (480, y)], c)
    s.text(290, 476, 'USB or 5 V buck. Never 12 V.', 11, 'middle', weight='normal')
    s.ground(430, 440)

    # PCA9685
    s.rect(480, 170, 200, 790, '#cfe0ff')
    s.text(580, 200, 'PCA9685', 18, 'middle'); s.text(580, 220, '16-ch, I2C 0x40', 13, 'middle', weight='normal')
    for name, y in [('SDA', 300), ('SCL', 340), ('VCC', 390), ('GND', 440), ('OE', 480), ('V+ unused', 520)]:
        s.text(488, y + 5, name, 14)
    s.line([(480, 480), (450, 480), (450, 440)], GND); s.dot(450, 440, GND, 4)

    # ULNs
    for u, (y0, y1) in enumerate([(190, 530), (590, 930)]):
        s.rect(800, y0, 160, y1 - y0, '#ffe2b8')
        s.text(880, (y0 + y1) / 2 - 8, f'ULN2803', 17, 'middle')
        s.text(880, (y0 + y1) / 2 + 12, f'#{u + 1}', 15, 'middle')
    # ULN1 power on top, ULN2 on bottom
    s.text(840, 210, 'GND', 12, 'middle'); s.text(920, 210, 'COM', 12, 'middle')
    s.flag(840, 190, 'GND', GND)
    s.line([(920, 190), (920, 150), (1180, 150)], P12)
    s.text(840, 922, 'GND', 12, 'middle'); s.text(920, 922, 'COM', 12, 'middle')
    s.line([(840, 930), (840, 952)], GND); s.ground(840, 952)
    s.line([(920, 930), (920, 990), (1180, 990)], P12)
    s.text(1000, 144, 'COM → +12 V or the flyback diodes do nothing', 12, col=P12)

    # channels, coils, contacts
    WA, WB = 1260, 1440
    for i in range(16):
        y = row(i)
        s.text(672, y + 5, f'ch{i}', 13, 'end')
        s.line([(680, y), (800, y)], SIG)
        k = i % 8 + 1
        s.text(806, y + 5, f'IN{k}', 12); s.text(954, y + 5, f'OUT{k}', 12, 'end')
        s.line([(960, y), (1060, y)], COIL)
        step = i == 15
        coil(s, 1060, y, 'STEP' if step else f'K{i + 1}', step)
        s.line([(1130, y), (1180, y)], P12); s.dot(1180, y, P12, 4)
        if not step:
            s.line([(1130, y - 9), (WA + 40, y - 9)], '#000', 1.5, '6 4')
            s.line([(WA + 62, y - 9), (WB + 40, y - 9)], '#000', 1.5, '6 4')
            s.switch(WA, y, f'A{i + 1}')
            s.switch(WB, y, f'B{i + 1}')
    s.text(1200, row(15) + 5, '← contactor here: the chunk. Switches nothing.', 14)
    s.line([(1180, 150), (1180, 1050)], P12, 4)
    for xb, name in [(WA, 'A'), (WB, 'B')]:
        s.line([(xb, 180), (xb, row(14))], CON, 4)
        s.dot(xb, 180, CON, 7, '#ffffff')
        s.text(xb, 168, f'WIPER {name}', 14, 'middle', col=CON)
    s.text(WA + 95, 200, 'bank A', 13, col=CON, weight='normal')
    s.text(WB + 95, 200, 'bank B', 13, col=CON, weight='normal')

    # PSU
    s.rect(1220, 1020, 260, 80, '#ffd9d9')
    s.text(1350, 1052, '12 V DC PSU', 17, 'middle')
    s.text(1350, 1074, '(the kiln 8.5 A one is plenty)', 13, 'middle', weight='normal')
    s.line([(1220, 1050), (1180, 1050)], P12, 4)
    s.line([(1350, 1100), (1350, 1110)], GND); s.ground(1350, 1110)

    notes = [
        'Every COIL pulse: STEP coil on 40 ms (the chunk) → old K off → wait release (10 ms relay, 50 ms contactor) → new K on.',
        '   About 100 ms per step minimum. Pulses faster than that are lost, like a real ratchet.',
        'Relays: 12 V DC coil. DPDT = 2 levels, 4PDT = 4. Each pole: COM → wiper bus, NO → its bank terminal.',
        'PCA9685: VCC from 3V3, so outputs swing 3.3 V. Channel fully on = setPWM(ch, 4096, 0). Powers up all off, so no chatter at boot.',
        'ULN2803: 500 mA per channel. Only two coils are ever on at once, so supply current is tiny (not tuft).',
        'All ground symbols are one ground: PSU −, ESP GND, PCA GND, both ULN GND.',
        'Homing (no code): tie B2 to B15 together to a HOME button (to GND), wiper B to COIL IN, leave B1 open.',
        '   Press HOME and it buzzes round until the wiper reaches B1, where the circuit breaks.',
    ]
    for i, t in enumerate(notes):
        s.text(30, 1060 + i * 26, t, 14, weight='normal')
    s.save(path)


# --------------------------------------------------------------------------
def diagram_uln2003(path):
    s = S(1640, 1300)
    s.text(30, 44, 'Uniselector v0, option 2: SuperMini → 3× ULN2003 stepper boards (the kiln ones) → relays', 26)
    s.text(30, 72, '10 positions × 1 level (a decade), plus one STEP coil. All 12 usable GPIO spent. Pins drawn by function, not header position.', 16, weight='normal')
    legend(s, 30, 100)

    # channel map: (board, ch) -> (gpio, label)
    chans = []
    gp = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
    labels = ['STEP'] + [f'P{n}' for n in range(1, 11)]
    for idx in range(12):
        b, c = divmod(idx, 4)
        y = 220 + b * 270 + c * 45
        if idx < 11:
            chans.append((b, c, y, gp[idx], labels[idx]))
        else:
            chans.append((b, c, y, None, None))

    # input
    gy = 260
    s.text(30, 155, 'COIL IN: button, dial, or another unit.', 14, weight='normal')
    s.text(30, 173, 'Pulse = step. Hold > 150 ms = self-drive.', 14, weight='normal')
    s.line([(200, gy), (150, gy)], SIG)
    s.dot(150, gy, '#000', 4); s.dot(100, gy, '#000', 4)
    s.line([(100, gy), (145, gy - 18)], '#000', 3)
    s.line([(122, gy - 9), (122, gy - 26), (110, gy - 26), (134, gy - 26)], '#000', 3)
    s.line([(100, gy), (70, gy), (70, gy + 10)], GND); s.ground(70, gy + 10)

    # ESP
    s.rect(200, 190, 180, 760, '#cfe6ff')
    s.text(290, 218, 'ESP32-S3', 17, 'middle'); s.text(290, 238, 'SuperMini', 17, 'middle')
    s.text(208, gy + 5, 'GP1', 14); s.text(208, gy + 22, '(pull-up)', 12, weight='normal')
    s.text(208, 880, 'GND', 14); s.line([(200, 875), (170, 875), (170, 885)], GND); s.ground(170, 885)
    s.text(290, 930, 'USB or 5 V buck. Never 12 V.', 11, 'middle', weight='normal')
    s.text(290, 905, 'GP2 unused (boot pin)', 11, 'middle', weight='normal')

    WB = 1180
    for b in range(3):
        y0 = 190 + b * 270
        s.rect(500, y0, 200, 210, '#ffe2b8')
        s.text(600, y0 + 84, 'ULN2003', 16, 'middle')
        s.text(600, y0 + 104, f'board {"ABC"[b]}', 16, 'middle')
        s.text(600, y0 + 124, '28BYJ driver', 12, 'middle', weight='normal')
        s.text(600, y0 + 140, 'LED per channel', 12, 'middle', weight='normal')
        # power pins bottom
        s.text(540, y0 + 203, '−', 16, 'middle'); s.text(620, y0 + 203, '+', 16, 'middle')
        s.line([(540, y0 + 210), (540, y0 + 224)], GND); s.ground(540, y0 + 224)
        s.line([(620, y0 + 210), (620, y0 + 250)], P12); s.flag(620, y0 + 250 + 0, '+12V')
        # JST pin 5 = +V, local coil bus
        y5 = y0 + 4 * 45 + 30 - 15 + 0
        y5 = 220 + b * 270 + 4 * 45 - 10
        s.text(694, y5 + 5, 'pin5 +', 12, 'end', col=P12)
        s.line([(700, y5), (950, y5), (950, 220 + b * 270)], P12, 3.5)
        s.text(960, y5 + 5, 'coil + from JST pin 5 (kiln wiring)', 12, col=P12)

    for b, c, y, g, lab in chans:
        s.text(506, y + 5, f'IN{c + 1}', 12); s.text(694, y + 5, f'OUT{c + 1}', 12, 'end')
        if g is None:
            s.text(480, y + 5, 'spare', 13, 'end', weight='normal')
            continue
        s.text(372, y + 5, f'GP{g}', 14, 'end')
        s.line([(380, y), (500, y)], SIG)
        s.line([(700, y), (840, y)], COIL)
        step = lab == 'STEP'
        coil(s, 840, y, lab, step)
        s.line([(910, y), (950, y)], P12); s.dot(950, y, P12, 4)
        if step:
            s.text(970, y + 5, '← contactor: the chunk. Switches nothing.', 14)
        else:
            s.line([(910, y - 9), (WB + 40, y - 9)], '#000', 1.5, '6 4')
            s.switch(WB, y, lab[1:])
    first = chans[1][2]; last = chans[10][2]
    s.line([(WB, 242), (WB, last)], CON, 4)
    s.dot(WB, 242, CON, 7, '#ffffff'); s.text(WB - 14, 247, 'WIPER', 14, 'end', col=CON)
    s.text(WB + 95, 245, 'bank', 13, col=CON, weight='normal')

    # PSU
    s.rect(1300, 860, 260, 80, '#ffd9d9')
    s.text(1430, 892, '12 V DC PSU', 17, 'middle')
    s.text(1430, 914, '→ every board\'s + pin', 13, 'middle', weight='normal')
    s.line([(1430, 860), (1430, 850)], P12); s.flag(1430, 850, '+12V')
    s.line([(1430, 940), (1430, 950)], GND); s.ground(1430, 950)

    notes = [
        'Same step as option 1: STEP coil on 40 ms → old P off → wait release (10 ms relay, 50 ms contactor) → new P on.',
        'Which JST pin is which OUT: jumper IN1 to 3V3 and meter which pin drops to 0 V (its LED lights too). Pin 5 is +.',
        'The board ties the ULN COM to +, so the flyback diodes work as long as coil + comes from the same 12 V. Keep the power jumper on.',
        'Coils ≤ 500 mA each. Small 12 V relays on positions, the loudest thing you have on STEP: one chunk per step, the clicks hide under it.',
        'One COIL input instead of STEP + DRIVE saves the pin for P10. That is also truer: a real uniselector has one coil.',
        'Get-around: an OUT is a switch to ground, so a 12 V lamp or solenoid can hang straight off it with no relay.',
        '   Only use a relay where you need a real free contact (audio, another circuit, mains).',
        'Decade: a rotary phone dial\'s 1 to 10 pulses land on the matching contact.',
        'Carry: P10 OUT → a second unit\'s COIL IN. It steps once each time the first one leaves 10. Grounds joined.',
    ]
    for i, t in enumerate(notes):
        s.text(30, 1030 + i * 26, t, 14, weight='normal')
    s.save(path)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images')
    os.makedirs(out, exist_ok=True)
    diagram_pca(os.path.join(out, 'wiring_pca9685_uln2803.svg'))
    diagram_uln2003(os.path.join(out, 'wiring_uln2003_boards.svg'))
    print('ok')
