#!/usr/bin/env python3
"""
Homeostat emulator (W. Ross Ashby, 1948) with a tkinter GUI.

Structure
---------
Unit        one box: magnet, three input channels (A, B, C), self-feedback coil D,
            output stage with zero-set E, relay F, 25-position uniselector.
Timer       the fifth box: one pulse every T seconds (1-10 s), common to all units.
Homeostat   four units wired all-to-all as in the wiring drawing:
            in1 <- previous unit (anticlockwise), in2 <- opposite unit, in3 <- next unit (clockwise).
GUI         four front panels, the timer box, a strip chart of the four deflections, an event log,
            and on the right a square 4-D view: the four deflections (TL, TR, BR, BL) as one point
            inside the tesseract of the +/-45 degree limits, with the path it has traced. The path takes
            the colour of the unit whose uniselector stepped last (a mixture when several stepped at
            once). The tesseract turns slowly in 4-D; its 4-D depth is shown by perspective (cube within
            a cube); drag in the view to turn it in 3-D.

Functional model (one unit i, angles in degrees)
------------------------------------------------
output current      I_i   = clamp(theta_i - E_i, -STOP, STOP)          (zero at the magnet's zero-set position)
relay F             F_i   = |I_i| > LIMIT                               (LIMIT corresponds to 45 deg)
coil current, in k  hand path:        X_k * P_k * I_src          (X = +/-1, P in [0,1] = fraction reaching the coil)
                    uniselector path: s_(q,k) * r_(q,k) * I_src  (preset at construction; s = +/-1 if UNISELECTOR_SIGNED)
coil D              I_D   = X_D * P_D * I_i
torque              tau_i = K_COIL * (I_A + I_B + I_C + I_D)
motion              J theta'' = tau - C_DAMP theta'       (no spring: a pivoted magnet in water)
end stops           |theta| <= STOP
stepping            at each timer pulse, every unit whose F is closed advances its uniselector by one
                    position (q -> q+1 mod 25); nothing happens between pulses.

Simplifications, stated so they can be revisited:
 * the output is treated as a current source: the same current reaches all three receiving coils
   regardless of their P settings (in the real series loop, P settings change the loop resistance slightly);
 * valve saturation is represented by the end stops of the trough;
 * the uniselector resistor schedule is generated from a seeded random number generator
   (Ashby's own schedule, taken from Fisher and Yates, is not recorded).
"""

import math
import random
import time
import tkinter as tk
from tkinter import ttk

# ------------------------------------------------------------------ parameters
LIMIT = 45.0          # degrees: relay F closes beyond this (as output current)
STOP = 50.0           # degrees: trough end stops (the photographs show little travel beyond the 45-degree marks)
K_COIL = 4.0          # torque per unit coil current (deg/s^2 per deg of source deflection at P = 1)
J_INERTIA = 1.0
C_DAMP = 4.0          # viscous damping (water trough)
N_POS = 25            # uniselector positions
UNISELECTOR_SIGNED = True   # open question: do uniselector positions fix sign as well as magnitude?
DT = 0.005            # physics step, s
VIEW_SIZE = 640       # side of the square 4-D view, px (it is never taller than the panels on the left)
UNIT_NAMES = ["TL", "TR", "BR", "BL"]            # clockwise
CHANNELS = ["A", "B", "C"]
# wiring: unit i, channel k receives from unit SOURCE[i][k]
SOURCE = [[(i - 1) % 4, (i + 2) % 4, (i + 1) % 4] for i in range(4)]   # in1 <- previous, in2 <- opposite, in3 <- next


