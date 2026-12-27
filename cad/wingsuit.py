"""Wingsuit prototype, 0.61 m figure. Parametric CAD in CadQuery.

Axes (mm): x = out along the left wing, y = aft (toward the feet), z = up
(the back of the figure). The fans hang on the -z side. The right wing is a mirror.
Five blades per wing fan out from the shoulder. Each turns about its own nose line.

  .venv/bin/python cad/wingsuit.py            build STEP files, mesh and mass report
  .venv/bin/python cad/wingsuit.py check A    clash check with the blades opened A degrees
"""
import json, math, sys
from pathlib import Path
import cadquery as cq

V = cq.Vector
ROOT = 52.0                                   # x of the root rib
PITCH = 34.0                                  # blade spacing at the root
ANG = [9, 17, 25, 34, 44]                     # sweep of each blade, degrees
LEN = [700, 665, 600, 515, 425]               # length of each blade
LAP = 25.0                                    # overlap onto the next blade
SKIN, NOSE, LIFT = 0.40, 3.0, 2.2             # sheet thickness, nose radius, rise to clear the next nose
OPEN = 30.0                                   # blade travel, degrees (0 = closed)
RIBS = {52: 5, 190: 5, 330: 5, 460: 4, 600: 2}   # rib x: number of blades hinged on it
FANS = [(362, 428), (242, 300), (368, 429), (243, 300), (146,)]   # x of the fans on each blade, as close to the body as the ribs and jets allow
BODY_Y, BODY_Z = -55.0, -96.0                 # the figure: shoulder line and depth of its centre line. Forward and low balances batteries inside the chest
SHIN = 35.0                                  # longer lower legs, so the foot nozzles have more leverage
BOOT = (32.0, 487.0+SHIN+BODY_Y, BODY_Z, 30.0)             # foot nozzles: x, y, z of the swivel, and travel either way in degrees
FAN_D, FAN_L, FAN_Z, FAN_G, FAN_T = 50.0, 44.0, -31.5, 75.0, 0.625   # size, place, grams, kgf. Weight and thrust are estimates
K = FAN_D/40                                  # fan parts are drawn for 40 mm and scaled
SPAR_OD, SPAR_ID, SPAR_Z, AHEAD = 10.0, 8.0, -16.0, (9.0, 7.0)
SPARS = [(1, 632), (3, 472)]                  # runs just ahead of this blade's nose line, out to x
ARM = 30.0
WAKE = 0.9                                    # foot nozzle thrust, reduced by the legs in front of the inlets
SIGMA = 1.2                                   # duct outlet area over fan area, from the widening outlet
VOLTS = 22.2                                  # six-cell battery
PACK = (88.0, 47.0, 34.0, 300.0)              # one 6-cell 1800 mAh battery: long, wide, deep, grams. From shop listings
PACK_WH, USABLE = 40.0, .8                    # each, and the share that can be drawn at this power
BATS = [(m*24.0, 38.0, 0) for m in (1, -1)]+[(m*17.6, 129.0, 90) for m in (1, -1)]   # x, distance below the shoulder line, turned: two side by side in the chest, two on edge below
CHUTE = (-63.0, -33.0, 29.0, 112.0, 320.0)    # parachute pod across the shoulders: y, z, radius, length, grams with its own battery and trigger
LEG_Y, LEG_L, LEG_R, SPLAY, TUCK = 395.0+SHIN, 280.0, 25.0, 45.0, 13.0   # landing legs: hinge below the shoulder line, length, distance off the shins, spread when open, angle left when folded to clear the hips
SERVO = (12.0, 23.0, 22.0)                    # blade servo, one for each blade
STAND = 22.0                                   # wings stand this far off the back plate, for balance
DROOP, HX, HZ = 5.0, 40.0, -16.0              # wings slope down this many degrees, about this point
RHO = dict(al=2.70e-3, cf=1.55e-3, pla=1.10e-3, pet=1.38e-3)   # g/mm3
OUT = Path(__file__).parent / "out"

tan = lambda r: math.tan(math.radians(ANG[r]))
hy = lambda r, x: r*PITCH + (x-ROOT)*tan(r)                       # nose line
axis = lambda r: V(math.cos(math.radians(ANG[r])), math.sin(math.radians(ANG[r])), 0)
TRIM = {(1, 0): 7.5, (3, 0): 10.0}              # shorter duct outlets where the next blade is closest
FWD = (12, 6, 10, 5, 0)                       # fans moved forward so they clear the next blade when they swing
fan_y = lambda r: 2+FAN_D/2*tan(r)-FWD[r]                              # nose line to fan inlet
gap = lambda r, x: hy(r+1, x)-hy(r, x) if r < 4 else 50+(x-ROOT)*.24   # nose to next nose
sparl = lambda k, x: hy(SPARS[k][0], x)-AHEAD[k]

def box(x0, x1, y0, y1, z0, z1): return cq.Workplane().box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, y0, z0)).val()
def cyl(p, d, l, r): return cq.Solid.makeCylinder(r, l, V(*p), V(*d) if isinstance(d, tuple) else d)
def cone(p, d, l, a, b): return cq.Solid.makeCone(a, b, l, V(*p), V(*d))
def ball(x, y, z, r): return cq.Solid.makeSphere(r, V(x, y, z), angleDegrees1=-90)
def turn(s, r, deg):
    o = V(ROOT, r*PITCH, 0); return s.rotate(o, o+axis(r), deg)

