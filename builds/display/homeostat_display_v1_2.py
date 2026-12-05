#!/usr/bin/env python3
"""
PROJECT: Homeostat pot node ring
DEVICE:  Plot display (Raspberry Pi 3B+ + 7" HDMI Display-C, 1024x600)

v1.2: the sim page's 4-D plot, not time traces. The four needles are one point in 4-D; its path is
drawn inside the tesseract of the +-45 limits, projected and slowly turning as on
sim/volkshomeostat.html (same projection, view, eye distance, colours and spin; Prof. Thomas
Fischer's proj). The path takes a new colour each time uniselectors step: the mix of the colours of
the units that stepped, so a change of colour is the machine reorganising.

A silent fifth listener on the wired ring: it taps one ring wire receive-only and reads every unit's
X line (each line visits every wire once, so one wire carries all four). It never sends.

BEHAVIOUR:
  WAITING  - tesseract and the current point, no path yet
  MOVING   - needles moving: the path grows
  STILL    - needles still: the path is held on screen, however long that is (still turning)
  When the needles move again:
    still < NEW_PLOT_AFTER_S (30 s) -> the same path carries on
    still >= NEW_PLOT_AFTER_S       -> the old path is cleared and a new one starts

INPUT (pick one in CONFIG):
  "ring" - Pi UART RX tapped onto one ring wire (default, see WIRING)
  "usb"  - one node's USB, reading its {"ring":[...]} JSON (see the 5 V note at the bottom)
  "sim"  - fake homeostat, for testing without the nodes

WIRING ("ring" mode): a tap, not a break; the ring still runs node A TX -> node B RX.

    Node A GPIO17 --220R--+------------> Node B GPIO16      (ring unchanged)
                          |
                          +--1k--------> Pi pin 10 (GPIO15, RXD)

  Pi pin 6 (GND) -> ring GND. Pi TX is not connected. 3.3 V both sides.
  The 1k (up to 10k) keeps a live ring from powering an unpowered Pi through its RX pin.

CONFIG.TXT (/boot/firmware/config.txt):
  enable_uart=1
  dtoverlay=disable-bt          # /dev/serial0 gets the good UART (PL011)
  and no console=serial0,... in cmdline.txt

NEEDS: python3-pygame, python3-serial, python3-numpy
"""

import json
import math
import os
import random
import sys
import threading
import time
from collections import deque

# ---------------------------------------------------------------- CONFIG
VERSION = "1.2"

INPUT_MODE = "ring"             # "ring" | "usb" | "sim"
RING_PORT = "/dev/serial0"
USB_PORT = "/dev/ttyACM0"       # S3 SuperMini; a DevKitC (CP210x) shows as /dev/ttyUSB0
BAUD = 115200                   # ring is 8N2; reading it as 8N1 is fine

N_UNITS = 4
UNIT_NAMES = ["TL", "TR", "BR", "BL"]
UNIT_COLOURS = ["#d62728", "#1f77b4", "#9467bd", "#2ca02c"]   # as the sim page
START_COLOUR = "#444444"        # path colour before any uniselector steps (as the sim page)
STOP, LIMIT = 50.0, 45.0        # unit.h: needle stops, uniselector limit (tesseract corners)

# the sim page's view
EYE = 3.5 * STOP
VIEW_YAW, VIEW_PITCH, VIEW_YW = 0.5, 0.3, 0.4
SPIN_RAD_S = 0.18               # the page's 4-D spin (0.003 a frame at 60 fps); 0 = still
PLOT_FILL = 0.92                # as the page: +-100 fills 92% of the square

MOVE_DEG = 1.5                  # any needle moves this far within MOVE_LOOKBACK_S = moving
MOVE_LOOKBACK_S = 0.5
STILL_DEG = 0.8                 # every needle within this peak-to-peak for STILL_WINDOW_S = still
STILL_WINDOW_S = 2.0
NEW_PLOT_AFTER_S = 30.0         # still at least this long, then a move clears and starts fresh
PATH_STEP_DEG = 0.3             # a new path point once the 4-D point has moved this far
PATH_CAP = 8000                 # past this the oldest go (a 3B+ redraws ~8k points a frame comfortably)
SAMPLE_HZ = 25                  # X lines come every 40 ms per unit
SIGNAL_TIMEOUT_S = 3.0