# ------------------------------------------------------------------ model
class Unit:
    def __init__(self, index, rng):
        self.index = index
        self.name = UNIT_NAMES[index]
        self.theta = 0.0            # magnet deflection, deg
        self.omega = 0.0            # deg/s
        self.E = 0.0                # zero-set offset, deg
        self.S = ["hand", "hand", "hand"]   # per channel: "hand" (X,P) or "uni"
        self.X = [-1, -1, -1]       # polarity on the hand path
        self.P = [0.3, 0.3, 0.3]    # fraction on the hand path
        self.XD = -1                # self-feedback polarity (negative = self-restoring)
        self.PD = 1.0
        self.q = 0                  # uniselector position 0..24
        self.blocked = False        # magnet held (bar across the trough)
        self.held = False           # magnet held by the operator's hand (mouse drag)
        self.F = False
        self.I_out = 0.0
        self.coil_I = [0.0, 0.0, 0.0, 0.0]
        # preset schedule: 25 positions x 3 channels, (sign, magnitude)
        self.schedule = [[((rng.choice([-1, 1]) if UNISELECTOR_SIGNED else 1), round(rng.uniform(0.1, 1.0), 2))
                          for _ in range(3)] for _ in range(N_POS)]

    def output(self):
        self.I_out = max(-STOP, min(STOP, self.theta - self.E))
        self.F = abs(self.I_out) > LIMIT
        return self.I_out

    def coupling(self, k):
        """signed fraction applied to the incoming current on channel k"""
        if self.S[k] == "hand":
            return self.X[k] * self.P[k]
        s, r = self.schedule[self.q][k]
        return s * r

    def step_uniselector(self):
        self.q = (self.q + 1) % N_POS

    def integrate(self, inputs, dt):
        """inputs: the three source output currents (already computed for this step)"""
        for k in range(3):
            self.coil_I[k] = self.coupling(k) * inputs[k]
        self.coil_I[3] = self.XD * self.PD * self.I_out
        tau = K_COIL * sum(self.coil_I)
        if self.blocked or self.held:
            self.omega = 0.0
            return
        alpha = (tau - C_DAMP * self.omega) / J_INERTIA
        self.omega += alpha * dt
        self.theta += self.omega * dt
        if self.theta > STOP:
            self.theta, self.omega = STOP, 0.0
        elif self.theta < -STOP:
            self.theta, self.omega = -STOP, 0.0


class Timer:
    def __init__(self, period=3.0):
        self.period = period
        self.running = True
        self.next_pulse = period
        self.last_pulse = -1.0

    def tick(self, t):
        """returns True once per pulse"""
        if self.running and t >= self.next_pulse:
            self.next_pulse = t + self.period
            self.last_pulse = t
            return True
        return False

    def set_period(self, T, t_now):
        self.period = T
        self.next_pulse = min(self.next_pulse, t_now + T)


class Homeostat:
    def __init__(self, seed=1):
        self.rng = random.Random(seed)
        self.units = [Unit(i, self.rng) for i in range(4)]
        self.timer = Timer()
        self.t = 0.0
        self.events = []
        self.last_stepped = []      # indices of the units whose uniselectors stepped at the last stepping pulse

    def step(self, dt=DT):
        I = [u.output() for u in self.units]
        for i, u in enumerate(self.units):
            u.integrate([I[SOURCE[i][k]] for k in range(3)], dt)
        self.t += dt
        if self.timer.tick(self.t):
            self.pulse()

    def pulse(self):
        stepped = []
        for u in self.units:
            u.output()
            if u.F:
                u.step_uniselector()
                note = "" if "uni" in u.S else " (all channels on hand path: no effect)"
                stepped.append(f"{u.name} -> {u.q + 1}{note}")
        if stepped:
            self.last_stepped = [u.index for u in self.units if u.F]
            self.events.append((self.t, "pulse: " + ", ".join(stepped)))
        else:
            self.events.append((self.t, "pulse: all within limits"))


# ------------------------------------------------------------------ GUI
COLORS = {"TL": "#d62728", "TR": "#1f77b4", "BR": "#9467bd", "BL": "#2ca02c"}


