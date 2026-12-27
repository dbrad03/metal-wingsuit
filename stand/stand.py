"""Bench stand that holds one 50 mm ducted fan and measures its thrust with a 2 kg bar load cell.
Usage: .venv/bin/python stand/stand.py      builds everything, checks fit, writes stand/out/
Axes: +x is the way the fan pushes (air leaves toward -x), z up from the top of the wooden base. Units mm."""
import json, math
from pathlib import Path
import cadquery as cq
OUT = Path(__file__).parent/"out"; V = cq.Vector
# --- measure these on the real parts first; the numbers below come from shop listings
FAN_OD, LIP_OD, LIP_T, FAN_ID, FAN_LEN = 54.0, 58.0, 3.0, 50.0, 55.0   # a 50 mm 12-blade fan
CELL = (12.7, 12.7, 80.0); HOLES = (5.0, 20.0)     # TAL220-style bar: holes 5 and 20 mm from each end
# --- layout
AXIS = 150.0; Z0 = 10.0; HX = CELL[0]/2; FIT = .2; GAP = 3.0; STOP = .6
R_IN = FAN_OD/2+FIT; R_OUT = LIP_OD/2+5.5; X_LIP = -HX-3.2
BASE = (-190, 150, -100, 195, 18)
box = lambda x0, x1, y0, y1, z0, z1: cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, y0, z0)).val()
cyl = lambda p, d, L, r: cq.Solid.makeCylinder(r, L, V(*p), V(*d))
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
cutall = lambda s, *t: s.cut(*t).clean()
zh = lambda top: [Z0+CELL[2]-h if top else Z0+h for h in HOLES]

def cell():
    s = box(-HX, HX, -HX, HX, Z0, Z0+CELL[2])
    s = cutall(s, *[cyl((-20, 0, z), X, 40, 2.1) for z in zh(False)], *[cyl((-20, 0, z), X, 40, 1.65) for z in zh(True)],
               *[cyl((0, -20, Z0+40+d), Y, 40, 5.2) for d in (-5.5, 5.5)], box(-3.2, 3.2, -20, 20, Z0+34, Z0+46))
    return s
def foot():
    """Fixed bracket. The tall back plate also carries the screw that stops the cell from bending too far."""
    x = HX+GAP; s = box(HX-22, x+48, -32, 32, 0, 8).fuse(box(x, x+12, -14, 14, 0, 98), box(HX, x, -HX, HX, Z0, Z0+25))
    for y in (-14, 9): s = s.fuse(cq.Workplane("XZ").polyline([(x+12, 8), (x+44, 8), (x+12, 70)]).close().extrude(-5).val().translate(V(0, y, 0)))
    s = cutall(s, *[cyl((0, 0, z), X, 60, 2.7) for z in zh(False)], *[cyl((x+7, 0, z), X, 60, 4.9) for z in zh(False)], cyl((0, 0, Z0+67.5), X, 60, 1.7),
               *[cyl((px, py, -1), Z, 20, 2.3) for px in (HX-15, x+41) for py in (-25, 25)])
    return s
def stopscrew(): return cyl((HX+STOP, 0, Z0+67.5), X, 26, 2).fuse(cyl((HX+STOP+26, 0, Z0+67.5), X, 3, 3.6))
def cradle():
    """Moving half: bolts to the top of the cell, holds the lower half of the fan and the two rods for the blade test."""
    x0, x1 = -HX-20, -HX; s = cyl((x0, 0, AXIS), X, 20, R_OUT)
    s = s.fuse(box(x0, x1, -40, 40, AXIS-9, AXIS), box(x1-12, x1, -10, 10, Z0+CELL[2]-25, AXIS-15))
    for m in (-1, 1): s = s.fuse(box(x0, x1, min(m*24, m*36), max(m*24, m*36), AXIS-26, AXIS-4))
    s = s.fuse(cq.Workplane("XZ").polyline([(x1-12, Z0+62), (x1-12, AXIS-20), (x0, AXIS-20)]).close().extrude(-8).val().translate(V(0, -4, 0)))
    s = s.cut(box(-60, 20, -60, 60, AXIS-.6, AXIS+60)); s = cutall(s, *bore(), *[cyl((-40, 0, z), X, 60, 2.25) for z in zh(True)], *[cyl((x1-32, 0, z), X, 23.5, 4.4) for z in zh(True)],
               *[cyl((x0-1, m*30, AXIS-19), X, 30, 2.6) for m in (-1, 1)], *[cyl((x0+10, m*20, AXIS-19), (0, m, 0), 30, 1.25) for m in (-1, 1)], *earholes())
    return s
