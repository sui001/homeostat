#!/usr/bin/env python3
"""
PROJECT: Homeostat pot node ring
DEVICE:  Plot display (Raspberry Pi 3B+ + 7" HDMI Display-C, 1024x600)

A silent fifth listener on the wired ring. It taps one ring wire receive-only, reads every unit's
X line (each line visits every wire once, so one wire carries all four), and draws the four
needles as traces, fullscreen, nothing else. It never sends, so the ring doesn't know it's there.

BEHAVIOUR:
  WAITING  - nothing drawn yet since power-up
  MOVING   - needles moving: the trace runs live
  STILL    - needles still: the trace freezes and is held on screen, however long that is
  When the needles move again:
    still < NEW_PLOT_AFTER_S (30 s) -> the same plot carries on (the pause shows as flat lines)
    still >= NEW_PLOT_AFTER_S       -> the old plot is cleared and a new one starts
  Ticks along the top mark uniselector steps, in the unit's colour: where the machine reorganised.

INPUT (pick one in CONFIG):
  "ring" - Pi UART RX tapped onto one ring wire (default, see WIRING)
  "usb"  - one node's USB, reading its {"ring":[...]} JSON (10 Hz; see the 5 V note at the bottom)
  "sim"  - fake homeostat, for testing without the nodes

WIRING ("ring" mode):
  A tap, not a break: the wire still runs node A TX -> node B RX, the Pi listens on it as well.

    Node A GPIO17 --220R--+------------> Node B GPIO16      (ring unchanged)
                          |
                          +--1k--------> Pi pin 10 (GPIO15, RXD)

  Pi pin 6 (GND) -> ring GND. Pi TX is not connected. 3.3 V both sides, no level shifting.
  The 1k (up to 10k) keeps a live ring from powering an unpowered Pi through its RX pin.
  Keep the tap short (< 30 cm).

CONFIG.TXT (/boot/firmware/config.txt on Bookworm):
  hdmi_group=2
  hdmi_mode=87
  hdmi_cvt 1024 600 60 6 0 0 0
  enable_uart=1
  dtoverlay=disable-bt          # gives /dev/serial0 the good UART (PL011) instead of the mini UART
  Then: sudo raspi-config -> Interface -> Serial Port -> login shell NO, hardware YES.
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
VERSION = "1.1"

INPUT_MODE = "ring"             # "ring" | "usb" | "sim"
RING_PORT = "/dev/serial0"
USB_PORT = "/dev/ttyACM0"       # S3 SuperMini; a DevKitC (CP210x) shows as /dev/ttyUSB0
BAUD = 115200                   # ring is 8N2; reading it as 8N1 is fine

N_UNITS = 4
UNIT_NAMES = ["TL", "TR", "BR", "BL"]
X_MIN, X_MAX = -50.0, 50.0      # unit.h STOP; LIMIT (+-45) drawn as dashed lines
X_LIMIT = 45.0

MOVE_DEG = 1.5                  # any needle moves this far within MOVE_LOOKBACK_S = moving
MOVE_LOOKBACK_S = 0.5
STILL_DEG = 0.8                 # every needle within this peak-to-peak for STILL_WINDOW_S = still
STILL_WINDOW_S = 2.0
NEW_PLOT_AFTER_S = 30.0         # still at least this long, then a move clears and starts fresh
PRETRIGGER_S = 2.0              # calm shown before a new plot's first move
MIN_PLOT_SPAN_S = 20.0          # x axis at least this wide, grows with the plot
MAX_PLOT_SPAN_S = 240.0         # past this the plot scrolls rather than squashing
SAMPLE_HZ = 25                  # history rate (X lines come every 40 ms per unit)
SIGNAL_TIMEOUT_S = 3.0          # no unit heard this long -> "no signal"
HISTORY_S = 600                 # how much history is kept in memory

SCREEN_W, SCREEN_H = 1024, 600
FPS = 30
BG = (12, 12, 16)
GRID = (40, 40, 50)
AXIS_TXT = (110, 110, 125)
UNIT_COLOURS = [(240, 90, 80), (90, 200, 120), (80, 150, 240), (240, 200, 70)]
LINE_W = 2
SHOW_STATUS = True              # small label top-left; False = plot only
# ------------------------------------------------------------------------

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402


class Ring:
    """Latest needle of every unit, and the uniselector steps, from whichever input."""

    def __init__(self):
        self.lock = threading.Lock()
        self.x = [0.0] * N_UNITS
        self.q = [None] * N_UNITS
        self.heard = [0.0] * N_UNITS
        self.steps = deque(maxlen=2000)        # (time, unit): a uniselector moved on
        threading.Thread(target=self._run, daemon=True).start()

    def _note(self, unit, x, q):
        now = time.monotonic()
        with self.lock:
            self.x[unit] = x
            if self.q[unit] is not None and q != self.q[unit]:
                self.steps.append((now, unit))
            self.q[unit] = q
            self.heard[unit] = now

    # -- the ring's own line format, as node_v1_24 sends it --------------------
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
        """Four coupled damped needles, kicked now and then, stepping when they pass the limit."""
        x, v, q = [0.0] * 4, [0.0] * 4, [0, 0, 0, 0]
        next_kick = time.monotonic() + 3
        while True:
            now = time.monotonic()
            if now > next_kick:
                v[random.randrange(4)] += random.uniform(-150, 150)
                next_kick = now + random.choice([8, 15, 45, 60])
            for i in range(4):
                a = -4 * x[i] - 1.0 * v[i] + 2 * (sum(x) / 4 - x[i])
                v[i] += a * 0.04
                x[i] = max(X_MIN, min(X_MAX, x[i] + v[i] * 0.04))
                if abs(x[i]) > X_LIMIT:
                    q[i] = (q[i] + 1) % 25
                self._note(i, x[i], q[i])
            time.sleep(0.04)

    def snapshot(self):
        with self.lock:
            return list(self.x), max(self.heard), list(self.steps)


def spread_since(hist, t0):
    """Biggest peak-to-peak of any needle over history newer than t0 (None if too little)."""
    lo, hi, n = [math.inf] * N_UNITS, [-math.inf] * N_UNITS, 0
    for t, xs in reversed(hist):
        if t < t0:
            break
        n += 1
        for i, v in enumerate(xs):
            lo[i], hi[i] = min(lo[i], v), max(hi[i], v)
    return None if n < 2 else max(h - l for h, l in zip(hi, lo))


class Plot:
    """When a plot starts, when it froze, and whether a move continues it or starts a new one."""

    def __init__(self):
        self.state = "WAITING"
        self.start = None      # where the plot's time axis begins (its first move)
        self.frozen_at = None  # when the needles went still

    def update(self, hist, now):
        moved = (spread_since(hist, now - MOVE_LOOKBACK_S) or 0) > MOVE_DEG

        if self.state == "WAITING":
            if moved:
                self.state, self.start = "MOVING", now

        elif self.state == "MOVING":
            s = spread_since(hist, now - STILL_WINDOW_S)
            if s is not None and s < STILL_DEG:
                self.state = "STILL"
                self.frozen_at = now - STILL_WINDOW_S   # it went still a window ago

        elif self.state == "STILL" and moved:
            if now - self.frozen_at >= NEW_PLOT_AFTER_S:
                self.start = now                        # long rest: the old plot goes
            self.state, self.frozen_at = "MOVING", None

    def still_for(self, now):
        return now - self.frozen_at if self.frozen_at else 0.0


def draw(screen, font, hist, steps, plot, now, no_signal):
    screen.fill(BG)
    pl, pr, pt, pb = 46, 14, 22, 28
    pw, ph = SCREEN_W - pl - pr, SCREEN_H - pt - pb
    span_x = X_MAX - X_MIN

    def ymap(v):
        return pt + ph * (1 - (max(X_MIN, min(X_MAX, v)) - X_MIN) / span_x)

    for v in (-50, -25, 0, 25, 50):
        y = ymap(v)
        pygame.draw.line(screen, GRID, (pl, y), (pl + pw, y), 1)
        screen.blit(font.render(f"{v:+d}" if v else "0", True, AXIS_TXT), (6, y - 8))
    for v in (-X_LIMIT, X_LIMIT):  # where a uniselector steps
        y = ymap(v)
        for x in range(pl, pl + pw, 12):
            pygame.draw.line(screen, GRID, (x, y), (x + 5, y), 1)

    if plot.start is not None:
        t_end = plot.frozen_at or now
        t0 = plot.start - PRETRIGGER_S
        span = min(max(MIN_PLOT_SPAN_S, t_end - t0), MAX_PLOT_SPAN_S)
        t0 = max(t0, t_end - span)

        def xmap(t):
            return pl + pw * (t - t0) / span

        tick = 5 if span <= 60 else (10 if span <= 120 else 30)
        s = math.ceil((t0 - plot.start) / tick) * tick
        while plot.start + s <= t0 + span:
            x = xmap(plot.start + s)
            pygame.draw.line(screen, GRID, (x, pt), (x, pt + ph), 1)
            screen.blit(font.render(f"{s:g}s", True, AXIS_TXT), (x - 10, pt + ph + 6))
            s += tick

        for t, u in steps:
            if t0 <= t <= t_end:
                x = xmap(t)
                pygame.draw.line(screen, UNIT_COLOURS[u], (x, pt - 14 + 3 * u), (x, pt - 6 + 3 * u), 2)

        pts = [(t, v) for t, v in hist if t0 <= t <= t_end]
        pts = pts[::max(1, len(pts) // pw)]
        if len(pts) >= 2:
            for i in range(N_UNITS):
                pygame.draw.lines(screen, UNIT_COLOURS[i], False,
                                  [(xmap(t), ymap(v[i])) for t, v in pts], LINE_W)

    if SHOW_STATUS:
        if no_signal:
            label = "no signal"
        elif plot.state == "STILL":
            f = plot.still_for(now)
            label = f"still {f:.0f}s" + ("  (next move starts a new plot)" if f >= NEW_PLOT_AFTER_S else "")
        else:
            label = plot.state.lower()
        screen.blit(font.render(label, True, AXIS_TXT), (pl + 8, pt + 4))
        for i, n in enumerate(UNIT_NAMES):
            screen.blit(font.render(n, True, UNIT_COLOURS[i]), (pl + pw - 150 + 38 * i, pt + 4))

    pygame.display.flip()


def main():
    headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
    pygame.display.init()   # not pygame.init(): no audio needed
    pygame.font.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), 0 if headless else pygame.FULLSCREEN)
    pygame.mouse.set_visible(False)
    font = pygame.font.Font(None, 22)
    clock = pygame.time.Clock()

    ring, plot = Ring(), Plot()
    hist = deque(maxlen=int(HISTORY_S * SAMPLE_HZ))
    next_sample = 0.0
    shot_at = float(os.environ.get("SCREENSHOT_AFTER", "0"))  # testing only
    t_start = time.monotonic()

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit()
                return
        now = time.monotonic()
        xs, last_heard, steps = ring.snapshot()
        no_signal = now - last_heard > SIGNAL_TIMEOUT_S
        if now >= next_sample and not no_signal:
            hist.append((now, xs))
            next_sample = now + 1.0 / SAMPLE_HZ
        plot.update(hist, now)
        draw(screen, font, hist, steps, plot, now, no_signal)
        if shot_at and now - t_start > shot_at:
            pygame.image.save(screen, os.environ.get("SCREENSHOT_PATH", "shot.png"))
            pygame.quit()
            return
        clock.tick(FPS)


if __name__ == "__main__":
    main()

# ------------------------------------------------------------------ SETUP
# Pi OS Lite (Bookworm), then:
#   sudo apt install -y python3-pygame python3-serial
#   sudo usermod -aG dialout,video,render,input $USER
# Config.txt and raspi-config as in the header. Reboot.
#
# Check the tap before the display: cat /dev/serial0   (X/R/P/V lines scrolling past = good)
# Test without nodes: INPUT_MODE = "sim".
#
# Autostart, no login: /etc/systemd/system/homeostat-display.service
#   [Unit]
#   Description=Homeostat plot display
#   After=multi-user.target
#   [Service]
#   User=pi
#   Environment=SDL_VIDEODRIVER=kmsdrm
#   ExecStart=/usr/bin/python3 /home/pi/homeostat_display_v1_1.py
#   Restart=always
#   [Install]
#   WantedBy=multi-user.target
# sudo systemctl enable --now homeostat-display
#
# "usb" mode: the node's USB 5 V meets the node's own 5 V supply (README warns against it on the
# SuperMini). Use a data-only cable or a USB power blocker. "ring" mode avoids this entirely.