class UnitPanel(ttk.LabelFrame):
    DIAL = 180

    def __init__(self, master, unit, app):
        super().__init__(master, text=f"Unit {unit.name}", padding=6)
        self.unit, self.app = unit, app
        # --- magnet dial
        self.canvas = tk.Canvas(self, width=self.DIAL, height=self.DIAL * 0.62, bg="white", highlightthickness=1,
                                highlightbackground="#999")
        self.canvas.grid(row=0, column=0, columnspan=4, pady=(0, 4))
        self.canvas.bind("<Button-1>", self.drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.needle = None
        self.draw_dial()
        # --- channel rows
        hdr = ttk.Frame(self)
        hdr.grid(row=1, column=0, columnspan=4, sticky="w")
        for j, h in enumerate(["in", "S", "X", "P"]):
            ttk.Label(hdr, text=h, width=[9, 5, 4, 12][j], font=("TkDefaultFont", 8)).grid(row=0, column=j)
        self.S_var, self.X_btn, self.P_var = [], [], []
        for k in range(3):
            row = ttk.Frame(self)
            row.grid(row=2 + k, column=0, columnspan=4, sticky="w")
            src = UNIT_NAMES[SOURCE[unit.index][k]]
            ttk.Label(row, text=f"{k + 1} {CHANNELS[k]}←{src}", width=9).grid(row=0, column=0)
            sv = tk.StringVar(value=unit.S[k])
            ttk.Checkbutton(row, text="uni", variable=sv, onvalue="uni", offvalue="hand",
                            command=lambda k=k, sv=sv: self.set_S(k, sv.get()), width=4).grid(row=0, column=1)
            xb = ttk.Button(row, text="+" if unit.X[k] > 0 else "−", width=3, command=lambda k=k: self.toggle_X(k))
            xb.grid(row=0, column=2)
            pv = tk.DoubleVar(value=unit.P[k])
            ttk.Scale(row, from_=0.0, to=1.0, variable=pv, length=90,
                      command=lambda v, k=k, pv=pv: self.set_P(k, pv.get())).grid(row=0, column=3)
            self.S_var.append(sv); self.X_btn.append(xb); self.P_var.append(pv)
        # --- D row and E
        row = ttk.Frame(self)
        row.grid(row=5, column=0, columnspan=4, sticky="w")
        ttk.Label(row, text="D (self)", width=9).grid(row=0, column=0)
        ttk.Label(row, text="", width=4).grid(row=0, column=1)
        self.XD_btn = ttk.Button(row, text="+" if unit.XD > 0 else "−", width=3, command=self.toggle_XD)
        self.XD_btn.grid(row=0, column=2)
        self.PD_var = tk.DoubleVar(value=unit.PD)
        ttk.Scale(row, from_=0.0, to=1.0, variable=self.PD_var, length=90,
                  command=lambda v: setattr(self.unit, "PD", self.PD_var.get())).grid(row=0, column=3)
        row = ttk.Frame(self)
        row.grid(row=6, column=0, columnspan=4, sticky="w")
        ttk.Label(row, text="E zero-set", width=9).grid(row=0, column=0)
        self.E_var = tk.DoubleVar(value=unit.E)
        ttk.Scale(row, from_=-20, to=20, variable=self.E_var, length=150,
                  command=lambda v: setattr(self.unit, "E", self.E_var.get())).grid(row=0, column=1, columnspan=3)
        # --- status row
        row = ttk.Frame(self)
        row.grid(row=7, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.block_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="block magnet", variable=self.block_var,
                        command=lambda: setattr(self.unit, "blocked", self.block_var.get())).grid(row=0, column=0)
        self.F_lamp = tk.Label(row, text=" F ", bg="#ddd", relief="ridge", width=3)
        self.F_lamp.grid(row=0, column=1, padx=6)
        self.uni_lbl = ttk.Label(row, text="U: 1", width=6)
        self.uni_lbl.grid(row=0, column=2)
        self.out_lbl = ttk.Label(row, text="I: 0.0", width=9)
        self.out_lbl.grid(row=0, column=3)
        self.triple_lbl = ttk.Label(self, text="", font=("TkFixedFont", 8), foreground="#555")
        self.triple_lbl.grid(row=8, column=0, columnspan=4, sticky="w")
        self.k_lbl = ttk.Label(self, text="", font=("TkFixedFont", 8), foreground="#555")
        self.k_lbl.grid(row=9, column=0, columnspan=4, sticky="w")
        self.status_lbl = tk.Label(self, text="", font=("TkDefaultFont", 8), fg="#7a1500", bg="#fff3c8", wraplength=300, justify="left", anchor="w")
        self.status_lbl.grid(row=10, column=0, columnspan=4, sticky="w")

    # dial geometry: pivot at bottom centre, needle up = 0 deg, positive = clockwise
    def centre(self):
        return self.DIAL / 2, self.DIAL * 0.58

    def draw_dial(self):
        cx, cy = self.centre()
        r = self.DIAL * 0.5
        c = self.canvas
        c.create_arc(cx - r, cy - r, cx + r, cy + r, start=90 - STOP, extent=2 * STOP, style="arc", outline="#444", width=2)
        for a, col in [(-LIMIT, "#c00"), (LIMIT, "#c00"), (0, "#888")]:
            x1, y1 = cx + (r - 10) * math.sin(math.radians(a)), cy - (r - 10) * math.cos(math.radians(a))
            x2, y2 = cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a))
            c.create_line(x1, y1, x2, y2, fill=col, width=2)
        c.create_text(cx - r * 0.44, cy - r * 0.42, text="−45°", font=("TkDefaultFont", 7), fill="#c00")
        c.create_text(cx + r * 0.44, cy - r * 0.42, text="+45°", font=("TkDefaultFont", 7), fill="#c00")
        c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill="#333")
        self.needle = c.create_line(cx, cy, cx, cy - r + 12, width=4, fill=COLORS[self.unit.name], capstyle="round")
        self.angle_txt = c.create_text(cx, cy - r * 0.35, text="0.0°", font=("TkDefaultFont", 9))

    def drag(self, ev):
        cx, cy = self.centre()
        a = math.degrees(math.atan2(ev.x - cx, cy - ev.y))
        self.unit.theta = max(-STOP, min(STOP, a))
        self.unit.omega = 0.0
        self.unit.held = True

    def release(self, ev):
        self.unit.held = False

    def set_S(self, k, v):
        self.unit.S[k] = v

    def toggle_X(self, k):
        self.unit.X[k] = -self.unit.X[k]
        self.X_btn[k].config(text="+" if self.unit.X[k] > 0 else "−")

    def toggle_XD(self):
        self.unit.XD = -self.unit.XD
        self.XD_btn.config(text="+" if self.unit.XD > 0 else "−")

    def set_P(self, k, v):
        self.unit.P[k] = v

    def refresh(self):
        u = self.unit
        cx, cy = self.centre()
        r = self.DIAL * 0.5
        a = math.radians(u.theta)
        self.canvas.coords(self.needle, cx, cy, cx + (r - 12) * math.sin(a), cy - (r - 12) * math.cos(a))
        self.canvas.itemconfig(self.angle_txt, text=f"{u.theta:+.1f}°")
        self.F_lamp.config(bg="#e33" if u.F else "#ddd")
        self.uni_lbl.config(text=f"U: {u.q + 1}")
        self.out_lbl.config(text=f"I: {u.I_out:+.1f}")
        trip = "  ".join(f"{CHANNELS[k]}{'+' if s > 0 else '-'}{r:.2f}" for k, (s, r) in enumerate(u.schedule[u.q]))
        active = "".join("u" if u.S[k] == "uni" else "h" for k in range(3))
        self.triple_lbl.config(text=f"pos {u.q + 1}: {trip}   paths {active}")
        ks = "  ".join(f"{CHANNELS[k]}{u.coupling(k):+.2f}" for k in range(3)) + f"  D{u.XD * u.PD:+.2f}"
        self.k_lbl.config(text=f"in force: {ks}")
        if not u.F:
            msg = ""
        elif "uni" in u.S:
            msg = "F closed: uniselector steps at each pulse on " + ",".join(CHANNELS[k] for k in range(3) if u.S[k] == "uni")
        else:
            msg = "F closed: steps have no effect, all channels on hand path (set S to uni)"
        if u.F:
            # inward torque available right now: inputs at most sum|I_src| (|coupling| <= 1), plus or minus coil D
            max_in = sum(abs(self.app.m.units[SOURCE[u.index][k]].I_out) for k in range(3))
            self_in = -u.XD * u.PD * abs(u.I_out)
            if max_in + self_in <= 3.0:
                msg += (f"\nTRAPPED: inputs can supply at most {max_in:.0f} inward, D supplies {self_in:+.0f}. "
                        "No uniselector position can restore this unit while the others stay near centre: "
                        "set X_D negative and raise P_D, or disturb the other units.")
            elif u.XD > 0:
                msg += "\nself-feedback D is positive: recovery depends on the other units' outputs"
            elif u.PD < 0.2:
                msg += "\nself-feedback D is weak: expect a long search"
        self.status_lbl.config(text=msg)