SCREEN_W, SCREEN_H = 1024, 600
FPS = 30
BG = (255, 255, 255)
EDGE_COLOUR = (242, 165, 154)   # the page's dashed tesseract
AXIS_COLOUR = (169, 167, 160)
HEAD_COLOUR = (29, 30, 32)
STATUS_COLOUR = (150, 150, 150)
PATH_W = 2
SHOW_STATUS = True              # small label in the left margin; False = plot only
# ------------------------------------------------------------------------

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402
try:
    import numpy as np
except ImportError:
    sys.exit("needs numpy: sudo apt install -y python3-numpy")


def hex_rgb(c):
    return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))


def mix(cols):
    """The page's mix(): the mean of the colours, floored."""
    rgb = [hex_rgb(c) for c in cols]
    return "#" + "".join(f"{sum(r[ch] for r in rgb) // len(rgb):02x}" for ch in range(3))


class Ring:
    """Latest needle of every unit, and uniselector steps, from whichever input."""

    def __init__(self):
        self.lock = threading.Lock()
        self.x = [0.0] * N_UNITS
        self.q = [None] * N_UNITS
        self.heard = [0.0] * N_UNITS
        self.stepped = set()            # units whose uniselector moved since the last take_steps()
        threading.Thread(target=self._run, daemon=True).start()

    def _note(self, unit, x, q):
        with self.lock:
            self.x[unit] = x
            if self.q[unit] is not None and q != self.q[unit]:
                self.stepped.add(unit)
            self.q[unit] = q
            self.heard[unit] = time.monotonic()

    @staticmethod
    def _frame(raw):
        """'~~X 1 0 seq t x q held [d]*5C' -> the content, if a checksum holds (as ringFrame)."""
        star = raw.rfind("*")
        if star < 2 or star + 3 > len(raw):
            return None
        try:
            want = int(raw[star + 1:star + 3], 16)
        except ValueError:
            return None
        for i in range(star - 1):
            if raw[i] in "PVXGSRC" and raw[i + 1] == " ":
                c = 0
                for ch in raw[i:star]:
                    c ^= ord(ch)
                if c == want:
                    return raw[i:star]
        return None

    def _take_ring_line(self, raw):
        body = self._frame(raw)
        if not body or body[0] != "X":
            return
        f = body.split()
        try:  # X from hops seq t x q held [d]
            unit, x, q = int(f[1]), float(f[5]), int(f[6])
        except (IndexError, ValueError):
            return
        if 0 <= unit < N_UNITS:
            self._note(unit, x, q)

    def _take_usb_line(self, raw):
        if not raw.startswith('{"ring"'):
            return
        try:
            units = json.loads(raw)["ring"]
        except (ValueError, KeyError):
            return
        for u in units:  # [i, heard, t, x, q, held, needle, raw, mode, out, on, D]
            if u[1]:
                self._note(int(u[0]), float(u[3]), int(u[4]))

    def _run(self):
        if INPUT_MODE == "sim":
            return self._run_sim()
        import serial  # pyserial
        port = RING_PORT if INPUT_MODE == "ring" else USB_PORT
        take = self._take_ring_line if INPUT_MODE == "ring" else self._take_usb_line
        while True:
            try:
                with serial.Serial(port, BAUD, timeout=1) as s:
                    while True:
                        raw = s.readline()
                        if raw:
                            take(raw.decode("ascii", "ignore").strip())
            except Exception as e:  # not there yet / unplugged: keep trying
                print(f"{port}: {e}; retrying", file=sys.stderr)
                time.sleep(2)

    def _run_sim(self):
        """Four coupled needles that wander, step past the limit, and settle; kicked now and then."""
        x = [random.uniform(-30, 30) for _ in range(4)]
        v, q = [0.0] * 4, [0] * 4
        w = [[random.uniform(-1, 1) for _ in range(4)] for _ in range(4)]
        next_kick = time.monotonic() + 3
        while True:
            now = time.monotonic()
            if now > next_kick:
                v[random.randrange(4)] += random.uniform(-120, 120)
                next_kick = now + random.choice([10, 20, 45, 60])
            for i in range(4):
                a = -1.5 * x[i] - 0.9 * v[i] + sum(w[i][j] * x[j] for j in range(4))
                v[i] += a * 0.04
                x[i] = max(-STOP, min(STOP, x[i] + v[i] * 0.04))
                if abs(x[i]) > LIMIT:        # a uniselector steps: new weights for this unit
                    q[i] = (q[i] + 1) % 25
                    w[i] = [random.uniform(-1, 1) for _ in range(4)]
                    x[i] *= 0.9
                self._note(i, x[i], q[i])
            time.sleep(0.04)

    def snapshot(self):
        with self.lock:
            s, self.stepped = self.stepped, set()
            return list(self.x), max(self.heard), s