def droop(s): return s.rotate(V(HX, 0, HZ), V(HX, 1, HZ), DROOP)   # wing frame -> body frame

def loft(r, f, x0, x1):
    w = [cq.Wire.makePolygon([V(x, hy(r, x)+a, b) for a, b in f(x)], close=True) for x in [x0+(x1-x0)*i/7 for i in range(8)]]   # short sections keep the slight twist accurate
    return cq.Solid.makeLoft(w, True)

def outline(r):
    """Plan shape: straight nose, trailing edge along the next blade, raked blade tip."""
    a = axis(r); xe = ROOT+LEN[r]*a.x; x0 = ROOT+2
    xt = ROOT+(LEN[r]*.76)*a.x
    tr = lambda x: hy(r, x)+gap(r, x)+LAP
    p0, p1 = V(xe, hy(r, xe)-4, -20), V(xt, tr(xt), -20)
    m = (tr(xt)-tr(xt-10))/10
    c0 = p0+(p1-p0)*.45+V(9, 9, 0); c1 = p1+V(1, m, 0).normalized()*(LEN[r]*.07)
    e = [cq.Edge.makeLine(V(x0, hy(r, x0)-4, -20), p0), cq.Edge.makeBezier([p0, c0, c1, p1]),
         cq.Edge.makeLine(p1, V(x0, tr(x0), -20)), cq.Edge.makeLine(V(x0, tr(x0), -20), V(x0, hy(r, x0)-4, -20))]
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(e), [], V(0, 0, 60))

def blade(r):
    """One folded sheet blade: rolled nose, upper skin, short lower skin, stiffening fold."""
    x0, x1 = ROOT, ROOT+LEN[r]*axis(r).x+60; t = SKIN
    c = lambda x: gap(r, x)+LAP
    z = lambda x, y: NOSE+LIFT*y/gap(r, x)
    top = loft(r, lambda x: [(0, NOSE), (c(x), z(x, c(x))), (c(x), z(x, c(x))-t), (0, NOSE-t)], x0, x1)
    b = lambda x: .34*gap(r, x)
    bot = loft(r, lambda x: [(0, -NOSE), (b(x), z(x, b(x))-2*t), (b(x), z(x, b(x))-t), (0, -NOSE+t)], x0, x1)
    q = lambda x: .68*gap(r, x)
    fold = loft(r, lambda x: [(q(x), z(x, q(x))-t/2), (q(x)+.4, z(x, q(x))-t/2), (q(x)+.4, z(x, q(x))-4), (q(x), z(x, q(x))-4)], x0, x1)
    nose = cyl((ROOT, r*PITCH, 0), axis(r), LEN[r]+40, NOSE).cut(cyl((ROOT-1, r*PITCH-tan(r), 0), axis(r), LEN[r]+50, NOSE-t))
    assert min(q.Volume() for q in (nose, top, bot, fold)) > 1, "a sheet came out empty"
    s = nose.fuse(top, bot, fold).intersect(outline(r))
    for x, n in RIBS.items():                 # slot in the nose for each rib's hinge lug
        if r < n and x > ROOT: s = s.cut(box(x-2, x+2, hy(r, x)-8, hy(r, x)+11, -9, 9))
    return s

def duct(x, y, z, L=FAN_L):
    """Stand-in for a bought fan in a printed duct: rounded inlet, widening outlet."""
    a = (0, 1, 0); L = L/K
    ring = [(21.6, 0), (20.3, 1.2), (19.4, 3.5), (19.0, 7), (19.0, 25), (20.6, L), (21.1, L), (22.0, 24), (22.2, 8), (22.1, 2), (21.9, .5)]
    s = cq.Workplane("XY").polyline(ring).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()
    s = s.fuse(cyl((0, 10, 0), a, 14, 8), ball(0, 10, 0, 8), cone((0, 24, 0), a, L-25, 8, 1))
    for i in range(8):
        s = s.fuse(box(-.6, .6, 11, 18, 7, 19.2).rotate(V(0, 0, 0), V(0, 1, 0), i*45))
    return s.scale(K).translate(V(x, y, z))

def fan(r, k):
    """Wing fan: the duct on a streamlined mount."""
    x = FANS[r][k]; y = hy(r, x)+fan_y(r); z = FAN_Z; L = FAN_L-TRIM.get((r, k), 0); s = duct(x, y, z, L); b = z+20.5*K
    m = cq.Workplane().polyline([(0, 5), (5, 14), (5, 24*K), (0, L-10), (-5, 24*K), (-5, 14)]).close().extrude(-1.6-b).val()
    return s.fuse(m.translate(V(x, y, b)))

# Imagined engine, not part of the weighed aircraft: a slot jet under each blade, just ahead of the next blade's nose, in place of the fans.
# A thin flat duct split by the ribs into segments and by thin walls into cells, fed with hot gas through the hollow rolled nose, so nothing
# crosses the hinge and the blades still close flat. Exit narrows from the inside height to the exit height.
SLOT_H, SLOT_E, SLOT_C, SLOT_P, SLOT_T, SLOT_TOP, SLOT_AFT, SLOT_RIB, SLOT_X0 = 5.6, 3.0, 26.0, 10.0, .25, -3.4, 8.0, 9.0, 75.0   # inside height, exit, chord, cell pitch, wall, top z, exit ahead of next nose, rib clearance, start x
RHO["ti"] = 4.43e-3