class StripChart(tk.Canvas):
    SPAN = 30.0  # seconds shown

    def __init__(self, master, width=700, height=160):
        super().__init__(master, width=width, height=height, bg="white", highlightthickness=1, highlightbackground="#999")
        self.w, self.h = width, height
        self.hist = []  # (t, [theta x4], pulse)

    def record(self, t, thetas, pulse):
        self.hist.append((t, list(thetas), pulse))
        while self.hist and self.hist[0][0] < t - self.SPAN:
            self.hist.pop(0)

    def redraw(self, t):
        self.delete("all")
        y = lambda th: self.h / 2 - th / STOP * (self.h / 2 - 8)
        x = lambda tt: self.w - (t - tt) / self.SPAN * self.w
        for lv, col in [(LIMIT, "#c00"), (-LIMIT, "#c00"), (0, "#bbb")]:
            self.create_line(0, y(lv), self.w, y(lv), fill=col, dash=(3, 3))
        for tt, _, p in self.hist:
            if p:
                self.create_line(x(tt), 0, x(tt), self.h, fill="#fc8")
        for i, name in enumerate(UNIT_NAMES):
            pts = [(x(tt), y(th[i])) for tt, th, _ in self.hist]
            if len(pts) > 1:
                self.create_line(*[c for p in pts for c in p], fill=COLORS[name], width=1.5)
        self.create_text(4, 8, anchor="w", text="deflection, last 30 s; orange = timer pulse", font=("TkDefaultFont", 8), fill="#666")


