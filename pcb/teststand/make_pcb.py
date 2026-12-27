"""Places and routes the test stand board from the schematic netlist, then pours copper.  Run make_sch.py first."""
import heapq, math, re, subprocess, sys
from pathlib import Path
import pcbnew as K
from make_sch import PARTS, uid
D = Path(__file__).parent; mm = K.FromMM; OX, OY, W, H = 50, 50, 110, 78
PLACE = dict(J1=(16.5, 24, 90), J2=(16.5, 36, 90), R1=(35, 30, 270), R2=(48, 27.2, 180), C1=(52.5, 30, 270), R3=(48, 32.8, 180), U2=(59, 30, 180), C2=(59, 26, 0),
 J3=(13, 70, 0), R7=(12, 62.6, 0), R8=(12, 59.6, 0), C3=(18.5, 61, 90), C4=(18.5, 65, 0), C5=(18.5, 57, 0), U3=(27, 60, 180), C6=(35, 55.5, 0), C7=(35, 58, 0), R9=(35, 60.5, 0), C8=(35, 63, 0),
 J5=(28, 70, 0), R10=(41.5, 65, 0), R11=(41.5, 62.5, 0), C10=(41.5, 60, 0), U4=(48, 61, 0), C11=(48, 57.5, 0), J4=(40, 70, 0), R12=(54, 60, 0), R13=(54, 63, 0), R14=(54, 57, 0),
 J6=(53, 70, 0), R15=(61, 63, 0), J7=(66.5, 70, 0), R4=(66, 40, 0), R5=(66, 43, 0), R6=(66, 46, 0), J8=(82, 70, 0), R16=(83, 63.5, 0), C12=(83, 60.5, 0),
 U1=(80, 4.6, 0), C9=(104.5, 14.8, 90), D1=(52, 9, 0), R17=(57, 9, 0), D2=(52, 13, 0), R18=(57, 13, 0), D3=(52, 17, 0), R19=(57, 17, 0), H1=(4.5, 4.5, 0), H2=(105.5, 4.5, 0), H3=(4.5, 73.5, 0), H4=(105.5, 73.5, 0))
TXT = [("BATTERY", 15, 8, 1.3), ("TO ESC", 15, 51.5, 1.3), ("LOAD CELL", 16.7, 76, 1), ("STOP", 29.2, 76, 1), ("ESC SIGNAL", 42.5, 76, 1), ("SPEED", 55.5, 76, 1), ("PRESSURE", 70, 76, 1), ("TEMP", 83.2, 76, 1), ("FAN TEST STAND  rev A", 57, 3.5, 1.4), ("POWER", 64.5, 9, 1), ("ARMED", 64.5, 13, 1), ("STATUS", 64.8, 17, 1)]
REFS = {k: (38.1, PLACE[k][1]) for k in ("C6", "C7", "R9", "C8")} | {k: (44.6, PLACE[k][1]) for k in ("R10", "R11", "C10")} | dict(U4=(48, 63.4), J1=(21, 24), J2=(21, 40))
G = .25; WID, CLR = .25, .2; VIA, DRILL = .7, .35; NX, NY = int(W/G)+1, int(H/G)+1
# high-current copper, both layers: battery to shunt, shunt to motor controller
POUR = {"VBAT": [(8, 11), (42.5, 11), (42.5, 28.4), (29, 28.4), (29, 20.4), (8, 20.4)], "VESC": [(8, 39.6), (29, 39.6), (29, 31.6), (42.5, 31.6), (42.5, 49), (8, 49)]}

def netlist():
    f = D/"build.net"; subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", str(f), str(D/"teststand.kicad_sch")], check=True, capture_output=True); s = f.read_text(); f.unlink(); m = {}
    for b in re.split(r'\(net\s+\(code', s)[1:]:
        n = re.search(r'\(name "([^"]*)"\)', b)[1]
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', b): m[r, p] = n
    return m
