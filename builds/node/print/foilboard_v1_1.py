"""Foil board for the pot node: a printed plate whose traces are raised ridges, for copper foil.

The S3 SuperMini node (v1.24 wiring) on one printed part. Every trace is a ridge standing up off
the plate; lay copper foil tape along the ridge tops, push the modules' and headers' pins down
through the foil into the pad holes, and the foil is the circuit. Where one trace has to cross
another it rides over a hump, and the lower trace runs through a tunnel in the hump.

    python builds/node/print/foilboard_v1_1.py                   -> foilboard_v1_1.stl
    python builds/node/print/foilboard_v1_1.py --ridge-w 1.2     wider ridges, easier to foil
    python builds/node/print/foilboard_v1_1.py --hole-d 1.05     looser pin holes after a test print

Same arrangement as the 20 x 80 strip: DRV8833 one end, SuperMini the other, power-side pins
facing each other across a channel. Differences from the README wiring, on purpose:

  - SuperMini pin 9 goes to AIN2 and pin 8 to AIN1 (no crossing). So the motor's + tab goes on
    AOUT2 and - on AOUT1, and the node behaves exactly as README-wired.
  - Unused module pins are snipped off: SuperMini TX, RX, 1, 2, 3, 4; DRV8833 BIN1, BIN2,
    BOUT1, BOUT2, AISEN, BISEN. Traces run where they were.

Coordinates: mm, plate top at z = BASE_T, +y towards the SuperMini's far end (its USB end is -y),
DRV8833 VM pin at the origin. Prints flat, no supports (tunnel roofs bridge 2.4 mm).

Claims, not print statements: the build exits non-zero if copper of two nets comes closer than
the clearance anywhere except through a tunnel, a net's ridges are not one connected piece, or
the part is not one closed body that survives the STL write.
"""

import argparse
import datetime
import json
import math
import os
import subprocess
import sys

import build123d as bd
import numpy as np
import trimesh
import shapely
from shapely import voronoi_polygons
from shapely.geometry import LineString, MultiPoint, Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import claims as K  # noqa: E402

VERSION = "1.1"
P = 2.54                     # header pitch
D = 10.16                    # DRV logic row (x = 0) to SuperMini power row (x = D)
O = D + 15.24                # SuperMini other row
RC = 50.0                    # edge header pins
AOUT_X = -12.7               # DRV output row (0.5" from the logic row, as on the 20 x 80 strip)

# ---------------------------------------------------------------- pins that land in the plate
# (x, y, net, label, part)
PINS = []
for i, (lab, net) in enumerate([("5V", "5V"), ("GND", "GND"), ("3V3", "3V3"), ("13", "RING_IN"),
                                ("12", "RING_TX"), ("11", "FLT"), ("10", "WIPER"), ("9", "AIN_9"),
                                ("8", "AIN_8")]):
    PINS.append((D, i * P, net, lab, "U1"))
for i, (lab, net) in [(6, ("5", "RELAY")), (7, ("6", "KNOB")), (8, ("7", "SLP"))]:
    PINS.append((O, i * P, net, lab, "U1"))
for i, (lab, net) in [(0, ("VM", "5V")), (1, ("GND", "GND")), (2, ("FLT", "FLT")), (5, ("SLP", "SLP")),
                      (6, ("AIN2", "AIN_9")), (7, ("AIN1", "AIN_8"))]:
    PINS.append((0.0, i * P, net, lab, "U2"))
