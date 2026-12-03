"""Minimal Homeostat with a GUI and a 4-D view.
Physics per unit (Ashby's operating point): a pivoted magnet with inertia 1 and heavy viscous damping (water
trough), torque = GAIN * cos(theta) * (sum of coil currents), each coil current = coupling * source output,
output current g(theta) = I_MAX * tanh(theta / SAT), nearly linear across the trough and compressing only near
its ends; stops at +/-50 deg; relay F closes when |output| exceeds g(45 deg).
The 4-D view: the four deflections (TL, TR, BR, BL) are one point
in four dimensions, drawn inside the tesseract of the +/-45 degree limits. The tesseract and the
path rotate slowly in 4-D; the 4-D depth is shown by perspective (cube within a cube).
Four units, all-to-all coupled, 25-position uniselectors of preset random couplings, a relay limit,
and a shared timer. Drag a needle to push a magnet;
the slider sets the timer interval; the scale under each dial sets its self-feedback D (Ashby's coil D: negative = self-correcting, positive = self-aggravating).
The four units are laid out two by two: 0 top left, 1 top right, 2 bottom right, 3 bottom left."""
import math, random, tkinter as tk

N, POS, LIMIT, STOP, DT = 4, 25, 45.0, 50.0, 0.01
GAIN, DAMP, SAT, I_MAX = 4.0, 4.0, 80.0, 80.0                  # torque gain, damping, valve saturation angle and current
# ---- preset (found by search_spiral.py for this model: 12 s along the edges, then 5 turns of a deep spiral) ----
#SEED = 104283; D = [0.1, 0.0, -0.9, -0.5]; x0 = [-43.0, -6.0, 28.0, -17.0]; PERIOD = 1.5
# other good ones ("last step" = end of the periphery phase):
#   SEED = 489235; D = [-0.3, -0.5, 0.4, -0.7];  x0 = [-47.0, -47.0, 31.0, -35.0]; PERIOD = 2.5   18 s, 97% on the periphery
#   SEED = 186963; D = [-0.2, -0.9, 0.1, -0.5];  x0 = [28.0, 28.0, 3.0, 33.0];     PERIOD = 2.0   22 s, most conical
#   SEED = 476128; D = [-0.7, -0.8, 0.0, -0.3];  x0 = [-49.0, 46.0, 22.0, 24.0];   PERIOD = 3.0    9 s, 8.3 turns over 50 s
#   SEED = 634613; D = [-0.3, -0.9, -0.9, -0.7]; x0 = [-45.0, 10.0, -8.0, 22.0];   PERIOD = 3.0    9 s, deepest
SEED = 435017; D = [-0.8, -0.8, -0.5, -0.3]; x0 = [-5.0, 10.0, -17.0, 49.0];   PERIOD = 2.0   #10 s
rng = random.Random(SEED)
schedule = [[[rng.choice([-1, 1]) * rng.uniform(0.1, 1.0) if j != i else 0.0 for j in range(N)]
             for _ in range(POS)] for i in range(N)]      # coupling into i from j at position q (fixed)
q, x, v, held = [0] * N, list(x0), [0.0] * N, [False] * N    # positions, deflections, velocities, hand on magnet
t, next_pulse, events, last_col = 0.0, PERIOD, [], "#444444"  # last_col: colour of the unit(s) whose step set the couplings
NAMES = ["TL", "TR", "BR", "BL"]
FULL = ["top left", "top right", "bottom right", "bottom left"]
COLORS = ["#d62728", "#1f77b4", "#9467bd", "#2ca02c"]       # TL red, TR blue, BR purple, BL green
COL, ROW = [0, 1, 1, 0], [0, 0, 1, 1]                      # grid cell of each unit (clockwise from top left)

root = tk.Tk(); root.title("Minimal Homeostat"); root.configure(bg="white")
BOX, INK, DIM = "#1c1c1c", "white", "#9a9a9a"                 # the units: black boxes, light lettering
left = tk.Frame(root, bg="white"); left.grid(row=0, column=0, sticky="n")   # landscape: units left, 4-D view right
period = tk.DoubleVar(value=PERIOD)
trow = tk.Frame(left, bg="white", height=52); trow.pack(fill="x"); trow.pack_propagate(False)
tk.Label(trow, text="Timer interval", bg="white", fg="black").place(x=8, y=23)
tscale = tk.Scale(trow, from_=1, to=10, resolution=0.5, orient="horizontal", variable=period, length=300,
                  showvalue=False, bg="white", highlightthickness=0, troughcolor="#ddd")