def slot_spans(r):
    """x ranges of one blade's slot segments: between the ribs, out to 70% of the blade."""
    xe = ROOT+.7*LEN[r]*axis(r).x; out = []; a = SLOT_X0
    for x in sorted(RIBS)[1:]+[1e9]:
        b = min(x-SLOT_RIB, xe)
        if b-a > 30: out.append((a, b))
        a = x+SLOT_RIB
        if a >= xe: break
    return out

def slot_exit(r, x):
    """Exit line of the slot under blade r at x: y, and the bottom and top of the opening."""
    t, n = SLOT_T, 6.0; zt = SLOT_TOP; zb = zt-SLOT_H
    lo = zb+t+(zt-t-SLOT_E-zb-t)*n/(n+1)   # the inner converging line where it meets the outer exit
    return hy(r, x)+gap(r, x)-SLOT_AFT, lo, zt-t

def slot(r, x0, x1):
    """One segment: a hollow converging flat duct, its cells, and a feed tube from the nose."""
    t, n, C = SLOT_T, 6.0, SLOT_C; zt = SLOT_TOP; zb = zt-SLOT_H; e = lambda x: gap(r, x)-SLOT_AFT
    out = loft(r, lambda x: [(e(x)-C, zt), (e(x), zt), (e(x), zt-SLOT_E-.8), (e(x)-n, zb), (e(x)-C, zb)], x0, x1)
    inn = loft(r, lambda x: [(e(x)-C+t, zt-t), (e(x)+1, zt-t), (e(x)+1, zt-t-SLOT_E), (e(x)-n, zb+t), (e(x)-C+t, zb+t)], x0+t, x1-t)
    s = out.cut(inn); k = max(1, round((x1-x0)/SLOT_P))
    for i in range(1, k):                     # cell walls along the flow
        xw = x0+(x1-x0)*i/k; s = s.fuse(out.intersect(box(xw-t/2, xw+t/2, -100, 2000, zb-1, zt+1)))
    xm = (x0+x1)/2; y0 = hy(r, xm); l = e(xm)-C+1
    feed = cyl((xm, y0, zt-1.4), (0, 1, 0), l, 1.5).cut(cyl((xm, y0-1, zt-1.4), (0, 1, 0), l+1, 1.1))
    return s.fuse(feed)

def boot(m, deg=0.):
    """Foot nozzle: a duct with two pivot pins, swivelling about the x axis."""
    x, y, z, _ = BOOT; x *= m
    s = duct(x, y-FAN_L/2, z).fuse(cyl((x+21.4*K, y, z), (1, 0, 0), 2.6+K, 1.5), cyl((x-21.4*K-2.6-K, y, z), (1, 0, 0), 2.6+K, 1.5))
    return s.rotate(V(0, y, z), V(1, y, z), deg)

def yoke():
    """Ankle yoke: a cross bar and three arms that carry both nozzles."""
    x, y, z, _ = BOOT; e = 22.2*K+2; s = box(-x-e-2.3, x+e+2.3, y-42, y-39, z-7, z+7)
    for a, b in ((-1.6, 1.6), (x+e, x+e+2.3), (-x-e-2.3, -x-e)): s = s.fuse(box(a, b, y-41, y+4, z-4, z+4))
    for m in (1, -1): s = s.cut(cyl((m*x-35, y, z), (1, 0, 0), 70, 1.6))
    return s

def rib(x):
    n = RIBS[x]; ks = [k for k in (0, 1) if x < SPARS[k][1]]; ys = [hy(r, x) for r in range(n)]
    y0, y1 = ys[0], max(ys[-1], sparl(ks[-1], x)+9)
    lo = sparl(ks[0], x)-10, sparl(ks[-1], x)+10
    pts = [(y0-6, -5), (y1+6, -5), (y1+6, -9), (lo[1], -24), (lo[0], -24), (y0-6, -9)]
    s = cq.Workplane("YZ").polyline(pts).close().extrude(1, both=True).val().translate(V(x, 0, 0))
    for y in ys: s = s.fuse(box(x-1, x+1, y-3, y+3, -6, 2.7))
    for y, r in zip(ys, range(n)): s = s.cut(cyl((x-3, y-3*tan(r), 0), axis(r), 8, 1.55))
    for k in ks: d = axis(SPARS[k][0]); s = s.cut(cyl((x-4, sparl(k, x-4), SPAR_Z), d, 12, SPAR_OD/2+.05))
    y = lo[0]+24
    while y < lo[1]-24:                       # lightening holes
        s = s.cut(cyl((x-3, y, -14.5), (1, 0, 0), 6, 5.5)); y += 15
    return s

def pin(x, r): return cyl((x-5, hy(r, x-5), 0), axis(r), 10/axis(r).x, 1.5)

def spar(k):
    r, x1 = SPARS[k]; d = axis(r); p = (12, sparl(k, 12), SPAR_Z); l = (x1-12)/d.x
    return cyl(p, d, l, SPAR_OD/2).cut(cyl(p, d, l, SPAR_ID/2))