PINS += [(AOUT_X, 7 * P, "AIN_8", "AOUT1", "U2"), (AOUT_X, 6 * P, "AIN_9", "AOUT2", "U2")]
# edge connectors, top to bottom. Nets AIN_9 / AIN_8 double as the motor outputs' names here:
# AOUT2 follows AIN2 (pin 9), AOUT1 follows AIN1 (pin 8). They are separate nets, see MOT below.
EDGE = [(35.56, "MOT_P", "M+", "J1"), (33.02, "MOT_M", "M-", "J1"),
        (27.94, "KNOB", "knob wiper", "J2"),
        (22.86, "RELAY", "relay IN", "J3"),
        (17.78, "WIPER", "pot pin 4", "J4"), (15.24, "3V3", "pot pin 2", "J4"), (12.7, "GND", "pot pin 3", "J4"),
        (7.62, "3V3", "knob 3V3", "J5"), (5.08, "GND", "knob GND", "J5"),
        (0.0, "RING_OUT", "ring OUT", "J6"), (-2.54, "RING_IN", "ring IN", "J6"), (-5.08, "GND", "ring GND", "J6"),
        (-10.16, "5V", "relay VCC", "J7"), (-12.7, "GND", "relay GND", "J7")]
PINS = [p if p[3] not in ("AOUT1", "AOUT2") else
        (p[0], p[1], "MOT_M" if p[3] == "AOUT1" else "MOT_P", p[3], p[4]) for p in PINS]
PINS += [(RC, y, net, lab, part) for y, net, lab, part in EDGE]
# One ground net, wired as a star: pot, knob and ring grounds each have their own ridge to the
# SuperMini's GND pin; the driver, relay and supply grounds reach that pin across the channel.
# R1 (220 R, ring TX) and the driver's 10 uF + 100 nF
PASSIVES = [("R1", "220R", (35.5, 0.0), "RING_TX", (43.12, 0.0), "RING_OUT"),
            ("C4", "100nF", (3.0, -4.5), "5V", (6.0, -4.5), "GND"),
            ("C3", "10uF", (3.0, -9.5), "5V", (6.0, -9.5), "GND")]
for p, v, a, na, b, nb in PASSIVES:
    PINS += [(a[0], a[1], na, "", p), (b[0], b[1], nb, "", p)]

# ---------------------------------------------------------------- traces: (net, points, rides_over)
# rides_over: this trace goes up over a hump wherever it crosses another net
# v1.1: runs are spaced 3.5 mm where they can be, so 2 mm ridges keep their width; they close up
# to the 2.54 header pitch only in the last few mm before a header (the ridge necks there).
E = RC - 6.0                 # where runs converge on the edge header pitch (30 deg max)
TRACES = [
    # power across the channel; the SuperMini GND pin and DRV GND are joined here (the star)
    ("5V", [(D, 0), (0, 0)], False),
    ("GND", [(0, P), (D, P)], False),
    ("FLT", [(D, 5 * P), (7.5, 5 * P), (3.2, 2 * P), (0, 2 * P)], False),
    ("AIN_9", [(D, 7 * P), (8.6, 7 * P), (1.6, 6 * P), (0, 6 * P)], False),
    ("AIN_8", [(D, 8 * P), (8.6, 8 * P), (1.6, 7 * P), (0, 7 * P)], False),
    # SLP over the top, down under the driver, into its pin from the inside
    ("SLP", [(O, 8 * P), (O, 24.6), (-5.0, 24.6), (-5.0, 5 * P), (0, 5 * P)], False),
    # motor round the left and along the top to J1
    ("MOT_M", [(AOUT_X, 7 * P), (-15.7, 7 * P), (-15.7, 31.5), (E, 31.5), (E + 4.0, 33.02), (RC, 33.02)], False),
    ("MOT_P", [(AOUT_X, 6 * P), (-19.2, 6 * P), (-19.2, 35.56), (RC, 35.56)], False),
    # out under the SuperMini, through where its snipped pins were, then a staircase to the edge
    ("KNOB", [(O, 7 * P), (28.5, 7 * P), (28.5, 27.94), (RC, 27.94)], False),
    ("RELAY", [(O, 6 * P), (32.0, 6 * P), (32.0, 22.86), (RC, 22.86)], False),
    ("WIPER", [(D, 6 * P), (20.0, 6 * P), (20.0, 5 * P), (35.5, 5 * P), (35.5, 19.5), (E, 19.5),
               (E + 4.0, 17.78), (RC, 17.78)], False),
    ("RING_TX", [(D, 4 * P), (32.0, 4 * P), (32.0, 0.0), (35.5, 0.0)], True),
    ("RING_OUT", [(43.12, 0.0), (RC, 0)], False),
    ("RING_IN", [(D, 3 * P), (28.5, 3 * P), (28.5, -4.5), (E, -4.5), (E + 4.0, -2.54), (RC, -2.54)], True),
    ("3V3", [(D, 2 * P), (39.0, 2 * P), (39.0, 15.24), (RC, 15.24)], False),
    ("3V3", [(39.0, 7.62), (RC, 7.62)], True),   # knob 3V3 hops the pot ground
    ("GND", [(D, P), (42.5, P), (42.5, 12.7), (RC, 12.7)], False),
    ("GND", [(42.5, 5.08), (RC, 5.08)], False),
    ("GND", [(13.0, P), (13.0, -1.5), (25.0, -1.5), (25.0, -7.3), (E, -7.3), (E + 4.0, -5.08),
             (RC, -5.08)], False),                                                    # ring GND
    # relay power: 5 V from the SuperMini's 5V pin, power ground from the driver's GND pin
    ("5V", [(D, 0), (D, -11.5), (E, -11.5), (E + 4.0, -10.16), (RC, -10.16)], False),
    ("GND", [(0, P), (-3.0, P), (-3.0, -14.7), (E, -14.7), (E + 4.0, -12.7), (RC, -12.7)], False),
    # the driver's caps
    ("5V", [(3.0, 0), (3.0, -9.5)], False),
    ("GND", [(6.0, -14.7), (6.0, -4.5)], False),
]