def main():
    out = D/"teststand.kicad_pcb"; out.unlink(missing_ok=True); b = K.NewBoard(str(out)); ds = b.GetDesignSettings(); ds.m_CopperEdgeClearance = mm(.4); ds.m_TrackMinWidth = mm(.2); ds.m_ViasMinSize = mm(.6); ds.m_MinThroughDrill = mm(.3)
    P = lambda x, y: K.VECTOR2I(mm(OX+x), mm(OY+y)); nm = netlist(); nets = {}
    for n in sorted(set(nm.values())): nets[n] = K.NETINFO_ITEM(b, n); b.Add(nets[n])
    for ref, sym, val, fp, *_ in PARTS:
        f = K.FootprintLoad(str(D/"teststand.pretty"), fp); f.SetFPID(K.LIB_ID("teststand", fp)); f.SetReference(ref); f.SetValue(val); x, y, a = PLACE[ref]; f.SetPosition(P(x, y)); f.SetOrientationDegrees(a); f.SetPath(K.KIID_PATH("/"+uid(ref).strip('"')))
        for p in f.Pads():
            n = nm.get((ref, p.GetNumber()))
            if n: p.SetNet(nets[n])
            if (ref, p.GetNumber()) in (("U1", "23"), ("J8", "2")): p.SetLocalZoneConnection(K.ZONE_CONNECTION_FULL)   # hemmed in by tracks
        if ref[0] == "H": f.SetExcludedFromBOM(True); f.Reference().SetVisible(False)
        f.Reference().SetTextSize(K.VECTOR2I(mm(.8), mm(.8))); f.Reference().SetTextThickness(mm(.13)); f.Value().SetVisible(False); b.Add(f)
        if ref == "U2": f.SetLocalClearance(mm(.15))
        if ref in REFS: f.Reference().SetPosition(P(*REFS[ref])); f.Reference().SetTextAngleDegrees(0)
    r = K.PCB_SHAPE(b, K.SHAPE_T_RECT); r.SetStart(P(0, 0)); r.SetEnd(P(W, H)); r.SetLayer(K.Edge_Cuts); r.SetWidth(mm(.1)); b.Add(r)
    for t, x, y, sz in TXT:
        o = K.PCB_TEXT(b); o.SetText(t); o.SetPosition(P(x, y)); o.SetLayer(K.F_SilkS); o.SetTextSize(K.VECTOR2I(mm(sz), mm(sz))); o.SetTextThickness(mm(sz*.15)); b.Add(o)
    full = lambda s: next(n for n in nets if n in (s, "/"+s))
    # --- router: A* on a grid, two layers, rip-up of whatever is in the way
    pads = []
    for f in b.GetFootprints():
        for p in f.Pads():
            c = p.GetPosition(); q = p.GetBoundingBox(); L = [l for l, k in ((0, K.F_Cu), (1, K.B_Cu)) if p.IsOnLayer(k)]; thru = p.GetDrillSize().x > 0
            pads.append(dict(net=p.GetNetname() if p.GetAttribute() != K.PAD_ATTRIB_NPTH else "~", x=K.ToMM(c.x)-OX, y=K.ToMM(c.y)-OY, box=(K.ToMM(q.GetLeft())-OX, K.ToMM(q.GetTop())-OY, K.ToMM(q.GetRight())-OX, K.ToMM(q.GetBottom())-OY), L=[0, 1] if thru else L, thru=thru, ref=f.GetReference()+"."+p.GetNumber()))
    owner = [{}, {}]; vown = [{}, {}]          # cell -> set of nets that forbid a track / a via there
    def mark(d, x0, y0, x1, y1, m, net):
        for i in range(max(0, math.ceil((x0-m)/G)), min(NX-1, math.floor((x1+m)/G))+1):
            for j in range(max(0, math.ceil((y0-m)/G)), min(NY-1, math.floor((y1+m)/G))+1):
                dx, dy = max(x0-i*G, 0, i*G-x1), max(y0-j*G, 0, j*G-y1)
                if dx*dx+dy*dy < (m-1e-6)**2: d.setdefault((i, j), set()).add(net)
    for p in pads:
        for l in ([0, 1] if p["thru"] or p["net"] == "~" else p["L"]): mark(owner[l], *p["box"], CLR+WID/2+(.05 if p["net"] == "~" else 0), p["net"] or "nc"+p["ref"]); mark(vown[l], *p["box"], CLR+VIA/2+.02, p["net"] or "nc"+p["ref"])
    ax, ay = PLACE["U1"][:2]
    for d in owner: mark(d, ax+1.79, ay+41.13, ax+15.99, ay+50.13, CLR+WID/2, "~")
    for d in vown: mark(d, ax+1.79, ay+41.13, ax+15.99, ay+50.13, CLR+VIA/2, "~")
    vias = {}                                  # net -> via cells already used
    routes = {}; big = {full("VBAT"), full("VESC")}
    soft = set()
    for poly in POUR.values():
        xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
        for i in range(int(min(xs)/G), int(max(xs)/G)):
            for j in range(int(min(ys)/G), int(max(ys)/G)):
                x, y = i*G, j*G; ins = False
                for (ax, ay), (bx, by) in zip(poly, poly[1:]+poly[:1]):
                    if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax: ins = not ins
                if ins: soft.add((i, j))
    used = [{}, {}]; uvia = [{}, {}]; hist = {}
    def occ(net, paths, sign):
        for path in paths:
            for (l, i, j), nx in zip(path, path[1:]+[None]):
                pt = (i*G, j*G, i*G, j*G)
                for d, m in ((used[l], CLR+WID), (uvia[l], CLR+WID/2+VIA/2)): blob(d, pt, m, net, sign)
                if nx and nx[0] != l:
                    for k in (0, 1): blob(used[k], pt, CLR+WID/2+VIA/2, net, sign); blob(uvia[k], pt, max(CLR+VIA, .25+DRILL), net, sign)
    def blob(d, pt, m, net, sign):
        r = int(m/G)+1; ci, cj = round(pt[0]/G), round(pt[1]/G)
        for i in range(ci-r, ci+r+1):
            for j in range(cj-r, cj+r+1):
                if ((i-ci)**2+(j-cj)**2)*G*G < (m-1e-6)**2:
                    c = d.setdefault((i, j), {}); c[net] = c.get(net, 0)+sign
                    if c[net] <= 0: del c[net]
    def search(net, src, dst, anyB=False, pen=6):
        hx = lambda s: 0 if anyB else min(abs(s[1]-t[1])+abs(s[2]-t[2]) for t in dst[:12])
        dset = set(dst); pq = [(hx(s), 0, s, None) for s in src]; seen = {}; heapq.heapify(pq); e = int(.55/G)+1
        while pq:
            f, c, s, par = heapq.heappop(pq)
            if s in seen: continue
            seen[s] = par
            if s in dset or (anyB and s[0] == 1):
                path = [s]
                while seen[path[-1]]: path.append(seen[path[-1]])
                return path[::-1]
            l, i, j = s
            for dl, di, dj, w in ((0, 1, 0, 1), (0, -1, 0, 1), (0, 0, 1, 1), (0, 0, -1, 1), (0, 1, 1, 1.42), (0, 1, -1, 1.42), (0, -1, 1, 1.42), (0, -1, -1, 1.42), (1, 0, 0, 9)):
                n = (l ^ dl, i+di, j+dj)
                if n in seen or not (e <= n[1] <= NX-1-e and e <= n[2] <= NY-1-e): continue
                ij = n[1:]; cost = w*(1.5 if n[0] else 1)
                if ij in soft and net not in big: cost += 5
                if dl:
                    if any((vown[k].get(ij, set())-{net}) for k in (0, 1)): continue
                    o = sum(len([q for q in uvia[k].get(ij, ()) if q != net]) for k in (0, 1))
                    if any(ij in padcell[k] for k in (0, 1)): continue
                    if any(0 < (ij[0]-a)**2+(ij[1]-c2)**2 < (.65/G)**2 for a, c2 in vias.get(net, ())): continue
                else:
                    if owner[n[0]].get(ij, set())-{net}: continue
                    o = len([q for q in used[n[0]].get(ij, ()) if q != net])
                cost += o*pen+hist.get(n, 0); heapq.heappush(pq, (c+cost+hx(n), c+cost, n, s))
        return None
    padcell = [set(), set()]                   # keep vias out of surface pads
    for p in pads:
        if not p["thru"]:
            x0, y0, x1, y1 = p["box"]
            for i in range(int((x0-.35)/G), int((x1+.35)/G)+2):
                for j in range(int((y0-.35)/G), int((y1+.35)/G)+2):
                    for l in p["L"]: padcell[l].add((i, j))
    cell = lambda p: [(l, round(p["x"]/G), round(p["y"]/G)) for l in p["L"]]
    def note(net, path): vias.setdefault(net, set()).update(a[1:] for a, c in zip(path, path[1:]) if a[0] != c[0])
    def route(net, pen):
        vias[net] = set()
        ps = [p for p in pads if p["net"] == net]; paths = []
        if net == "GND":
            for p in ps:
                if not p["thru"]:
                    q = search(net, cell(p), [], True, pen)
                    if not q: print("no ground via for", p["ref"]); continue
                    paths.append(q); note(net, q)
            return paths
        if net in big: ps = [p for p in ps if p["ref"].startswith("U")]+[min((p for p in ps if p["ref"].startswith("R1.")), key=lambda p: 0)] if any(p["ref"].startswith("U") for p in ps) else []
        if not ps: return []
        tree = cell(ps[0]); left = ps[1:]
        while left:
            left.sort(key=lambda p: min(abs(round(p["x"]/G)-t[1])+abs(round(p["y"]/G)-t[2]) for t in tree)); p = left.pop(0); q = search(net, tree, cell(p), False, pen)
            if not q: print("UNROUTED", net, p["ref"]); continue
            paths.append(q); note(net, q); tree += q
        return paths
    todo = [n for n in nets if sum(p["net"] == n for p in pads) > 1]
    span = lambda n: (n != "GND", max(p["x"]+p["y"] for p in pads if p["net"] == n)-min(p["x"]+p["y"] for p in pads if p["net"] == n)); todo.sort(key=span)
    for it in range(14):
        for n in todo:
            if it and not clash(n, routes, used, uvia): continue
            if n in routes: occ(n, routes[n], -1)
            routes[n] = route(n, 4*1.7**it); occ(n, routes[n], 1)
        bad = [n for n in todo if clash(n, routes, used, uvia)]; print("pass", it, "nets in conflict:", len(bad))
        if not bad: break
        for n in bad:
            for path in routes[n]:
                for s in path:
                    if any(q != n for q in used[s[0]].get(s[1:], ())): hist[s] = hist.get(s, 0)+2
    # --- write tracks, vias, pours
    placed = {}
    def via(n, i, j):
        if (i, j) in placed: return
        placed[i, j] = n; v = K.PCB_VIA(b); v.SetPosition(P(i*G, j*G)); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetNet(nets[n]); b.Add(v)
    for n, paths in routes.items():
        ps = [p for p in pads if p["net"] == n]
        def seg(l, a, c):
            if a != c: t = K.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetLayer((K.F_Cu, K.B_Cu)[l]); t.SetWidth(mm(WID)); t.SetNet(nets[n]); b.Add(t)
        for path in paths:
            for end in (path[0], path[-1]):    # join the grid to the exact pad centre
                for p in ps:
                    if end in cell(p): seg(end[0], (end[1]*G, end[2]*G), (p["x"], p["y"]))
            i = 0
            while i < len(path)-1:
                a, c = path[i], path[i+1]
                if a[0] != c[0]: via(n, a[1], a[2]); i += 1; continue
                d = (c[1]-a[1], c[2]-a[2]); j = i+1
                while j < len(path)-1 and path[j+1][0] == a[0] and (path[j+1][1]-path[j][1], path[j+1][2]-path[j][2]) == d: j += 1
                seg(a[0], (a[1]*G, a[2]*G), (path[j][1]*G, path[j][2]*G)); i = j
    def zone(n, pts, pr, solid):
        z = K.ZONE(b); ls = K.LSET(); ls.AddLayer(K.F_Cu); ls.AddLayer(K.B_Cu); z.SetLayerSet(ls); z.SetNet(nets[n]); z.SetAssignedPriority(pr); z.SetLocalClearance(mm(.4 if solid else .25)); z.SetMinThickness(mm(.25))
        z.SetPadConnection(K.ZONE_CONNECTION_FULL if solid else K.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(.3)); z.SetThermalReliefSpokeWidth(mm(.4)); o = z.Outline(); o.NewOutline()
        for x, y in pts: o.Append(mm(OX+x), mm(OY+y))
        b.Add(z)
    zone("GND", [(.5, .5), (W-.5, .5), (W-.5, H-.5), (.5, H-.5)], 0, False); zone("GND", [(8, 21), (28.4, 21), (28.4, 39), (8, 39)], 3, True)
    for k, v in POUR.items(): zone(full(k), v, 2, True)
    def stitch(n, pts):
        for x, y in pts:
            ij = (round(x/G), round(y/G))
            if any((vown[k].get(ij, set())-{n}) or [q for q in uvia[k].get(ij, ()) if q != n] or ij in padcell[k] for k in (0, 1)): continue
            if all((ij[0]-a)**2+(ij[1]-c)**2 >= (.75/G)**2 for a, c in placed): via(n, *ij)
    stitch(full("VBAT"), [(x, y) for x in (30.5, 32, 37, 38.5, 40, 41.5) for y in (22.5, 24, 25.5, 27)]); stitch(full("VESC"), [(x, y) for x in (30.5, 32, 37, 38.5, 40, 41.5) for y in (33, 34.5, 36, 37.5)])
    inside = lambda x, y: 6 < x < 44.5 and 9 < y < 51
    stitch("GND", [(x, y) for x in range(3, W-1, 8) for y in range(3, H-1, 8) if not inside(x, y)]+[(x, y) for x in (21, 23, 25, 27) for y in (23, 26, 30, 34, 37)])
    K.ZONE_FILLER(b).Fill(b.Zones()); K.SaveBoard(str(out), b)
    print(len(placed), "vias")
def clash(n, routes, used, uvia):
    for path in routes.get(n, []):
        for s, nx in zip(path, path[1:]+[None]):
            if any(q != n for q in used[s[0]].get(s[1:], ())): return True
            if nx and nx[0] != s[0] and any(q != n for k in (0, 1) for q in uvia[k].get(s[1:], ())): return True
    return False
main()