class Plot:
    """The path, and whether a move continues it or starts a new one."""

    def __init__(self):
        self.state = "WAITING"
        self.frozen_at = None
        self.pts = deque(maxlen=PATH_CAP)     # (x0, x1, x2, x3, colour index)
        self.colours = [START_COLOUR]
        self.colour = 0
        self.recent = deque()                 # (t, xs) for the move / still tests

    def _colour_ix(self, c):
        if c not in self.colours:
            self.colours.append(c)
        return self.colours.index(c)

    def _spread(self, t0):
        pts = [xs for t, xs in self.recent if t >= t0]
        if len(pts) < 2:
            return None
        return max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(N_UNITS))

    def update(self, xs, stepped, now):
        self.recent.append((now, xs))
        while self.recent and self.recent[0][0] < now - max(MOVE_LOOKBACK_S, STILL_WINDOW_S) - 0.5:
            self.recent.popleft()
        moved = (self._spread(now - MOVE_LOOKBACK_S) or 0) > MOVE_DEG

        if self.state == "WAITING" and moved:
            self.state = "MOVING"
        elif self.state == "MOVING":
            s = self._spread(now - STILL_WINDOW_S)
            if s is not None and s < STILL_DEG:
                self.state, self.frozen_at = "STILL", now - STILL_WINDOW_S
        elif self.state == "STILL" and moved:
            if now - self.frozen_at >= NEW_PLOT_AFTER_S:
                self.pts.clear()                         # long rest: the old path goes
                self.colours, self.colour = [START_COLOUR], 0
            self.state, self.frozen_at = "MOVING", None

        if stepped:
            self.colour = self._colour_ix(mix([UNIT_COLOURS[u] for u in sorted(stepped)]))
        if self.state == "MOVING":
            last = self.pts[-1] if self.pts else None
            if last is None or sum((xs[i] - last[i]) ** 2 for i in range(N_UNITS)) > PATH_STEP_DEG ** 2 \
                    or last[4] != self.colour:
                self.pts.append((*xs, self.colour))

    def still_for(self, now):
        return now - self.frozen_at if self.frozen_at else 0.0


class Projector:
    """The sim page's proj: two 4-D turns (xw spins), perspective along w, then yaw and pitch."""

    def __init__(self):
        self.xw = 0.0
        side = min(SCREEN_W, SCREEN_H)
        self.sc = side / 2 * PLOT_FILL / 100
        self.ox, self.oy = SCREEN_W / 2, SCREEN_H / 2

    def project(self, a):
        """a: (n, 4) array -> (n, 2) screen points."""
        c1, s1 = math.cos(self.xw), math.sin(self.xw)
        c2, s2 = math.cos(VIEW_YW), math.sin(VIEW_YW)
        c3, s3 = math.cos(VIEW_YAW), math.sin(VIEW_YAW)
        c4, s4 = math.cos(VIEW_PITCH), math.sin(VIEW_PITCH)
        x0, x1, x2, x3 = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        px = x0 * c1 - x3 * s1
        pw = x0 * s1 + x3 * c1
        py = x1 * c2 - pw * s2
        pw = x1 * s2 + pw * c2
        k = EYE / (EYE - pw)
        X3, Y3, Z3 = px * k, py * k, x2 * k
        Z4 = X3 * s3 + Z3 * c3
        sx = self.ox + self.sc * (X3 * c3 - Z3 * s3)
        sy = self.oy - self.sc * (Y3 * c4 - Z4 * s4)
        return np.stack([sx, sy], axis=1)


CORNERS = np.array([[a, b, c, d] for a in (-LIMIT, LIMIT) for b in (-LIMIT, LIMIT)
                    for c in (-LIMIT, LIMIT) for d in (-LIMIT, LIMIT)])
EDGES = [(i, j) for i in range(16) for j in range(i + 1, 16)
         if int(np.sum(CORNERS[i] != CORNERS[j])) == 1]