# module footprints (plan), for keeping humps and parts out from under them
U1_BODY = (D - 1.38, -1.1, O + 1.38, 8 * P + 1.1)
U2_BODY = (AOUT_X - 3.85, -3.9, 3.85, 7 * P + 3.9)
SNIPPED = {"U1": ["TX", "RX", "1", "2", "3", "4"], "U2": ["BIN1", "BIN2", "BOUT1", "BOUT2", "AISEN", "BISEN"]}


def git_version():
    try:
        run = lambda *a: subprocess.run(a, cwd=HERE, capture_output=True, text=True).stdout.strip()
        commit = run("git", "rev-parse", "--short", "HEAD")
        when = datetime.datetime.fromisoformat(run("git", "log", "-1", "--format=%cI"))
        dirty = len([l for l in run("git", "status", "--porcelain", "--", ".").splitlines()
                     if not l.endswith((".stl", "claims.json"))])
        return "%s · %s%s" % (commit, when.strftime("%d %b %H:%M"), " +%d uncommitted" % dirty if dirty else "")
    except Exception as e:  # noqa: BLE001
        return "unversioned (%s)" % e


# ---------------------------------------------------------------- plan geometry (shapely)
def segments():
    for net, pts, over in TRACES:
        for a, b in zip(pts, pts[1:]):
            yield net, LineString([a, b]), over


def crossings():
    """(point, upper segment, lower segment) for every place two nets' centrelines cross."""
    segs = list(segments())
    out = []
    for i, (na, la, oa) in enumerate(segs):
        for nb, lb, ob in segs[i + 1:]:
            if na == nb or not la.crosses(lb):
                continue
            if oa == ob:
                raise SystemExit("traces %s and %s cross and neither (or both) rides over" % (na, nb))
            up, lo = ((na, la), (nb, lb)) if oa else ((nb, lb), (na, la))
            out.append((la.intersection(lb), up, lo))
    return out