def cap():
    x0, x1 = -HX-20, -HX; s = cyl((x0, 0, AXIS), X, 20, R_OUT).fuse(box(x0, x1, -40, 40, AXIS, AXIS+9)); return cutall(s.cut(box(-60, 20, -60, 60, AXIS-60, AXIS+.6)), *bore(), *earholes())
def bore():
    """Fan body, a groove that traps the lip so the fan cannot pull itself out, and a rounded front."""
    f = cq.Workplane("XZ").polyline([(X_LIP+.1, 0), (-HX+.1, 0), (-HX+.1, FAN_ID/2+3.2), (-HX-1.2, FAN_ID/2+1.0), (X_LIP+.1, FAN_ID/2+.2)]).close().revolve(360, (0, 0, 0), (1, 0, 0)).val().translate(V(0, 0, AXIS))
    return cyl((-60, 0, AXIS), X, 60+X_LIP-LIP_T, R_IN), cyl((X_LIP-LIP_T-.2, 0, AXIS), X, LIP_T+.4, LIP_OD/2+FIT), f
def earholes(): return [cyl((-HX-10, m*37.2, AXIS-40), Z, 80, 1.7) for m in (-1, 1)]
def fan():
    r, L = FAN_ID/2, FAN_LEN; x = X_LIP; s = cyl((x-L, 0, AXIS), X, L, FAN_OD/2).fuse(cyl((x-LIP_T, 0, AXIS), X, LIP_T, LIP_OD/2)).cut(cyl((x-L-1, 0, AXIS), X, L+2, r))
    s = s.fuse(cyl((x-L, 0, AXIS), X, L-8, 13), cq.Solid.makeSphere(9, V(x-8, 0, AXIS), V(0, 0, 1), -90, 90, 360))
    for i in range(12): s = s.fuse(box(x-20, x-10, -.6, .6, AXIS+8, AXIS+r-.4).rotate(V(x-15, 0, AXIS), V(x-15, 0, AXIS+1), 35).rotate(V(0, 0, AXIS), V(1, 0, AXIS), i*30))
    for i in range(5): s = s.fuse(box(x-40, x-28, -.7, .7, AXIS+12, AXIS+r+.5).rotate(V(0, 0, AXIS), V(1, 0, AXIS), i*72))
    return s
def nozzle(ratio):
    """Slip-on outlet. ratio = outlet area over the fan's own opening."""
    x = X_LIP-FAN_LEN; r1 = FAN_ID/2; r2 = r1*math.sqrt(ratio); p = [(x+12, FAN_OD/2+FIT), (x, FAN_OD/2+FIT), (x, r1), (x-32, r2), (x-32, r2+1.6), (x, FAN_OD/2+2), (x+12, FAN_OD/2+2)]
    return cq.Workplane("XZ").polyline(p).close().revolve(360, (0, 0, 0), (1, 0, 0)).val().translate(V(0, 0, AXIS))
def rods(): return [cyl((-178, m*30, AXIS-19), X, 178-HX, 2.5) for m in (-1, 1)]
BX = -152
def cheek(m):
    """Slides along a rod and holds one side of the test blade. The slot sets the height, the bolt sets the tilt."""
    y0, y1 = sorted((m*27, m*34)); s = box(BX-9, BX+9, y0, y1, AXIS-26, AXIS+52); return cutall(s, cyl((BX-20, m*30, AXIS-19), X, 40, 2.6), cyl((BX, m*20, AXIS-30), Z, 9, 1.25), box(BX-2.2, BX+2.2, m*30-9, m*30+9, AXIS+12, AXIS+46))
def blade(tilt=0., h=30.):
    """1 mm aluminium plate standing in for the next wing blade, with two folded tabs."""
    s = box(BX-45, BX+45, -26, 26, AXIS+h+6, AXIS+h+7)
    for m in (-1, 1): y0, y1 = sorted((m*25, m*26)); s = s.fuse(box(BX-9, BX+9, y0, y1, AXIS+h-6, AXIS+h+7)).cut(cyl((BX, m*20, AXIS+h), (0, m, 0), 12, 2.1))
    return s.rotate(V(BX, 0, AXIS+h), V(BX, 1, AXIS+h), tilt)