class TesseractView(tk.Canvas):
    """The four deflections as one point in 4-D, inside the tesseract of the +/-LIMIT limits.
    Projection: two 4-D rotations (xw, yw) -> perspective along w -> yaw/pitch in 3-D -> screen."""
    SPIN = 0.003          # radians of 4-D rotation per frame
    MAX_SEG = 800         # segments drawn per frame (the path is thinned beyond that)

    def __init__(self, master, size=560):
        super().__init__(master, width=size, height=size, bg="white", highlightthickness=1, highlightbackground="#999")
        self.size = size
        self.scale = size / 2 * 0.95 / 103.1              # 103.1 = largest projected half-extent at unit scale
        self.eye = 3.5 * STOP
        self.view = {"yaw": 0.5, "pitch": 0.3, "xw": 0.0, "yw": 0.4}
        self.mouse = None
        self.hist = []                                     # (theta x4, colour)
        self.spinning = True
        self.bind("<B1-Motion>", self.rotate)
        self.bind("<ButtonRelease-1>", lambda e: setattr(self, "mouse", None))
        self.corners = [(i, j, k, l) for i in (-LIMIT, LIMIT) for j in (-LIMIT, LIMIT)
                        for k in (-LIMIT, LIMIT) for l in (-LIMIT, LIMIT)]
        self.edges = [(a, b) for a in self.corners for b in self.corners
                      if a < b and sum(u != v for u, v in zip(a, b)) == 1]       # 32 edges

    @staticmethod
    def turn(a, b, ang):
        return a * math.cos(ang) - b * math.sin(ang), a * math.sin(ang) + b * math.cos(ang)

    def proj(self, p):
        px, py, pz, pw = p[0], p[1], p[2], p[3]
        v = self.view
        px, pw = self.turn(px, pw, v["xw"]); py, pw = self.turn(py, pw, v["yw"])     # 4-D rotations
        k = self.eye / (self.eye - pw); px, py, pz = px * k, py * k, pz * k           # far in w = smaller
        px, pz = self.turn(px, pz, v["yaw"]); py, pz = self.turn(py, pz, v["pitch"])  # 3-D view
        return self.size / 2 + self.scale * px, self.size / 2 - self.scale * py

    def rotate(self, ev):
        if self.mouse:
            self.view["yaw"] += (ev.x - self.mouse[0]) * 0.01
            self.view["pitch"] += (ev.y - self.mouse[1]) * 0.01
        self.mouse = (ev.x, ev.y)

    @staticmethod
    def mix(names):
        """average of the units' colours; one unit: its own colour; none yet: grey"""
        if not names:
            return "#444444"
        rgb = [[int(COLORS[n][k:k + 2], 16) for k in (1, 3, 5)] for n in names]
        return "#%02x%02x%02x" % tuple(sum(ch) // len(rgb) for ch in zip(*rgb))

    def record(self, thetas, stepped_names):
        self.hist.append((list(thetas), self.mix(stepped_names)))

    def clear(self):
        self.hist = self.hist[-1:]

    def redraw(self):
        if self.spinning:
            self.view["xw"] += self.SPIN
        self.delete("all")
        for a, b in self.edges:
            self.create_line(*self.proj(a), *self.proj(b), fill="#f99", dash=(2, 3))
        for n, lab in enumerate(UNIT_NAMES):
            e = [STOP if m == n else 0 for m in range(4)]
            self.create_line(*self.proj((0, 0, 0, 0)), *self.proj(e), fill="#999", arrow="last")
            self.create_text(*self.proj([c * 1.12 for c in e]), text=lab, fill="#555", font=("TkDefaultFont", 9))
        if self.hist:
            thin = self.hist[::max(1, len(self.hist) // self.MAX_SEG)] + self.hist[-1:]
            for (p0, _), (p1, col) in zip(thin, thin[1:]):
                self.create_line(*self.proj(p0), *self.proj(p1), fill=col, width=1)
            X, Y = self.proj(self.hist[-1][0])
            self.create_oval(X - 3, Y - 3, X + 3, Y + 3, fill="black")
        self.create_text(6, self.size - 8, anchor="w", font=("TkDefaultFont", 8), fill="#666",
                         text="(TL, TR, BR, BL) inside the ±45° tesseract; colour = unit(s) that stepped last; drag to turn")


class App:
    def __init__(self, root, model):
        self.root, self.m = root, model
        root.title("Homeostat Emulator")
        self.speed = tk.DoubleVar(value=1.0)
        main = ttk.Frame(root, padding=6)
        main.grid(sticky="nsew")
        self.panels = []
        pos = {"TL": (0, 0), "TR": (0, 2), "BL": (1, 0), "BR": (1, 2)}
        for u in self.m.units:
            p = UnitPanel(main, u, self)
            r, c = pos[u.name]
            p.grid(row=r, column=c, padx=4, pady=4, sticky="n")
            self.panels.append(p)
        # timer box (fifth box) in the middle column
        tb = ttk.LabelFrame(main, text="Timer (box 5)", padding=6)
        tb.grid(row=0, column=1, rowspan=2, padx=4, pady=4, sticky="n")
        ttk.Label(tb, text="interval, s").grid(row=0, column=0, sticky="w")
        self.T_var = tk.DoubleVar(value=self.m.timer.period)
        ttk.Scale(tb, from_=1, to=10, variable=self.T_var, length=120, orient="vertical",
                  command=lambda v: self.m.timer.set_period(self.T_var.get(), self.m.t)).grid(row=1, column=0)
        self.T_lbl = ttk.Label(tb, text="3.0 s")
        self.T_lbl.grid(row=2, column=0)
        self.run_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(tb, text="timer on", variable=self.run_var,
                        command=lambda: setattr(self.m.timer, "running", self.run_var.get())).grid(row=3, column=0, pady=4)
        ttk.Button(tb, text="single pulse", command=self.m.pulse).grid(row=4, column=0)
        self.pulse_lamp = tk.Label(tb, text="pulse", bg="#ddd", relief="ridge", width=8)
        self.pulse_lamp.grid(row=5, column=0, pady=6)
        ttk.Separator(tb).grid(row=6, column=0, sticky="ew", pady=4)
        ttk.Label(tb, text="sim speed").grid(row=7, column=0)
        ttk.Scale(tb, from_=0.2, to=5, variable=self.speed, length=100, orient="vertical").grid(row=8, column=0)
        self.pause_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(tb, text="pause", variable=self.pause_var).grid(row=9, column=0)
        ttk.Button(tb, text="centre all", command=self.centre_all).grid(row=10, column=0, pady=(8, 0))
        self.t_lbl = ttk.Label(tb, text="t = 0.0 s")
        self.t_lbl.grid(row=11, column=0, pady=4)
        # strip chart and log
        self.chart = StripChart(main)
        self.chart.grid(row=2, column=0, columnspan=3, pady=4)
        self.log = tk.Text(main, height=6, width=96, font=("TkFixedFont", 8), state="disabled")
        self.log.grid(row=3, column=0, columnspan=3)
        # 4-D view: a square on the right, as tall as the panels, chart and log together
        root.update_idletasks()
        side = min(VIEW_SIZE, max(400, main.winfo_reqheight() - 12))
        vf = ttk.Frame(main)
        vf.grid(row=0, column=3, rowspan=4, padx=(8, 0), pady=4, sticky="n")
        self.view = TesseractView(vf, size=side)
        self.view.pack()
        vb = ttk.Frame(vf)
        vb.pack(anchor="w", pady=(4, 0))
        self.spin_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(vb, text="4-D spin", variable=self.spin_var,
                        command=lambda: setattr(self.view, "spinning", self.spin_var.get())).grid(row=0, column=0)
        ttk.Button(vb, text="clear path", command=self.view.clear).grid(row=0, column=1, padx=8)
        self.n_logged = 0
        self.last_real = time.perf_counter()
        self.accum = 0.0
        self.frame = 0
        self.next_sample = 0.0
        self.n_lamp = 0
        root.after(25, self.loop)

    def centre_all(self):
        for u in self.m.units:
            u.theta = u.omega = 0.0

    def loop(self):
        now = time.perf_counter()
        real_dt = min(now - self.last_real, 0.1)
        self.last_real = now
        self.frame += 1
        if not self.pause_var.get():
            self.accum += real_dt * self.speed.get()
            self.accum = min(self.accum, 0.25)          # never try to catch up more than 0.25 s per frame
            n_before = len(self.m.events)
            pulsed = False
            while self.accum >= DT:
                self.m.step(DT)
                self.accum -= DT
                if self.m.t >= self.next_sample:         # chart sample every 0.1 s of simulated time
                    self.next_sample = self.m.t + 0.1
                    pulsed = pulsed or len(self.m.events) > n_before
                    thetas = [u.theta for u in self.m.units]
                    self.chart.record(self.m.t, thetas, pulsed)
                    self.view.record(thetas, [UNIT_NAMES[i] for i in self.m.last_stepped])
                    pulsed = False; n_before = len(self.m.events)
            if len(self.m.events) > self.n_lamp:
                self.n_lamp = len(self.m.events)
                self.pulse_lamp.config(bg="#fa0")
                self.root.after(150, lambda: self.pulse_lamp.config(bg="#ddd"))
        if self.frame % 2 == 0:
            for p in self.panels:
                p.refresh()
        if self.frame % 4 == 0:
            self.chart.redraw(self.m.t)
        if self.frame % 2 == 1:
            self.view.redraw()
        self.T_lbl.config(text=f"{self.T_var.get():.1f} s")
        self.t_lbl.config(text=f"t = {self.m.t:.1f} s")
        if len(self.m.events) > self.n_logged:
            self.log.config(state="normal")
            for t, msg in self.m.events[self.n_logged:]:
                self.log.insert("end", f"t={t:7.1f} s  {msg}\n")
            self.log.see("end")
            self.log.config(state="disabled")
            self.n_logged = len(self.m.events)
        self.root.after(25, self.loop)


def main():
    root = tk.Tk()
    App(root, Homeostat(seed=1))
    root.mainloop()


if __name__ == "__main__":
    main()