def humps(a, xs):
    """Group crossings by upper segment into humps: (net, segment, s_from, s_to, [lower segs])."""
    by = {}
    for pt, (un, ul), (ln, ll) in xs:
        by.setdefault((un, ul.wkt), [un, ul, []])[2].append((ul.project(pt), ln, ll))
    out = []
    for un, ul, cs in by.values():
        cs.sort(key=lambda c: c[0])
        half = a.ridge_w / 2 + a.tunnel_clear + a.roof
        group = [cs[0]]
        for c in cs[1:]:
            if c[0] - group[-1][0] < 2 * half + 2 * a.hump_h:       # close enough: one hump
                group.append(c)
            else:
                out.append((un, ul, group[0][0] - half, group[-1][0] + half, group)); group = [c]
        out.append((un, ul, group[0][0] - half, group[-1][0] + half, group))
    return out


def copper_plan(a, hs):
    """Per net: the plan outline of its ridges and pads, minus the stretches a hump replaces.

    Ridges are as wide as they can be, up to ridge_w. Every ridge is at least neck_w; beyond that
    a net only widens into its own half of the gap to its neighbours (a Voronoi cell of the
    centrelines), kept clearance/2 back from the boundary and clear of every other net's
    narrowest copper. So 2.54 pitch pin rows neck down and open runs get the full width.
    """
    cut = {}
    for un, ul, s0, s1, _ in hs:
        r = a.hump_h                                              # 45 deg ramps
        piece = LineString([ul.interpolate(max(0, s0 - r)), ul.interpolate(min(ul.length, s1 + r))])
        cut.setdefault(un, []).append(piece.buffer(a.ridge_w, cap_style=2))
    cuts = {n: unary_union(v) for n, v in cut.items()}
    lines, narrow, wide = {}, {}, {}
    for net, line, _ in segments():
        lines.setdefault(net, []).append(line)
        # round corners (flat caps plus a disc at each end): no square cap pokes past a bend
        narrow.setdefault(net, []).append(line.buffer(a.neck_w / 2, 16))
        wide.setdefault(net, []).append(line.buffer(a.ridge_w / 2, 16))
    for x, y, net, lab, part in PINS:
        narrow.setdefault(net, []).append(Point(x, y).buffer(a.pad_d / 2, 32))
        lines.setdefault(net, []).append(Point(x, y))
    nets = sorted(narrow)
    N = {n: unary_union(narrow[n]) for n in nets}
    W = {n: unary_union(wide[n]) for n in nets}
    seeds = {}
    for n in nets:
        g = unary_union(lines[n])
        if n in cuts:
            N[n], W[n], g = N[n].difference(cuts[n]), W[n].difference(cuts[n]), g.difference(cuts[n])
        pts = []
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "Point":
                pts.append((part.x, part.y))
            else:
                k = max(2, int(part.length / 0.15))
                pts += [part.interpolate(i / k, normalized=True).coords[0] for i in range(k + 1)]
        seeds[n] = pts
    owner, allpts = {}, []
    for n in nets:
        for p in seeds[n]:
            key = (round(p[0], 4), round(p[1], 4))
            if key not in owner:
                owner[key] = n
                allpts.append(key)
    env = unary_union(list(W.values())).envelope.buffer(10)
    polys = voronoi_polygons(MultiPoint(allpts), extend_to=env, ordered=True).geoms
    cells = {n: [] for n in nets}
    for key, c in zip(allpts, polys):
        cells[owner[key]].append(c)
    out = {}
    for n in nets:
        room = shapely.union_all([shapely.make_valid(c) for c in cells[n]], grid_size=1e-4).buffer(-a.clearance / 2 - 0.02)
        others = unary_union([N[m] for m in nets if m != n]).buffer(a.clearance + 0.03, 16)
        extra = W[n].intersection(room).difference(others)
        extra = extra.buffer(-0.3, join_style=2).buffer(0.3, join_style=2).intersection(extra)  # no slivers
        g = unary_union([N[n], extra]).buffer(0).simplify(0.02, preserve_topology=True)
        # drop specks and pinholes under 0.05 mm2: they only make degenerate faces in the STL
        parts = []
        for p in getattr(g, "geoms", [g]):
            if p.area > 0.05:
                parts.append(shapely.Polygon(p.exterior, [h for h in p.interiors if shapely.Polygon(h).area > 0.05]))
        out[n] = unary_union(parts)
    return out