AXES = np.array([[0, 0, 0, 0]] + [[STOP if k == u else 0 for k in range(4)] for u in range(4)]
                + [[STOP * 1.14 if k == u else 0 for k in range(4)] for u in range(4)], dtype=float)


def dashed(screen, colour, p, q, dash=3, gap=5):
    (x1, y1), (x2, y2) = p, q
    length = math.hypot(x2 - x1, y2 - y1)
    if length < 1:
        return
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    d = 0.0
    while d < length:
        e = min(d + dash, length)
        pygame.draw.line(screen, colour, (x1 + ux * d, y1 + uy * d), (x1 + ux * e, y1 + uy * e), 1)
        d += dash + gap


def draw(screen, font, proj, plot, head, now, no_signal):
    screen.fill(BG)
    c = proj.project(CORNERS)
    for i, j in EDGES:
        dashed(screen, EDGE_COLOUR, c[i], c[j])
    ax = proj.project(AXES)
    for u in range(N_UNITS):
        pygame.draw.line(screen, AXIS_COLOUR, ax[0], ax[1 + u], 2)
        lbl = font.render(UNIT_NAMES[u], True, hex_rgb(UNIT_COLOURS[u]))
        screen.blit(lbl, lbl.get_rect(center=(ax[5 + u][0], ax[5 + u][1])))

    if plot.pts:
        arr = np.array(plot.pts, dtype=float)
        pts = proj.project(arr[:, :4])
        cols = arr[:, 4].astype(int)
        cuts = np.flatnonzero(np.diff(cols)) + 1   # where the colour changes
        starts = np.concatenate([[0], cuts])
        ends = np.concatenate([cuts, [len(cols)]])
        for s, e in zip(starts, ends):
            seg = pts[max(0, s - 1):e].tolist()      # overlap one point so runs join up
            if len(seg) >= 2:
                pygame.draw.lines(screen, hex_rgb(plot.colours[cols[s]]), False, seg, PATH_W)
        if plot.state == "MOVING":                   # join the path to where the needles are now
            hp = proj.project(np.array([head], dtype=float))[0]
            pygame.draw.line(screen, hex_rgb(plot.colours[plot.colour]), pts[-1], hp, PATH_W)
    hp = proj.project(np.array([head], dtype=float))[0]
    pygame.draw.circle(screen, HEAD_COLOUR, (int(hp[0]), int(hp[1])), 6)

    if SHOW_STATUS:
        if no_signal:
            label = "no signal"
        elif plot.state == "STILL":
            f = plot.still_for(now)
            label = f"still {f:.0f}s" + ("  next move: new plot" if f >= NEW_PLOT_AFTER_S else "")
        else:
            label = plot.state.lower()
        screen.blit(font.render(label, True, STATUS_COLOUR), (12, 10))

    pygame.display.flip()


def main():
    headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
    pygame.display.init()   # not pygame.init(): no audio needed
    pygame.font.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), 0 if headless else pygame.FULLSCREEN)
    pygame.mouse.set_visible(False)
    font = pygame.font.Font(None, 26)
    clock = pygame.time.Clock()

    ring, plot, proj = Ring(), Plot(), Projector()
    next_sample = 0.0
    last = time.monotonic()
    shot_at = float(os.environ.get("SCREENSHOT_AFTER", "0"))  # testing only
    t_start = last

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit()
                return
        now = time.monotonic()
        proj.xw += SPIN_RAD_S * (now - last)
        last = now
        xs, last_heard, stepped = ring.snapshot()
        no_signal = now - last_heard > SIGNAL_TIMEOUT_S
        if now >= next_sample and not no_signal:
            plot.update(xs, stepped, now)
            next_sample = now + 1.0 / SAMPLE_HZ
        draw(screen, font, proj, plot, xs, now, no_signal)
        if shot_at and now - t_start > shot_at:
            pygame.image.save(screen, os.environ.get("SCREENSHOT_PATH", "shot.png"))
            pygame.quit()
            return
        clock.tick(FPS)


if __name__ == "__main__":
    main()

# ------------------------------------------------------------------ SETUP
# Test without nodes: INPUT_MODE = "sim".
# Check the ring tap first: cat /dev/serial0   (X/R/P/V lines scrolling past = good)
# "usb" mode: the node's USB 5 V meets the node's own 5 V supply (README warns against it on the
# SuperMini). Use a data-only cable or a USB power blocker. "ring" mode avoids this entirely.