def fairing(k):
    """Teardrop covers for the round spar, left off where a fan sits close behind it."""
    r, x1 = SPARS[k]; stops = sorted([(x-3, x+3) for x in RIBS] + [(x-25*K, x+25*K) for x in FANS[r]] + [(x-22*K, x+22*K) for x in FANS[r-1]]); out = []; x = 70.0
    prof = lambda t: [(-7.6+t, 0), (-6+t*.6, 4.4-t), (-2, 6.5-t), (4, 6.2-t), (12, 4.2-t), (25-t*4, .3), (25-t*4, -.3), (12, -4.2+t), (4, -6.2+t), (-2, -6.5+t), (-6+t*.6, -4.4+t)]
    for a, b in stops+[(x1, x1)]:
        a = min(a, x1)
        if a-x > 12:
            d = V(a-x, (a-x)*tan(r), 0); w = lambda t: cq.Wire.makePolygon([V(x, sparl(k, x)+q[0], SPAR_Z+q[1]) for q in prof(t)], close=True)
            out.append(cq.Solid.extrudeLinear(w(0), [w(.25)], d))
        x = max(x, b)
    return cq.Compound.makeCompound(out)

def arm(r):
    x = ROOT-5; y = hy(r, x); j = 2.5 if r == 3 else 0; return box(x-1, x+1, y-2.5+j, y+2.5+j, -ARM-3, 3).fuse(cyl((x-1, y, 0), axis(r), 7/axis(r).x, 1.5))

def static_parts():
    """Back plate, sockets, pack shell, electronics and the figure (not mirrored)."""
    low = lambda q: q.translate(V(0, 0, -STAND))
    bp = cq.Workplane().box(84, 172, 1.5).edges("|Z").fillet(14).faces(">Z").workplane().rect(50, 50).cutThruAll() \
        .faces(">Z").workplane().rect(62, 150, forConstruction=True).vertices().hole(4.2).val().translate(V(0, 56, -40))
    soc = []
    for k in (0, 1):
        ya, yb = sparl(k, 12)-8, sparl(k, 40)+8
        b = box(-38, 38, ya, yb, -39.25, -6).cut(box(-26, 26, ya-5, yb+5, -36, -25)).cut(box(-7, 7, ya-5, yb+5, -24, -5))
        for m in (1, -1):
            d = axis(SPARS[k][0]); h = droop(cyl((8, sparl(k, 8), SPAR_Z), d, 64, SPAR_OD/2+.05)); b = b.cut(h if m > 0 else h.mirror("YZ"))
            soc.append(cyl((m*33, (ya+yb)/2, -39.25-STAND), (0, 0, 1), STAND, 6).cut(cyl((m*33, (ya+yb)/2, -40-STAND), (0, 0, 1), STAND+2, 5)))
        soc.append(b)
    pack = cq.Workplane().box(68, 172, 48+STAND).edges("|Z").fillet(24).faces(">Z").edges().fillet(15)
    pack = pack.faces("<Z").shell(-1.0).val().translate(V(0, 56, 9-(48+STAND)/2))
    for k in (0, 1): pack = pack.cut(box(-50, 50, sparl(k, 12)-8, sparl(k, 45)+8, -110, -5))
    bat = [low(cq.Workplane().box(PACK[2] if t else PACK[1], PACK[0], PACK[1] if t else PACK[2]).edges("|Y").fillet(3).val().translate(V(x, BODY_Y+y, BODY_Z))) for x, y, t in BATS]
    y, z, rad, l, _ = CHUTE; chute = low(cyl((-l/2+12, y, z), (1, 0, 0), l-24, rad).fuse(ball(l/2-29, y, z, rad), ball(-l/2+29, y, z, rad)))
    fc = [low(box(-18, 18, 31+q, 57+q, -38.5, -27)) for q in (0,)]+[low(box(-18, 18, 100, 126, -38.5, -27))]      # two flight computers, apart from each other
    esc = [low(box(m*17-15, m*17+15, a, a+34, -52, -43)) for m in (1, -1) for a in (28, 97)]                      # four speed controller boards, one for each battery, in the airflow between plate and chest
    Y, Z = BODY_Y, BODY_Z
    fig = [cq.Workplane("XZ", origin=(0, Y-56, Z)).ellipse(13, 15).workplane(offset=16).ellipse(25, 29).workplane(offset=26).ellipse(28, 34).workplane(offset=24).ellipse(14, 20).loft().val(),
           cyl((0, Y-58, Z), (0, 1, 0), 40, 11)]
    fig.append(cq.Workplane("XZ", origin=(0, Y-24, Z)).ellipse(44, 24).workplane(offset=-22).ellipse(66, 34).workplane(offset=-80).ellipse(54, 33.5).workplane(offset=-100).ellipse(47, 32.5).workplane(offset=-26).ellipse(32, 24).loft(ruled=True).val())
    for m in (1, -1):                         # arms tucked in, legs together, ankles end at the nozzles
        d = (-m*.02, 1, 0); fig += [ball(m*71, Y, Z, 15), cone((m*71, Y, Z), d, 105, 13, 10), cone((m*69, Y+104, Z), d, 95, 10.5, 7), ball(m*67, Y+200, Z, 8.5),
                cone((m*19, Y+190, Z), (0, 1, 0), 142, 19, 13), cone((m*17, Y+330, Z), (m*.03, 1, 0), 115+SHIN, 14, 6)]
    return low(bp), soc, pack, bat, fc, esc, chute, [low(f) for f in fig]