def hump_plan(a, hs):
    """Plan footprint of each hump (for clearance claims), keyed by net."""
    out = {}
    for un, ul, s0, s1, _ in hs:
        r = a.hump_h
        piece = LineString([ul.interpolate(max(0, s0 - r)), ul.interpolate(min(ul.length, s1 + r))])
        out.setdefault(un, []).append(piece.buffer(a.ridge_w / 2, cap_style=2))
    return out


# ---------------------------------------------------------------- solids (build123d)
def poly_solid(geom, z0, h):
    solids = []
    geoms = getattr(geom, "geoms", [geom])
    for g in geoms:
        if g.is_empty or g.area < 1e-4:
            continue
        outer = bd.Polygon(*[(x, y) for x, y in list(g.exterior.coords)[:-1]], align=None)
        f = bd.Face(outer.wire())
        for hole in g.interiors:
            f = f - bd.Face(bd.Polygon(*[(x, y) for x, y in list(hole.coords)[:-1]], align=None).wire())
        solids.append(bd.Pos(0, 0, z0) * bd.extrude(f, amount=h, dir=(0, 0, 1)))
    return solids


def hump_solid(a, ul, s0, s1):
    """A ridge that ramps up 45 deg, runs flat over the crossing(s), and ramps down again."""
    (x0, y0), (x1, y1) = ul.coords
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    r, top = a.hump_h, a.ridge_h + a.hump_h
    # overlap the ridge stubs either side by 0.4 mm and sink 0.05 into the plate, so no face of
    # the hump lies flush with a face of the ridge or plate (flush faces make open edges in the STL)
    s_a, s_b = max(0, s0 - r) - 0.4, min(L, s1 + r) + 0.4
    prof = [(s_a, -0.3), (s_b, -0.3), (s_b, a.ridge_h - 0.2), (s1, top), (s0, top), (s_a, a.ridge_h - 0.2)]
    pl = bd.Plane(origin=(x0, y0, a.base_t), x_dir=(ux, uy, 0), z_dir=(uy, -ux, 0))
    sk = pl * bd.Polygon(*prof, align=None)
    return bd.extrude(sk, amount=a.ridge_w / 2 + 0.03, both=True)