def pulley():
    """Holds a 608 skate bearing so a hanging weight pulls exactly along the fan's axis. Lift it away before a run."""
    zc = AXIS-11; x = BASE[1]-6; s = box(x-46, x+4, -30, 30, 0, 7).fuse(box(x-10, x+4, -12, -5, 0, zc+10), box(x-10, x+4, 5, 12, 0, zc+10)); s = s.fuse(box(x-14, x-10, -12, 12, 0, zc-20))
    return cutall(s, cyl((x, -20, zc), Y, 40, 4.1), *[cyl((x-34, m*20, -1), Z, 20, 2.7) for m in (-1, 1)]), cyl((x, -3.5, zc), Y, 7, 11).cut(cyl((x, -5, zc), Y, 10, 4)), cyl((x, -16, zc), Y, 32, 3.95)
def shield():
    """3 mm polycarbonate on both sides and over the top, in line with the spinning blades. Printed corners hold it."""
    x0, x1, y, h, t = -105, 45, 78, 232, 3; pan = [box(x0, x1, y, y+t, 0, h), box(x0, x1, -y-t, -y, 0, h), box(x0, x1, -y-t, y+t, h, h+t)]; br = []
    for x in (x0+15, x1-35):
        for m in (-1, 1):
            f = lambda a, b, c, d: box(x, x+20, *sorted((m*a, m*b)), c, d)
            br.append(cutall(f(y-4, y, 0, 26).fuse(f(y-24, y, 0, 4)), cyl((x+10, m*(y-15), -1), Z, 9, 2.3), cyl((x+10, m*(y-9), 17), (0, m, 0), 20, 2.1)))
            br.append(cutall(f(y-4, y, h-26, h).fuse(f(y-24, y, h-4, h)), cyl((x+10, m*(y-15), h-9), Z, 20, 2.1), cyl((x+10, m*(y-9), h-17), (0, m, 0), 20, 2.1)))
    holes = [cyl((x+10, -100, z), Y, 200, 2.1) for x in (x0+15, x1-35) for z in (17, h-17)]+[cyl((x+10, m*(y-15), h-9), Z, 30, 2.1) for x in (x0+15, x1-35) for m in (-1, 1)]
    return [cutall(p, *holes) for p in pan], br
def screen():
    """Inlet guard: a frame with coarse wire so nothing is drawn into the fan. It stands on the base, not on the scale."""
    x = 74; f = box(x, x+6, -58, 58, 0, AXIS+58).cut(box(x-1, x+7, -48, 48, AXIS-48, AXIS+48), box(x-1, x+7, -40, 40, 12, AXIS-60)).fuse(box(x-14, x+20, -58, 58, 0, 6))
    f = cutall(f, *[cyl((px, py, -1), Z, 10, 2.3) for px in (x-7, x+13) for py in (-48, 48)])
    return f, [cyl((x+3, -50, AXIS+k*12), Y, 100, .5) for k in (-3.5, -2.5, -1.5, -.5, .5, 1.5, 2.5, 3.5)]+[cyl((x+4, k*12, AXIS-50), Z, 100, .5) for k in (-3.5, -2.5, -1.5, -.5, .5, 1.5, 2.5, 3.5)]
def electronics():
    x0, y0 = -70, 100; W, H = 110, 78; so = [cyl((x0+a, y0+b, 0), Z, 10, 3).cut(cyl((x0+a, y0+b, -1), Z, 12, 1.6)) for a in (4.5, W-4.5) for b in (4.5, H-4.5)]
    pcb = cutall(box(x0, x0+W, y0, y0+H, 10, 11.6), *[cyl((x0+a, y0+b, 5), Z, 10, 1.6) for a in (4.5, W-4.5) for b in (4.5, H-4.5)])
    P = lambda a, b, w, d, h, z=11.6: box(x0+a, x0+a+w, y0+H-b-d, y0+H-b, z, z+h)       # board drawing coordinates, y down
    chips = [P(-.4, 12, 19, 16.6, 8.2), P(-.4, 31.4, 19, 16.6, 8.2), P(79, 1.4, 21, 51, 1, 20.1), P(78.9, 3.4, 2.5, 48.5, 8.5), P(96.6, 3.4, 2.5, 48.5, 8.5), P(31.8, 26.8, 6.4, 6.4, 1.2), P(57.5, 28.5, 3, 3, 1), P(24.8, 57.5, 4.4, 5, 1)]
    chips += [P(a, 67.6, w, 5.8, 7) for a, w in ((10.6, 12.4), (25.6, 7.4), (37.6, 9.9), (50.6, 9.9), (64, 12.4), (79.6, 7.4))]
    return so, pcb, chips, box(-62, -7, -72, -46, 0, 11)