tscale.place(x=104, y=22)
tval = tk.Label(trow, text="", bg="white", fg="black", font=("TkDefaultFont", 9)); tval.place(x=104, y=2)
W, H, R, G = 270, 252, 60, 3                                # one cell per unit: dial, labels, D slider; G = gutter
cv = tk.Canvas(left, width=2 * W, height=2 * H, bg="white", highlightthickness=0); cv.pack()
CX = [W // 2 + W * COL[i] for i in range(N)]
CY = [85 + H * ROW[i] for i in range(N)]
dvars = [tk.DoubleVar(value=D[i]) for i in range(N)]
for i in range(N):   # black box, dial, limit marks, name, D slider
    cv.create_rectangle(W * COL[i] + G, H * ROW[i] + G, W * COL[i] + W - G, H * ROW[i] + H - G, fill=BOX, outline=BOX)
    cv.create_text(W * COL[i] + 12, H * ROW[i] + 12, text=NAMES[i], anchor="nw", fill=COLORS[i], font=("TkDefaultFont", 15, "bold"))
    cv.create_text(W * COL[i] + 13, H * ROW[i] + 36, text=FULL[i], anchor="nw", fill=DIM, font=("TkDefaultFont", 8))
    cv.create_arc(CX[i] - R, CY[i] - R, CX[i] + R, CY[i] + R, start=90 - STOP, extent=2 * STOP, style="arc", width=2, outline=INK)
    for a in (-LIMIT, LIMIT):
        cv.create_line(CX[i] + (R - 8) * math.sin(math.radians(a)), CY[i] - (R - 8) * math.cos(math.radians(a)),
                       CX[i] + R * math.sin(math.radians(a)), CY[i] - R * math.cos(math.radians(a)), fill="#ff5555", width=2)
    s = tk.Scale(cv, from_=-1, to=1, resolution=0.1, orient="horizontal", label="coil D: self-feedback",
                 tickinterval=0.5, showvalue=False, variable=dvars[i], length=220, sliderlength=18,
                 command=lambda v, i=i: D.__setitem__(i, float(v)), bg=BOX, fg=INK, troughcolor="#555", highlightthickness=0)
    cv.create_window(CX[i], H * ROW[i] + H - 56, window=s)
    cv.create_text(CX[i] - 110, H * ROW[i] + H - 15, text="\u2190 self-correcting", anchor="w", fill="#6fd66f", font=("TkDefaultFont", 8))
    cv.create_text(CX[i] + 110, H * ROW[i] + H - 15, text="self-aggravating \u2192", anchor="e", fill="#ff7b7b", font=("TkDefaultFont", 8))
needles = [cv.create_line(CX[i], CY[i], CX[i], CY[i] - R, width=4, fill=COLORS[i]) for i in range(N)]
labels = [cv.create_text(CX[i], CY[i] + 22, text="", fill=INK) for i in range(N)]
log = tk.Label(left, text="", anchor="w", justify="left", font=("TkFixedFont", 9), height=4, bg="white", fg="black"); log.pack(fill="x")
root.update_idletasks()
CW, CH, SC, EYE = 620, left.winfo_reqheight() + 8, 2.1, 3.5 * STOP   # 4-D view, as tall as the left column
plot = tk.Canvas(root, width=CW, height=CH, bg="white", highlightthickness=0); plot.grid(row=0, column=1, sticky="ns", padx=(4, 0))
plot.create_text(4, CH - 7, anchor="w", font=("TkDefaultFont", 8), fill="#666",
                 text="(TL, TR, BR, BL) in 4-D inside the \u00b145\u00b0 tesseract; colour = unit(s) that stepped last; drag to turn")
hist, view = [], {"yaw": 0.5, "pitch": 0.3, "xw": 0.0, "yw": 0.4, "mouse": None}
SPIN = 0.003                                                 # radians per frame of 4-D rotation in the TL-BL plane


def turn(a, b, ang):                 # rotate the pair (a, b) by ang
    return a * math.cos(ang) - b * math.sin(ang), a * math.sin(ang) + b * math.cos(ang)


def proj(p):                         # 4-D rotation -> perspective to 3-D -> yaw/pitch -> screen
    px, py, pz, pw = p[:4]
    px, pw = turn(px, pw, view["xw"]); py, pw = turn(py, pw, view["yw"])          # two 4-D rotations
    k = EYE / (EYE - pw); px, py, pz = px * k, py * k, pz * k                      # perspective: far in w = smaller
    px, pz = turn(px, pz, view["yaw"]); py, pz = turn(py, pz, view["pitch"])      # 3-D view
    return CW / 2 + SC * px, CH / 2 - SC * py


def rotate(ev):
    if view["mouse"]:
        view["yaw"] += (ev.x - view["mouse"][0]) * 0.01; view["pitch"] += (ev.y - view["mouse"][1]) * 0.01
    view["mouse"] = (ev.x, ev.y)
plot.bind("<B1-Motion>", rotate); plot.bind("<ButtonRelease-1>", lambda e: view.update(mouse=None))


def out(th):                         # output current of a unit at deflection th (valve characteristic)
    return I_MAX * math.tanh(th / SAT)


def drag(ev, down):                  # the operator's hand on the nearest magnet
    i = min(range(N), key=lambda k: math.hypot(ev.x - CX[k], ev.y - CY[k]))
    x[i] = max(-STOP, min(STOP, math.degrees(math.atan2(ev.x - CX[i], CY[i] - ev.y)))); v[i] = 0.0; held[i] = down
cv.bind("<Button-1>", lambda e: drag(e, True)); cv.bind("<B1-Motion>", lambda e: drag(e, True))
cv.bind("<ButtonRelease-1>", lambda e: drag(e, False))


def mix(cols):                       # average of the units' colours (one unit: its own colour)
    rgb = [[int(c[k:k + 2], 16) for k in (1, 3, 5)] for c in cols]
    return "#%02x%02x%02x" % tuple(sum(ch) // len(rgb) for ch in zip(*rgb))


def loop():
    global t, next_pulse, last_col
    def accel(th, om):               # the four angular accelerations
        g = [out(th[j]) for j in range(N)]
        return [GAIN * math.cos(math.radians(th[i])) * (sum(schedule[i][q[i]][j] * g[j] for j in range(N)) + D[i] * g[i])
                - DAMP * om[i] for i in range(N)]
    for _ in range(3):                                                   # 30 ms of model time per frame, RK4
        a1 = accel(x, v)
        x1 = [x[i] + 0.5 * DT * v[i] for i in range(N)]; v1 = [v[i] + 0.5 * DT * a1[i] for i in range(N)]; a2 = accel(x1, v1)
        x2 = [x[i] + 0.5 * DT * v1[i] for i in range(N)]; v2 = [v[i] + 0.5 * DT * a2[i] for i in range(N)]; a3 = accel(x2, v2)
        x3 = [x[i] + DT * v2[i] for i in range(N)]; v3 = [v[i] + DT * a3[i] for i in range(N)]; a4 = accel(x3, v3)
        for i in range(N):
            if held[i]:
                v[i] = 0.0; continue
            x[i] += DT / 6 * (v[i] + 2 * v1[i] + 2 * v2[i] + v3[i])
            v[i] += DT / 6 * (a1[i] + 2 * a2[i] + 2 * a3[i] + a4[i])
            if abs(x[i]) > STOP: x[i] = max(-STOP, min(STOP, x[i])); v[i] = 0.0
        t += DT
        if t >= next_pulse - 1e-9:                                       # timer pulse: relay F closed -> step
            next_pulse = t + period.get()
            F = [abs(out(x[i])) > out(LIMIT) for i in range(N)]            # relay F: output current beyond the limit
            stepped = [NAMES[i] for i in range(N) if F[i]]
            for i in range(N):
                if F[i]:
                    q[i] = (q[i] + 1) % POS
            if stepped:
                last_col = mix([COLORS[i] for i in range(N) if F[i]])          # several at once: their mixture
            events.append(f"t={t:6.1f}  pulse  " + (f"stepped {stepped}" if stepped else "all within limits"))
    hist.append(list(x) + [last_col])                                    # one sample per frame, kept for good, tagged by colour
    view["xw"] += SPIN                                                   # slow 4-D spin
    plot.delete("frame")
    corners = [(i, j, k, l) for i in (-LIMIT, LIMIT) for j in (-LIMIT, LIMIT) for k in (-LIMIT, LIMIT) for l in (-LIMIT, LIMIT)]
    for a in corners:                                                                         # the tesseract: 32 edges
        for b in corners:
            if a < b and sum(u != v for u, v in zip(a, b)) == 1:
                plot.create_line(*proj(a), *proj(b), fill="#f99", dash=(2, 3), tags="frame")
    for n, lab in enumerate(NAMES):                                                           # the four axes
        e = [STOP if m == n else 0 for m in range(N)]
        plot.create_line(*proj((0, 0, 0, 0)), *proj(e), fill="#999", arrow="last", tags="frame")
        plot.create_text(*proj([v * 1.12 for v in e]), text=lab, fill="#555", tags="frame")
    thin = hist[::max(1, len(hist) // 800)] + hist[-1:]                   # at most ~800 segments per frame
    for p0, p1 in zip(thin, thin[1:]):
        plot.create_line(*proj(p0), *proj(p1), fill=p1[4], width=1, tags="frame")
    X, Y = proj(hist[-1]); plot.create_oval(X - 3, Y - 3, X + 3, Y + 3, fill="black", tags="frame")
    for i in range(N):
        a = math.radians(x[i])
        cv.coords(needles[i], CX[i], CY[i], CX[i] + (R - 10) * math.sin(a), CY[i] - (R - 10) * math.cos(a))
        cv.itemconfig(labels[i], text=f"{x[i]:+5.1f}°  pos {q[i] + 1}  D {D[i]:+.1f}" + ("  F" if abs(x[i]) > LIMIT else ""),
                      fill="#ff5555" if abs(x[i]) > LIMIT else INK)
    log.config(text="\n".join(events[-4:]))
    kx = tscale.coords()[0]; tval.place(x=104 + kx - 12); tval.config(text=f"{period.get():.1f} s")
    root.after(30, loop)


loop(); root.mainloop()