def servo(r):
    """One servo for each blade, bolted to the root rib just below its hinge."""
    y = hy(r, 62)+(-15, 2, -6, 4, 4)[r]; return box(55.5, 55.5+SERVO[0], y, y+SERVO[1], -31, -31+SERVO[2]).fuse(cyl((54, y+6, -20), (1, 0, 0), 1.5, 2.5))

def spring(r):
    """Coil around the hinge pin that closes the blade when its servo is switched off."""
    x = ROOT-7; d = axis(r); p = (x, hy(r, x), 0); q = (-d.x, -d.y, 0); return cyl(p, q, 8, 4.6).cut(cyl(p, q, 8, 2.2))

def foot_servo(m):
    x, y, z, _ = BOOT; return box(9, 32, y-62, y-40, z+9, z+21) if m > 0 else box(-32, -9, y-62, y-40, z+9, z+21)

def legs(deg):
    """Four landing legs hinged at the shins. deg 0: folded up along the thighs. Springs and the airflow push them open, a latch holds them shut."""
    out = []; y = BODY_Y+LEG_Y
    for sx in (1, -1):
        for sz in (1, -1):
            u = V(sx, 0, sz).normalized(); o = V(sx*18, y, BODY_Z)+u*LEG_R; ax = V(0, 1, 0).cross(u)
            s = cyl(o.toTuple(), (0, -1, 0), LEG_L, 2.75).cut(cyl(o.toTuple(), (0, -1, 0), LEG_L, 1.9)).fuse(cq.Solid.makeSphere(5, o-V(0, LEG_L, 0), angleDegrees1=-90))
            out.append((s.rotate(o, o+ax, -deg), o, ax, u))
    return out

def shin_ring():
    y = BODY_Y+LEG_Y; s = cq.Workplane().box(62, 9, 44).edges("|Y").fillet(12).val().translate(V(0, y, BODY_Z))
    for m in (1, -1): s = s.cut(cyl((m*18, y-10, BODY_Z), (0, 1, 0), 20, 11.5))
    for _, o, ax, u in legs(0): s = s.fuse(cyl((o-ax*4).toTuple(), ax.toTuple(), 8, 4))
    for _, o, ax, u in legs(0): s = s.cut(cyl((o+V(0, -6, 0)).toTuple(), (0, 1, 0), 12, 3.2))
    return s

low_boot = lambda q: q.translate(V(0, 0, -STAND))

def moving(deg, slots=False):
    m = {}
    for r in range(5):
        m[f"blade{r}"] = droop(turn(blade(r), r, deg)); m[f"arm{r}"] = droop(turn(arm(r), r, deg))
        if slots:
            for k, (a, b) in enumerate(slot_spans(r)): m[f"fan{r}{k}"] = droop(turn(slot(r, a, b), r, deg))   # named fan so the glued-on rule applies
            continue
        for k in range(len(FANS[r])): m[f"fan{r}{k}"] = droop(turn(fan(r, k), r, deg))
    return m

def check(deg):
    """Pairwise clash volumes on the whole left wing at one blade angle."""
    bp, soc, pack, bat, fc, esc, chute, fig = static_parts(); mov = moving(deg, "slots" in sys.argv)
    fix = {f"rib{x}": droop(rib(x)) for x in RIBS} | {f"spar{k}": droop(spar(k)) for k in (0, 1)} | {f"cover{k}": droop(fairing(k)) for k in (0, 1)} | {"plate": bp, "pack": pack, "chute": chute}
    fix |= {f"bat{i}": q for i, q in enumerate(bat)} | {f"fc{i}": q for i, q in enumerate(fc)} | {f"esc{i}": q for i, q in enumerate(esc)} | {f"servo{r}": droop(servo(r)) for r in range(5)} | {f"spring{r}": droop(spring(r)) for r in range(5)}
    fix |= {f"leg{i}": low_boot(q[0]) for i, q in enumerate(legs(TUCK if deg < 5 else 180-SPLAY))} | {"ring": low_boot(shin_ring()), "fservo0": low_boot(foot_servo(1)), "fservo1": low_boot(foot_servo(-1))}
    fix |= {f"boot{i}": low_boot(boot(m, a)) for i, (m, a) in enumerate(((1, deg), (-1, -deg)))} | {"yoke": low_boot(yoke())}
    fix |= {f"socket{i}": q for i, q in enumerate(soc)} | {f"fig{i}": f for i, f in enumerate(fig)}
    al = {**mov, **fix}; bb = {k: v.BoundingBox() for k, v in al.items()}; names = list(al); bad = []; n = 0
    for i, a in enumerate(names):
        for b in names[i+1:]:
            if a[:3] == b[:3] == "fig" or a[:3] == b[:3] == "soc": continue
            if a[:5] == "blade" and (b[:4] == f"fan{a[5]}" or b == f"arm{a[5]}"): continue   # glued together
            if a[:4] == "boot" and b == "yoke" and al[a].intersect(al[b]).Volume() < 6: continue        # pivot pins
            if a == "yoke" and b[:3] in ("fig", "fse") or "fig" in (a[:3], b[:3]) and {a[:3], b[:3]} & {"bat", "rin", "fse"}: continue   # bolted on, or inside the body
            if a[:3] == "leg" and b == "ring" or a[:3] == "arm" and b == "spring"+a[3] or a[:3] == "leg" == b[:3]: continue          # hinged
            if a[:3] == "arm" and b == "rib52": continue                                          # pinned
            A, B = bb[a], bb[b]
            if A.xmin > B.xmax or B.xmin > A.xmax or A.ymin > B.ymax or B.ymin > A.ymax or A.zmin > B.zmax or B.zmin > A.zmax: continue
            n += 1; v = al[a].intersect(al[b]).Volume()
            if v > .5: bad.append((a, b, round(v, 1)))
    out = [round(q.cut(fig[2]).Volume()/q.Volume()*100, 1) for q in bat]; print("share of each battery outside the chest, %:", out) if deg == 0 else None
    print(f"{deg:5.1f} deg: {n} close pairs tested, {len(bad)} clashes", bad[:14])