def build(tilt=0.):
    sh, br = shield(); fr, wire = screen(); pp, be, ax = pulley(); so, pcb, chips, esc = electronics(); x0, x1, y0, y1, t = BASE; P = []
    add = lambda n, g, s, move=False, make=None: P.append(dict(name=n, g=g, s=s, move=move, make=make))
    add("base", "wood", box(x0, x1, y0, y1, -t, 0)); add("cell", "cell", cell()); add("foot", "print", foot(), make="foot"); add("stop", "steel", stopscrew())
    add("cradle", "moving", cradle(), True, "cradle"); add("cap", "moving", cap(), True, "cap"); add("fan", "fan", fan(), True); add("nozzle", "moving2", nozzle(1.2), True, "outlet_120")
    for i, r in enumerate(rods()): add(f"rod{i}", "rig", r, True)
    for m in (-1, 1): add(f"cheek{m}", "rig", cheek(m), True, "cheek" if m > 0 else None)
    add("blade", "blade", blade(tilt), True)
    add("pulley", "pulley", pp, make="pulley"); add("bearing", "pulley", be); add("axle", "pulley", ax)
    for i, s in enumerate(sh): add(f"panel{i}", "clear", s)
    for i, s in enumerate(br): add(f"corner{i}", "corner", s, make="corner" if i == 0 else None)
    add("screen", "print", fr, make="screen"); add("wire", "steel", cq.Compound.makeCompound(wire))
    for i, s in enumerate(so): add(f"standoff{i}", "steel", s)
    add("pcb", "pcb", pcb); add("esc", "chip", esc)
    for i, s in enumerate(chips): add(f"chip{i}", "xt" if i < 2 else "pico" if i == 2 else "chip", s)
    return P
def check(tilt):
    """Overlaps between parts. Ignored on purpose: guard wires set in their frame, and the stop screw cutting its own thread in the foot."""
    P = build(tilt); bad = []; near = (9e9, "")
    skip = lambda a, b: {a["name"], b["name"]} in ({"screen", "wire"}, {"foot", "stop"}) or (a["name"].startswith("chip") and b["name"].startswith("chip"))
    for i, a in enumerate(P):
        A = a["s"].BoundingBox()
        for b in P[i+1:]:
            B = b["s"].BoundingBox()
            if a["move"] != b["move"] and "cell" not in (a["name"], b["name"]): d = a["s"].distance(b["s"]); near = min(near, (d, a["name"]+" / "+b["name"]))
            if skip(a, b) or A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin or A.zmax < B.zmin or B.zmax < A.zmin: continue
            v = a["s"].intersect(b["s"]).Volume()
            if v > .5: bad.append((a["name"], b["name"], round(v, 1)))
    print(f"blade tilt {tilt:g}: {len(bad)} clashes {bad}; closest fixed part to a moving part: {near[0]:.2f} mm ({near[1]})", flush=True); return bad, near
def main():
    import sys
    if len(sys.argv) > 2: check(float(sys.argv[2])); return
    OUT.mkdir(exist_ok=True); P = build(); asm = cq.Assembly(); mesh = {}
    for p in P: asm.add(cq.Workplane(p["s"]), name=p["name"])
    asm.export(str(OUT/"stand.step"))
    for r in (100, 120): cq.exporters.export(cq.Workplane(nozzle(r/100)), str(OUT/f"outlet_{r}.stl"), tolerance=.05)
    for p in P:
        if p["make"] and not p["make"].startswith("outlet"): cq.exporters.export(cq.Workplane(p["s"]), str(OUT/f"{p['make']}.stl"), tolerance=.05)
        v, t = p["s"].tessellate(.15, .3); m = mesh.setdefault(p["g"], dict(v=[], t=[])); o = len(m["v"])//3; m["v"] += [round(c, 2) for q in v for c in q.toTuple()]; m["t"] += [k+o for q in t for k in q]
    (OUT/"mesh.json").write_text(json.dumps(mesh, separators=(",", ":"))); mv = [p for p in P if p["move"]]
    print(len(P), "parts; invalid:", [p["name"] for p in P if not p["s"].isValid()], "; solids per printed part:", {p["make"]: len(p["s"].Solids()) for p in P if p["make"]}, "; mesh KB", (OUT/"mesh.json").stat().st_size//1024)
    print("printed parts on the scale, solid PLA:", round(sum(p["s"].Volume() for p in mv if p["make"] or p["name"].startswith("cheek"))*1.24e-3), "g")
main()