def tunnel_solid(a, ul, t0, t1):
    """Box through the hump between t0 and t1 along it, tall enough to clear a foiled ridge."""
    (x0, y0), (x1, y1) = ul.coords
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    mid = ul.interpolate((t0 + t1) / 2)
    box = bd.Box(t1 - t0, a.ridge_w + 2.0, a.ridge_h + a.tunnel_clear,
                 align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return bd.Pos(mid.x, mid.y, a.base_t - 0.2) * bd.Rot(0, 0, ang) * box


def build(a):
    xs = crossings()
    hs = humps(a, xs)
    plan = copper_plan(a, hs)
    allc = unary_union(list(plan.values()) + [g for v in hump_plan(a, hs).values() for g in v])
    x0, y0, x1, y1 = allc.bounds
    m = a.margin
    plate = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, 0) * bd.Box(
        x1 - x0 + 2 * m, y1 - y0 + 2 * m, a.base_t, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    plate = bd.fillet(plate.edges().filter_by(bd.Axis.Z), radius=3.0)

    parts = [plate]
    for net, g in plan.items():
        parts += poly_solid(g, a.base_t - 0.01, a.ridge_h + 0.01)
    hump_parts = []
    w = a.ridge_w + 2 * a.tunnel_clear
    for un, ul, s0, s1, group in hs:
        h = hump_solid(a, ul, s0, s1)
        # tunnels closer than a printable wall merge into one arch
        spans = []
        for s, ln, ll in group:
            if spans and s - w / 2 - spans[-1][1] < 1.2:
                spans[-1][1] = s + w / 2
            else:
                spans.append([s - w / 2, s + w / 2])
        for t0, t1 in spans:
            h = h - tunnel_solid(a, ul, t0, t1)
        hump_parts.append(h)
    body = bd.Part() + parts + hump_parts
    # pin holes, through
    for x, y, net, lab, part in PINS:
        d = a.lead_d if part in ("R1", "C3", "C4") else a.hole_d
        body -= bd.Pos(x, y, -1) * bd.Cylinder(d / 2, a.base_t + a.ridge_h + 2,
                                                  align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return body, plan, hs, xs, (x0 - m, y0 - m, x1 + m, y1 + m)


# ---------------------------------------------------------------- claims about the plan
def plan_claims(C, a, plan, hs):
    ok = True
    hp = hump_plan(a, hs)
    nets = sorted(plan)
    # ridges (everything but the pads) against every other net's copper
    pads = {n: unary_union([Point(x, y).buffer(a.pad_d / 2, 32) for x, y, nn, _, _ in PINS if nn == n]) for n in nets}
    worst, worst_pad = (99, None), (99, None)
    for na in nets:
        ridge = plan[na].difference(pads[na].buffer(0.05))
        for nb in nets:
            if nb == na:
                continue
            d = ridge.distance(plan[nb])
            if d < worst[0]:
                worst = (d, (na, nb))
            d = pads[na].distance(pads[nb])
            if d < worst_pad[0]:
                worst_pad = (d, (na, nb))
            for g in hp.get(na, []):
                if g.distance(plan[nb]) < a.clearance and not g.intersects(plan[nb]):
                    ok &= C.require("hump of %s clear of %s" % (na, nb), False, "%.2f mm" % g.distance(plan[nb]))
    ok &= C.require("ridges at least %.1f mm from other nets' copper" % a.clearance, worst[0] >= a.clearance,
                    "closest %.2f mm, %s / %s" % (worst[0], *worst[1]), closest_mm=round(worst[0], 3))
    ok &= C.require("neighbouring pads don't touch", worst_pad[0] >= 0.5,
                    "closest %.2f mm (2.54 pitch, %.1f pads), %s / %s" % (worst_pad[0], a.pad_d, *worst_pad[1]),
                    pad_gap_mm=round(worst_pad[0], 3))
    # every net is one piece once its humps are counted
    for net, g in plan.items():
        pieces = unary_union([g] + hp.get(net, []))
        n = len(getattr(pieces, "geoms", [pieces]))
        ok &= C.require("net %s is one connected piece" % net, n == 1, "%d pieces" % n)
    # every pin of a net sits on that net's copper
    for x, y, net, lab, part in PINS:
        ok &= C.require("pin %s %s on %s" % (part, lab, net), plan[net].contains(Point(x, y)), "")
    # no hump under a module (a module's board sits a spacer's height above the ridges)
    for un, ul, s0, s1, _ in hs:
        p = ul.interpolate((s0 + s1) / 2)
        for nm, (bx0, by0, bx1, by1) in (("SuperMini", U1_BODY), ("DRV8833", U2_BODY)):
            under = bx0 - 0.5 < p.x < bx1 + 0.5 and by0 - 0.5 < p.y < by1 + 0.5
            ok &= C.require("hump on %s not under the %s" % (un, nm), not under, "at %.1f, %.1f" % (p.x, p.y))
    C.note("crossings", "%d crossings on %d humps" % (sum(len(h[4]) for h in hs), len(hs)),
           humps=[{"net": h[0], "over": [c[1] for c in h[4]]} for h in hs])
    C.note("snip these pins first", "", **SNIPPED)
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-t", type=float, default=5.0, help="plate thickness")
    p.add_argument("--ridge-w", type=float, default=2.0, help="ridge (trace) width where there is room")
    p.add_argument("--neck-w", type=float, default=1.2, help="narrowest ridge, between 2.54 pitch pins")
    p.add_argument("--ridge-h", type=float, default=2.5, help="ridge height above the plate")
    p.add_argument("--pad-d", type=float, default=1.8, help="pad diameter round each pin")
    p.add_argument("--hole-d", type=float, default=0.95, help="header pin hole (0.64 mm square pins, foil on top)")
    p.add_argument("--lead-d", type=float, default=0.8, help="resistor / capacitor lead hole")
    p.add_argument("--hump-h", type=float, default=2.5, help="how far a crossing trace rises over the ridge")
    p.add_argument("--tunnel-clear", type=float, default=0.8, help="air round the lower ridge in a tunnel")
    p.add_argument("--roof", type=float, default=0.6, help="flat top beyond the tunnel, each side")
    p.add_argument("--clearance", type=float, default=1.0, help="claim: copper of two nets at least this apart")
    p.add_argument("--margin", type=float, default=2.5)
    p.add_argument("--plate", default="220x220x250")
    p.add_argument("--out", default=os.path.join(HERE, "foilboard_v%s.stl" % VERSION.replace(".", "_")))
    a = p.parse_args()

    ver = "foilboard v%s %s" % (VERSION, git_version())
    C = K.Claims(ver)
    C.note("parameters", "", **{k: v for k, v in vars(a).items() if k != "out"})

    part, plan, hs, xs, box = build(a)
    ok = plan_claims(C, a, plan, hs)
    bd.export_stl(part, a.out, tolerance=0.01, angular_tolerance=0.1)
    with open(a.out, "r+b") as f:
        f.write(ver.encode("utf-8")[:80].ljust(80, b" "))

    mesh = trimesh.load(a.out, file_type="stl", process=True)
    ok &= K.closed_volume(C, mesh, "board")
    ok &= K.single_body(C, mesh, "board", floor=50.0)
    ok &= K.survives_the_file(C, mesh, "board")
    ok &= K.fits_plate(C, mesh, a.plate, "board")
    lo, hi = mesh.bounds
    ok &= C.require("sits flat on the bed", abs(lo[2]) < 1e-6, "lowest z = %.4f" % lo[2])
    C.note("size", "%.1f x %.1f mm, %.1f mm tall at the humps" % tuple(hi - lo),
           size_mm=[round(float(v), 1) for v in hi - lo])
    C.note("weight", "%.1f cm3, ~%.1f g in PETG" % (mesh.volume / 1000, mesh.volume / 1000 * 1.27))

    # the plan, for the preview page
    with open(os.path.splitext(a.out)[0] + ".plan.json", "w") as f:
        json.dump({"box": box, "pins": PINS, "traces": TRACES, "passives": PASSIVES,
                   "humps": [{"net": un, "line": list(ul.coords), "s0": s0, "s1": s1,
                              "under": [{"net": c[1], "at": list(ul.interpolate(c[0]).coords)[0]} for c in g]}
                             for un, ul, s0, s1, g in hs],
                   "ridge_w": a.ridge_w, "pad_d": a.pad_d, "snipped": SNIPPED,
                   "base_t": a.base_t, "ridge_h": a.ridge_h,
                   "copper": {n: {"outer": [[[round(x, 2), round(y, 2)] for x, y in q.exterior.coords]
                                            for q in getattr(g, "geoms", [g])],
                                  "holes": [[[round(x, 2), round(y, 2)] for x, y in h.coords]
                                            for q in getattr(g, "geoms", [g]) for h in q.interiors]}
                              for n, g in plan.items()},
                   "bodies": {"U1": U1_BODY, "U2": U2_BODY}}, f)
    passed = C.report(os.path.splitext(a.out)[0] + ".claims.json")
    print("wrote", a.out)
    if not (passed and ok):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