def build():
    OUT.mkdir(exist_ok=True); items = []      # name, group, solid, grams, mirrored, blade (or -1)
    def add(name, grp, s, g, mir=True, row=-1): items.append((name, grp, s, g, mir, row))
    for r in range(5):
        b = blade(r); add(f"blade_{r+1}", "blade", b, b.Volume()*RHO["al"], True, r)
        for k in range(len(FANS[r])): add(f"fan_{r+1}{k+1}", "fan", fan(r, k), FAN_G, True, r)
        a = arm(r); add(f"arm_{r+1}", "drive", a, a.Volume()*RHO["al"], True, r)
    for x, n in RIBS.items():
        s = rib(x); add(f"rib_{x}", "rib", s, s.Volume()*RHO["cf"])
        for r in range(n): p = pin(x, r); add(f"pin_{x}_{r+1}", "drive", p, p.Volume()*7.85e-3)
    for k in (0, 1): s = spar(k); add(f"spar_{k+1}", "spar", s, s.Volume()*RHO["cf"]); f = fairing(k); add(f"spar_cover_{k+1}", "cover", f, f.Volume()*RHO["pet"])
    bp, soc, pack, bat, fc, esc, chute, fig = static_parts()
    add("back_plate", "back", bp, bp.Volume()*RHO["al"], False)
    for i, s in enumerate(soc): add(f"socket_{i+1}", "back", s, s.Volume()*RHO["al"], False)
    add("pack_shell", "pack", pack, pack.Volume()*RHO["pla"], False)
    for i, s in enumerate(bat): add(f"battery_{i+1}", "battery", s, PACK[3], False)
    for i, s in enumerate(fc): add(f"flight_computer_{i+1}", "board", s, 40., False)
    for i, s in enumerate(esc): add(f"speed_controllers_{i+1}", "esc", s, 90., False)
    add("parachute_pod", "chute", chute, CHUTE[4], False)
    for r in range(5): add(f"servo_{r+1}", "servo", servo(r), 20.); add(f"spring_{r+1}", "servo", spring(r), 3.)
    for i, m in enumerate((1, -1)): add(f"foot_servo_{i+1}", "servo", low_boot(foot_servo(m)), 15., False)
    for i, q in enumerate(legs(TUCK)): add(f"leg_{i+1}", "leg", low_boot(q[0]), 12., False)
    add("shin_ring", "leg", low_boot(shin_ring()), 30., False)
    add("figure", "figure", cq.Compound.makeCompound(fig), 900., False)
    for i, m in enumerate((1, -1)): add(f"foot_nozzle_{i+1}", "boot", low_boot(boot(m)), FAN_G, False)
    y = low_boot(yoke()); add("ankle_yoke", "drive", y, y.Volume()*RHO["al"], False)
    place = lambda n: (270, 150, -30) if n == "wiring" else (150, 100, -20)
    lumps = [("wiring", 190), ("fasteners, glue, saddles", 120)]
    def balance(deg):
        """Centre of mass, and how far the summed jet force misses it, blades at deg."""
        M = Y = Z = 0; m = {}
        for n, g, s, w, mir, row in items:
            c = turn(s, row, deg) if row >= 0 else s; c = (droop(c) if mir else c).Center(); w *= 2 if mir else 1
            m[g] = m.get(g, 0)+w; M += w; Y += w*c.y; Z += w*c.z
        for n, w in lumps:
            c = place(n)[1:]; m[n] = w; M += w; Y += w*c[0]; Z += w*c[1]
        Y /= M; Z /= M; fy = fz = tq = 0
        for r in range(5):
            for x in FANS[r]:
                p = turn(cq.Vertex.makeVertex(x, hy(r, x)+fan_y(r)+FAN_L/2, FAN_Z), r, deg); p = droop(p).Center()
                q = turn(cq.Vertex.makeVertex(x, hy(r, x)+fan_y(r)+FAN_L/2-1, FAN_Z), r, deg); q = droop(q).Center()   # thrust points toward the head
                f = q-p; fy += f.y; fz += f.z; tq += (p.y-Y)*f.z-(p.z-Z)*f.y
        fy -= WAKE; tq += WAKE*(BOOT[2]-STAND-Z)           # the pair of foot nozzles, straight (per side)
        F = math.hypot(fy, fz); return M, m, Y, Z, tq/F, math.degrees(math.atan2(-fz, -fy)), F/10
    area = ac = 0; strips = []                              # lift area and quarter-chord point by strips
    shp = outline(0).fuse(*[outline(r) for r in range(1, 5)])
    for x in range(56, 750, 12):
        sl = shp.intersect(box(x-.5, x+.5, -50, 900, -5, -4))
        if sl.Volume() < 1: continue
        b = sl.BoundingBox(); c = b.ylen; area += sl.Volume()*12; ac += sl.Volume()*12*(b.ymin+c/4); strips.append((x, b.ymin, c, sl.Volume()*12))
    M, m, cy, cz, miss0, _, _ = balance(0); _, _, cy1, cz1, miss1, lean, eff = balance(OPEN)
    span = 2*droop(blade(0)).BoundingBox().xmax
    T = (18+2*WAKE)*FAN_T; W = M/1000*9.81; S = 2*area/1e6; A = math.pi/4*(.04**2-.016**2)*K**2
    P = lambda t: 20*(t/20)**1.5/(2*math.sqrt(1.225*A*SIGMA))/.42; WH = len(BATS)*PACK_WH*USABLE; E = WH*60; vs = math.sqrt(2*W/(1.225*S*1.1)); vc = 1.35*vs
    # drag area at zero lift, m2: each part's coefficient times its area. Hand estimates, not wind tunnel data.
    bare = lambda k: 2*1.1*SPAR_OD/1e3*(SPARS[k][1]-64)/1e3*math.cos(math.radians(ANG[SPARS[k][0]]))**2
    cover = lambda k: sum(b.xlen for b in (q.BoundingBox() for q in fairing(k).Solids()))/(SPARS[k][1]-64)
    cda = dict(spars=sum(bare(k)*(1-cover(k)*.88) for k in (0, 1)), fans=20*.15*math.pi/4*(.044*K)**2, body=.5*.0135, skins=.0065*2*S*1.3, edges=.003, ribs=.001, legs=.001)
    CDA = 1.1*sum(cda.values()); q = .5*1.225*vc**2; LD = W/(q*CDA+W**2/(q*math.pi*.75*(span/1e3)**2))
    rep = dict(total_g=M, groups=m, cg=(cy, cz), cg_open=(cy1, cz1), lift_y=ac/area, area_m2=S, span=span, jet_miss_closed=miss0, jet_miss_open=miss1, lean_deg=lean,
               thrust_kgf=T, thrust_to_weight=T*1000/M, usable_open=eff*T*1000/M, hover_W=P(W/eff), hover_min=E/P(W/eff), full_W=P(T*9.81), full_A=P(T*9.81)/VOLTS, stall=vs, cruise=vc, cruise_frac=W/LD/(T*9.81), cruise_min=E/(W/LD*vc/.4), cda=cda, cda_total=CDA, lift_to_drag=LD, cruise_W=W/LD*vc/.4)
    (OUT/"report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
    I = [[0.]*3 for _ in range(3)]             # inertia about the centre of mass, kg m2, blades closed
    def lump(m, c, J=None):
        d = [(c.x)/1e3, (c.y-cy)/1e3, (c.z-cz)/1e3]; dd = sum(q*q for q in d)
        for i in range(3):
            for j in range(3): I[i][j] += m*((dd if i == j else 0)-d[i]*d[j]) + (J[i][j] if J else 0)
    for n, g, s, w, mir, row in items:
        s2 = droop(s) if mir else s; k = w/s2.Volume()/1e9; J = cq.Shape.matrixOfInertia(s2); J = [[J[i][j]*k for j in range(3)] for i in range(3)]; c = s2.Center()
        lump(w/1e3, c, J)
        if mir: lump(w/1e3, V(-c.x, c.y, c.z), [[J[i][j]*(-1 if (i == 0) != (j == 0) else 1) for j in range(3)] for i in range(3)])
    for n, w in lumps:
        for m in (1, -1): c = place(n); lump(w/2e3, V(m*c[0], c[1], c[2]))
    pt = lambda x, y, z: [round(q, 5) for q in (droop(cq.Vertex.makeVertex(x, y, z)).Center()).toTuple()]; dr = math.radians(DROOP)
    sim = dict(chute=dict(p=[0, CHUTE[0], CHUTE[1]-STAND], cds=2.9), mass=M/1e3, cg=[0, cy, cz], inertia=I, thrust=FAN_T*9.81, duct_area=A*SIGMA, volts=VOLTS, battery_wh=WH, cda=CDA, span=span/1e3, area=S,
               blades=[dict(hinge=pt(ROOT, r*PITCH, 0), axis=[axis(r).x*math.cos(dr), axis(r).y, -axis(r).x*math.sin(dr)], fans=[pt(x, hy(r, x)+fan_y(r)+FAN_L/2, FAN_Z) for x in (FANS[r]*2)[:2]], gaps=[gap(r, x) for x in (FANS[r]*2)[:2]]) for r in range(5)],
               strips=[pt(x, y, 0)+[c, a/1e6] for x, y, c, a in strips], droop=DROOP, jet=[-FAN_Z/1e3, 19.5e-3*K], fan_kgf=FAN_T, boots=dict(p=[BOOT[0], BOOT[1], BOOT[2]-STAND], max=BOOT[3], wake=WAKE))
    def channels(r):                          # the imagined slot jets as the simulator sees them: each blade's segments in two groups, like its two fans
        sp = slot_spans(r); L = [b-a for a, b in sp]
        i = 1 if r == 4 else min(range(1, len(sp)), key=lambda i: abs(sum(L[:i])-sum(L[i:]))) if len(sp) > 1 else 1
        gs = [sp, sp] if r == 4 else [sp[:i], sp[i:] or sp[:i]]; out = []
        for g in gs:
            w = sum(b-a for a, b in g); x = sum((a+b)/2*(b-a) for a, b in g)/w; y, lo, top = slot_exit(r, x); zc = (lo+top)/2
            out.append(dict(p=pt(x, y-SLOT_C/2, zc), ae=w*(1-SLOT_T/SLOT_P)*(top-lo)/1e6, gap=gap(r, x), jet=[-zc/1e3, (top-lo)/2e3], spans=[[round(a, 1), round(b, 1)] for a, b in g]))
        return out
    slots = [(f"slot_{r+1}{k+1}", r, k, slot(r, a, b), (a, b)) for r in range(5) for k, (a, b) in enumerate(slot_spans(r))]
    sim["slots"] = dict(g=2*sum(q[3].Volume() for q in slots)*RHO["ti"], blades=[channels(r) for r in range(5)])
    (OUT/"sim.json").write_text(json.dumps(sim))
    import subprocess; subprocess.run([sys.executable, str(OUT.parent.parent/"fem/vlm.py"), "export"], check=True)   # the simulator needs the airflow results in this file
    if "report" in sys.argv: return
    col = dict(boot=(.2, .2, .22), cover=(.35, .36, .38), blade=(.72, .74, .76), fan=(.2, .2, .22), rib=(.2, .2, .22), spar=(.1, .1, .1), drive=(.5, .5, .5), back=(.5, .53, .56), pack=(.7, .08, .16), battery=(.85, .55, .1), esc=(.05, .3, .45), chute=(.7, .08, .16), servo=(.15, .15, .17), leg=(.12, .12, .13), board=(.05, .4, .25), figure=(.3, .31, .34))
    asm = cq.Assembly(name="wingsuit")
    for n, g, s, w, mir, row in items:
        c = cq.Color(*col[g]); s = droop(s) if mir else s; asm.add(s, name=n, color=c)
        if mir: asm.add(s.mirror("YZ"), name=n+"_L", color=c)
    asm.export(str(OUT/"wingsuit.step"))
    (OUT/"parts").mkdir(exist_ok=True)
    for f in (OUT/"parts").glob("*.step"): f.unlink()
    for n, g, s, w, mir, row in items:
        if g in ("blade", "cover", "rib", "spar", "back", "pack") or n == "arm_1": cq.exporters.export(cq.Workplane(s), str(OUT/"parts"/f"{n}.step"))
    mesh = []
    for n, g, s, w, mir, row in items:
        v, t = s.tessellate(dict(figure=.4, blade=.03).get(g, .2), .25)
        mesh.append(dict(n=n, g=g, m=int(mir), r=row, v=[round(c, 2) for p in v for c in p.toTuple()], t=[i for q in t for i in q]))
    for n, r, k, s, (a, b) in slots:          # shown only when the imagined slot engine is picked. exit: the opening's two ends; ch: which of the blade's two fan channels drives it
        v, t = s.tessellate(.2, .25); ch = next(j for j, c in enumerate(sim["slots"]["blades"][r]) if [round(a, 1), round(b, 1)] in c["spans"]) if r < 4 else 1
        ex = [q for x in (a, b) for q in (x, slot_exit(r, x)[0], (slot_exit(r, x)[1]+slot_exit(r, x)[2])/2)]
        mesh.append(dict(n=n, g="slot", m=1, r=r, ch=ch, exit=[round(q, 2) for q in ex], h=round(slot_exit(r, a)[2]-slot_exit(r, a)[1], 2), v=[round(c, 2) for p in v for c in p.toTuple()], t=[i for q in t for i in q]))
    (OUT/"mesh.json").write_text(json.dumps(dict(rows=[dict(y=r*PITCH, a=ANG[r]) for r in range(5)], root=ROOT, lean=lean, droop=[DROOP, HX, HZ], boot=[BOOT[1], BOOT[2]-STAND], legs=[dict(at=[o.x, o.y, o.z-STAND], axis=list(ax.toTuple())) for _, o, ax, _ in legs(0)], leg_open=180-SPLAY-TUCK, parts=mesh), separators=(",", ":")))
    import figure; figure.update(OUT/"mesh.json", BODY_Y, BODY_Z-STAND)          # draw a smoother figure than the weighed one
    print("parts", len(items), "mesh KB", (OUT/"mesh.json").stat().st_size//1024)

if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]: check(float(sys.argv[2]))
    else: build()
