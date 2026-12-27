"""Bending model of one wing: five folded sheet blades, their hinge pins, carbon ribs and spars, fans hung underneath, loaded by the vortex lattice.
Usage: .venv/bin/python fem/wing.py al6061 0.25      one metal and thickness (mm), prints a summary, writes fem/out/
       .venv/bin/python fem/wing.py all              every combination, several at a time"""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np, scipy.linalg as la, scipy.sparse as sp, scipy.sparse.linalg as sl
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE), str(HERE.parent/"cad")]
from shell import *; import vlm
# handbook values at room temperature: stiffness Pa, Poisson's ratio, density kg/m3, yield strength Pa
METALS = dict(al6061=("Aluminium 6061-T6", 68.9e9, .33, 2700, 276e6), al7075=("Aluminium 7075-T6", 71.7e9, .33, 2810, 503e6), mg=("Magnesium AZ31B-H24", 45e9, .35, 1770, 220e6),
              ti=("Titanium 6Al-4V", 113.8e9, .342, 4430, 880e6), steel=("Spring steel 301, full hard", 193e9, .29, 7900, 965e6), cf=("Carbon fibre sheet", 50e9, .3, 1550, 500e6))
THICK = (.25, .4, .6)
CF = dict(E=90e9, G=8e9, rho=1550); RIBM = dict(E=50e9, G=19e9, rho=1550); SERVO = 30.; FAN_KG = .090; NC = 12; MODES = 18; STEP = 11; RIGID = 2e11
G0 = 9.81; Q = lambda V: .5*1.225*V*V

def tip_curve(W, r):
    a = W.axis(r); xe = W.ROOT+W.LEN[r]*a.x; xt = W.ROOT+W.LEN[r]*.76*a.x; tr = lambda x: W.hy(r, x)+W.gap(r, x)+W.LAP; p0 = np.array([xe, W.hy(r, xe)-4]); p1 = np.array([xt, tr(xt)]); m = (tr(xt)-tr(xt-10))/10
    c0 = p0+(p1-p0)*.45+9; c1 = p1+np.array([1, m])/np.hypot(1, m)*W.LEN[r]*.07; s = np.linspace(1, 0, 400)[:, None]; B = (1-s)**3*p0+3*s*(1-s)**2*c0+3*s*s*(1-s)*c1+s**3*p1; k = np.argmax(B[:, 0]); return xt, xe, B[:k+1]
def build(E, nu, rho, t):
    import wingsuit as W
    X, Qd, blades, stiff, extra, M = [], [], [], [], [], {}; mm = 1e-3
    def node(*p): X.append(p); return len(X)-1
    def mass(n, m, j=1e-6): a = M.setdefault(n, [0., 0.]); a[0] += m; a[1] += max(j*m, 1e-10)
    rod = lambda r: (np.pi*r*r, np.pi*r**4/4, np.pi*r**4/4, np.pi*r**4/2)
    def bar(a, b, E, G, A, Iy, Iz, J, rho=0., up=(0, 0, 1.)):
        p, q = np.array(X[a])*mm, np.array(X[b])*mm; stiff.append(([a, b], beam(p, q, E, G, A, Iy, Iz, J, up))); m = rho*A*np.linalg.norm(q-p)/2
        if m: mass(a, m); mass(b, m)
    rigid = lambda a, b, r=1.5e-3: bar(a, b, RIGID, RIGID/2.6, *rod(r)) if np.linalg.norm(np.subtract(X[a], X[b])) > 1e-6 else None
    hinge = {}; fans = []; frame = []; ribx = list(W.RIBS)
    for r in range(5):
        xt, xe, tip = tip_curve(W, r); end = xe-9; keys = [(W.ROOT, 0)]+[k for x, n in W.RIBS.items() if r < n and W.ROOT < x < end-5 for k in ((x-2, 0), (x, 1), (x+2, 0))]+[(x, 0) for x in W.FANS[r]]+[(end, 0)]; keys = sorted(set(k[0] for k in keys)); xs = []
        for a, b in zip(keys, keys[1:]): n = max(1, round((b-a)/STEP)); xs += list(a+(b-a)*np.arange(n)/n)
        xs = np.array(xs+[end]); slots = [x for x, n in W.RIBS.items() if r < n and W.ROOT < x < end-5]; N = 12; rad = (W.NOSE-W.SKIN/2)*np.sqrt(2*np.pi/N/np.sin(2*np.pi/N)); rows = []; ctr = []
        for x in xs:
            g, y0 = W.gap(r, x), W.hy(r, x); c = min(g+W.LAP, np.interp(-x, -tip[::-1, 0], tip[::-1, 1])-y0) if x > xt else g+W.LAP; s = min(1, c/(g+W.LAP)); b, q = .34*g*s, .68*g*s; e = min(11*s, .6*b); z = lambda y: W.NOSE-W.SKIN/2+W.LIFT*y/g
            ring = [node(x, y0-rad*np.sin(a), rad*np.cos(a)) for a in 2*np.pi*np.arange(N)/N]; ty = [e, (e+b)/2, b]+[b+(q-b)*k/4 for k in (1, 2, 3, 4)]+[q+(c-q)*k/4 for k in (1, 2, 3, 4)]; top = [node(x, y0+y, z(y)) for y in ty]
            zb = lambda y: -(W.NOSE-W.SKIN/2)+(z(b)+W.NOSE-W.SKIN/2)*y/b; bot = [node(x, y0+y, zb(y)) for y in (e, (e+b)/2)]; fold = [node(x, y0+q, z(q)-d) for d in (1.9, 3.8)]; rows.append((ring, top, bot, fold)); ctr.append(None)
        surf = []
        for i in range(len(xs)-1):
            A, B = rows[i], rows[i+1]; cut = any(abs((xs[i]+xs[i+1])/2-s) < 2 for s in slots); add = lambda a, b, c, d, kind: surf.append((a, b, c, d, kind)); t0a, t0b = [A[0][0]]+A[1], [B[0][0]]+B[1]
            if not cut:
                for k in range(N): add(A[0][k], B[0][k], B[0][(k+1) % N], A[0][(k+1) % N], 1)
            for k in range(11):
                if cut and k == 0: continue
                add(t0a[k], t0b[k], t0b[k+1], t0a[k+1], 0)
            la_, lb = [A[0][N//2]]+A[2]+[A[1][2]], [B[0][N//2]]+B[2]+[B[1][2]]
            for k in range(3):
                if cut and k == 0: continue
                add(lb[k], la_[k], la_[k+1], lb[k+1], 2)
            fa, fb = [A[1][6]]+A[3], [B[1][6]]+B[3]
            for k in range(2): add(fa[k], fb[k], fb[k+1], fa[k+1], 3)
        blades.append(dict(r=r, xs=xs, rows=rows, q0=len(Qd), q1=len(Qd)+len(surf))); Qd += [s[:4] for s in surf]; blades[-1]["kind"] = [s[4] for s in surf]
        # hinge pins: 3 mm steel through each rib lug, glued into the rolled nose on both sides
        def hub(i): c = node(xs[i], W.hy(r, xs[i]), 0.); [rigid(c, n) for n in rows[i][0]]; return c
        h = {W.ROOT: hub(0)}
        for s in slots:
            i = int(np.argmin(abs(xs-s))); a, b = hub(i-1), hub(i+1); c = node(xs[i], W.hy(r, xs[i]), 0.); bar(a, c, 200e9, 77e9, *rod(1.5e-3), 7850); bar(c, b, 200e9, 77e9, *rod(1.5e-3), 7850); h[s] = c
            # the loose ring at the slot itself just follows the pin
            for n in rows[i][0]: rigid(c, n, 5e-4)
        hinge[r] = h
        for k, x in enumerate(W.FANS[r]):
            i = int(np.argmin(abs(xs-x))); f = node(x, W.hy(r, x)+W.fan_y(r)+W.FAN_L/2, W.FAN_Z); mass(f, FAN_KG, 2e-4); fans.append((f, r))
            for ii in range(max(i-1, 0), min(i+2, len(xs))):
                for n in rows[ii][2]+rows[ii][1][2:5]:
                    if np.hypot(X[n][0]-x, 0) < 14 and X[n][1]-W.hy(r, X[n][0]) < 44: rigid(f, n, 2.5e-3)
    # frame: ribs as 2 mm carbon plates on edge, spars as 10/8 mm tubes held in the back-plate sockets
    ties, fixed, sparn = [], [], {}
    for k, (_, x1) in enumerate(W.SPARS):
        xs = [12, 40]+[x for x in ribx if x < x1-4]; ns = [node(x, W.sparl(k, x), W.SPAR_Z) for x in xs]; frame += ns; A = np.pi*(25-16)*1e-6; I = np.pi*(5**4-4**4)/4*1e-12
        for a, b in zip(ns, ns[1:]): bar(a, b, CF["E"], CF["G"], A, I, I, 2*I, CF["rho"])
        fixed += [6*ns[0]+i for i in range(6)]+[6*ns[1]+i for i in range(3)]; sparn |= {(k, x): n for x, n in zip(xs, ns)}
    sec = lambda b, h: (b*h, h*b**3/12, b*h**3/12, b**3*h/3)     # local y is up: Iz = b h^3/12 resists droop
    for x, n in W.RIBS.items():
        pts = sorted([(W.hy(r, x), "h", r) for r in range(n) if x in hinge[r]]+[(W.sparl(k, x), "s", k) for k in (0, 1) if (k, x) in sparn]); prev = None
        for y, kind, i in pts:
            c = node(x, y, -14.5); frame.append(c)
            if prev is not None: bar(prev, c, RIBM["E"], RIBM["G"], *sec(2e-3, 13e-3), RIBM["rho"])
            prev = c
            if kind == "s": rigid(c, sparn[i, x], 3e-3)
            else: l = node(x, y, 0.); bar(c, l, RIBM["E"], RIBM["G"], *sec(2e-3, 6e-3), RIBM["rho"], up=(0, 1., 0)); ties.append((l, hinge[i][x]))
    P = np.array(X)*mm; Qd = np.array(Qd); parts = quad_shells(P, Qd, t, E, nu); parts.append((np.array([a for a, _ in stiff]), np.array([b for _, b in stiff]))); k = np.zeros((12, 12)); kt = 1e7
    for i in range(3): k[i, i] = k[i+6, i+6] = kt; k[i, i+6] = k[i+6, i] = -kt
    parts.append((np.array(ties), np.array([k]*len(ties)))); servo = []
    for r in range(5):                          # servo arm holds each blade's angle at the root
        a = W.axis(r); a = np.array([a.x, a.y, 0]); n = hinge[r][W.ROOT]
        k = np.zeros((6, 6)); k[3:, 3:] = SERVO*np.outer(a, a); servo.append((n, k))
    parts.append((np.array([[n] for n, _ in servo]), np.array([k for _, k in servo]))); K = assemble(len(P), parts)
    area = np.zeros(len(P)); c = P[Qd]; qa = .5*np.linalg.norm(np.cross(c[:, 2]-c[:, 0], c[:, 3]-c[:, 1]), axis=1)
    for i in range(4): np.add.at(area, Qd[:, i], qa/4)
    m = np.zeros(6*len(P)); m[0::6] = m[1::6] = m[2::6] = area*rho*t+1e-9; m[3::6] = m[4::6] = m[5::6] = area*rho*t*1e-5+1e-13
    for n, (a, j) in M.items(): m[6*n:6*n+3] += a; m[6*n+3:6*n+6] += j
    return dict(sparn=sparn, X=P, Q=Qd, K=K, m=m, fixed=np.array(fixed), blades=blades, fans=fans, hinge=hinge, qa=qa, frame=frame, yc=[float(v) for v in (qa[:, None]*P[Qd].mean(1)).sum(0)/qa.sum()], sheet=2*float((qa*rho*t).sum()), W=W)

def aero(B):
    """Panel loads -> nodes, and blade slopes -> panels. Where two blades overlap, each carries half."""
    L = vlm.wing(nc=NC); C = vlm.load_matrix(L); X, Qd = B["X"], B["Q"]; nd = 6*len(X); W = B["W"]; e = np.concatenate([L["x1"][::NC], L["x2"][-1:]]); top = np.concatenate([np.arange(b["q0"], b["q1"])[np.array(b["kind"]) == 0] for b in B["blades"]]); rows = np.concatenate([[b["r"]]*int((np.array(b["kind"]) == 0).sum()) for b in B["blades"]])
    c = X[Qd[top]].mean(1); col = np.clip(np.searchsorted(e, c[:, 0])-1, 0, len(e)-2); ed = (L["edges"][:-1]+L["edges"][1:])/2; s = (L["edges"][1:]-L["edges"][:-1])/(e[1:]-e[:-1])[:, None]; ym = ed[col]+s[col]*(c[:, 0]-(e[col]+e[col+1])/2)[:, None]
    j = np.clip((c[:, 1:2] > ym).sum(1)-1, 0, NC-1); pan = col*NC+j; w = B["qa"][top].copy()
    for i, r in enumerate(rows):                # overlap strips
        x, y = c[i, 0]*1e3, c[i, 1]*1e3
        if (r < 4 and y > W.hy(r+1, x)-3 and x < W.ROOT+W.LEN[r+1]*W.axis(r+1).x-9) or (r > 0 and y < W.hy(r-1, x)+W.gap(r-1, x)+W.LAP and x < W.ROOT+W.LEN[r-1]*.76*W.axis(r-1).x): w[i] *= .5
    tot = np.bincount(pan, w, len(L["xc"])); miss = [p for p in np.where(L["wing"])[0] if tot[p] == 0]; frac = w/tot[pan]
    P4 = X[Qd[top]]; dNx, dNy = SX/4, SY/4; J = np.stack([np.einsum('i,eik->ek', d, P4[:, :, :2]) for d in (dNx, dNy)], 1); inv = np.linalg.inv(J); dy = inv[:, 1, 0:1]*dNx+inv[:, 1, 1:2]*dNy
    near = [int(np.argmin(np.hypot(c[:, 0]-L["xc"][p], c[:, 1]-L["yc"][p]))) for p in miss]      # a gap between raked tips: hand its load to the nearest skin
    el = np.concatenate([np.arange(len(top)), np.array(near, int)]); pn = np.concatenate([pan, np.array(miss, int)]); fr = np.concatenate([frac, np.ones(len(miss))]); n = (6*Qd[top[el]]+2).ravel(); pn4 = np.repeat(pn, 4); mk = lambda v, a, b, sh: sp.csr_matrix((v, (a, b)), shape=sh)
    T = mk(np.repeat(fr/4, 4), n, pn4, (nd, len(tot))); S = mk((fr[:, None]*dy[el]).ravel(), pn4, n, (len(tot), nd)); Z = T.T
    return L, C, T.tocsr(), S.tocsr(), Z.tocsr()

def run(key, tmm, quiet=False):
    t0 = time.time(); name, E, nu, rho, sy = METALS[key]; t = tmm*1e-3; B = build(E, nu, rho, t); L, C, T, S, Z = aero(B); X, Qd = B["X"], B["Q"]; nd = 6*len(X); free = np.setdiff1d(np.arange(nd), B["fixed"]); K = B["K"][free][:, free]; m = B["m"]
    lu = sl.splu(K.tocsc()); solve = lambda F: (lambda u: (u.__setitem__(free, lu.solve(F[free])), u)[1])(np.zeros(nd)); wing = L["wing"].astype(float)
    gz = np.zeros(nd); gz[2::6] = -m[2::6]*G0; gy = np.zeros(nd); gy[1::6] = m[1::6]*G0; al = T @ (C.sum(1)*wing); ap = T @ ((C @ (L["yc"]-.123))*wing); th = []
    for r in range(5): f = np.zeros(nd); [f.__setitem__(6*n+1, -.4*G0) for n, rr in B["fans"] if rr == r]; th.append(f)
    static = [solve(f) for f in (al, ap, gz, gy, *th)]; Ms = sp.diags(m[free]); w2, V = sl.eigsh(K, k=MODES, M=Ms, sigma=0, which="LM", OPinv=sl.LinearOperator(K.shape, lu.solve))
    U = np.zeros((nd, MODES)); U[free] = V; B0 = np.column_stack([U]+static); B0 /= np.sqrt(np.einsum('ij,i,ij->j', B0, m, B0)); mr = B0.T @ (m[:, None]*B0); ev, R = la.eigh(mr); keep = ev > 1e-10; B0 = B0 @ (R[:, keep]/np.sqrt(ev[keep])); Kr = B0.T @ (B["K"] @ B0); lam, R = la.eigh(Kr); Phi = B0 @ R; om = np.sqrt(np.abs(lam))
    a0, a1 = Phi.T @ al, Phi.T @ ap; Aq = -(Phi.T @ (T @ ((wing[:, None]*C) @ (S @ Phi)))); Ad = -(Phi.T @ (T @ ((wing[:, None]*C) @ (Z @ Phi)))); g_z, g_y = Phi.T @ gz, Phi.T @ gy; F_th = np.array([Phi.T @ f for f in th])
    lift0 = 2*C.sum(1) @ wing; liftq = -2*(wing @ C) @ (S @ Phi); Sb = quad_stress(X, Qd, t, E, nu); dof = (6*Qd[:, :, None]+np.arange(6)).reshape(len(Qd), -1); SM = np.einsum('eij,ejm->eim', Sb, Phi[dof])
    kg = vlm.SIM["mass"]+B["sheet"]-SHEET0(); hot = np.ones(len(Qd), bool)
    ring = set(n for b in B["blades"] for i in range(len(b["xs"])) if any(abs(b["xs"][i]-s) < 3 for s in B["hinge"][b["r"]]) for n in b["rows"][i][0]); hot = np.array([not (set(q) & ring) for q in Qd])
    def flight(n, V):
        q = Q(V); D = np.diag(lam)-q*Aq; ua, ug = np.linalg.solve(D, q*a0), np.linalg.solve(D, n*g_z+F_th.sum(0)*.12); W_ = n*kg*G0; alpha = (W_-q*liftq @ ug)/(q*(lift0+liftq @ ua)); return ua*alpha+ug, alpha, W_/(q*lift0)
    def look(name, z, extra=""):
        u = Phi @ z; d = np.linalg.norm(u.reshape(-1, 6)[:, :3], axis=1)*1e3; s = SM @ z; vm = np.maximum(mises(s[:, :3]), mises(s[:, 3:])); dz = u[2::6]*1e3; k = int(np.argmax(d*(np.arange(len(X)) < Qd.max()+1))); tw = []
        for b in B["blades"]: R0 = b["rows"][-1]; n0, n1 = R0[0][0], R0[1][-1]; tw.append(np.degrees((u[6*n1+2]-u[6*n0+2])/(X[n1, 1]-X[n0, 1])))
        o = np.sort(vm[hot]); sp_z = max(abs(dz[n]) for b in B["blades"] for n in (b["rows"][-1][0][0],)); return dict(case=name, move_mm=float(d[:Qd.max()+1].max()), nose_mm=float(sp_z), twist_deg=[round(float(a), 2) for a in tw], stress_MPa=float(o[int(.999*len(o))]/1e6), stress_at_pins_MPa=float(vm.max()/1e6), used=float(o[int(.999*len(o))]/sy)) | extra
    cases = []
    for nm, n, V in (("cruise", 1, 19.), ("hard pull-up, 2.5 g", 2.5, 21.)): z, al_, rig = flight(n, V); cases.append(look(nm, z, dict(alpha=float(np.degrees(al_)), alpha_rigid=float(np.degrees(rig)))))
    zs = [flight(1, 19.)[0], flight(2.5, 21.)[0], F_th.sum(0)*B["W"].FAN_T/.4/lam+g_y/lam]; cases.append(look("hover, full thrust", zs[2], {}))
    # wing roots: what each spar puts on its back-plate socket, from the reactions where the model holds it (socket back at x = 12 mm, mouth at 40 mm)
    Wc = B["W"]; Zs = np.pi*((Wc.SPAR_OD/2)**4-(Wc.SPAR_ID/2)**4)/4/(Wc.SPAR_OD/2)
    for c, z in zip(cases, zs):
        Ku = B["K"] @ (Phi @ z); c["roots"] = []
        for k in (0, 1):
            n0, n1 = B["sparn"][(k, 12)], B["sparn"][(k, 40)]; F0, M0, F1 = Ku[6*n0:6*n0+3], Ku[6*n0+3:6*n0+6], Ku[6*n1:6*n1+3]; ax = (X[n1]-X[n0])/np.linalg.norm(X[n1]-X[n0])
            Mm = -(M0+np.cross(X[n0]-X[n1], F0)); side = lambda F: float(np.linalg.norm(F-ax*np.dot(F, ax)))
            c["roots"].append(dict(bend_Nm=float(np.linalg.norm(Mm-ax*np.dot(Mm, ax))), tube_MPa=float(np.linalg.norm(Mm-ax*np.dot(Mm, ax))*1e3/Zs), twist_Nm=float(abs(np.dot(Mm, ax))), side_back_N=side(F0), side_mouth_N=side(F1)))
    # flutter: does a wobble grow by itself at some airspeed?  Quasi-steady air loads, 1% structural damping
    n = len(om); flutter = diverge = None; fr = None
    for V in np.arange(6, 70.1, .5):
        q = Q(V); Kq = np.diag(lam)-q*Aq; Dq = np.diag(2*.01*om)-q/V*Ad; e = np.linalg.eigvals(np.block([[np.zeros((n, n)), np.eye(n)], [-Kq, -Dq]])); i = np.argmax(e.real)
        if e[i].real > 1e-3: flutter, fr = float(V), float(abs(e[i].imag)/2/np.pi); break
    out = dict(key=key, name=name, t=tmm, sheet_g=1e3*B["sheet"], total_kg=kg, freqs=[float(f) for f in om[:8]/2/np.pi], cases=cases, flutter=flutter, flutter_hz=fr, seconds=time.time()-t0, nodes=len(X)); OUT = HERE/"out"; OUT.mkdir(exist_ok=True); tag = f"{key}_{round(tmm*100):03d}"
    (STEP, NC, MODES) == (11, 12, 18) and (OUT/f"{tag}.json").write_text(json.dumps(out)); (STEP, NC, MODES) == (11, 12, 18) and np.savez_compressed(OUT/f"{tag}.npz", X=X, Q=Qd, Phi=Phi.astype(np.float32), om=om, a0=a0, a1=a1, Aq=Aq, Ad=Ad, gz=g_z, gy=g_y, th=F_th, SM=SM.astype(np.float32), liftq=liftq, lift0=lift0, kinds=np.concatenate([b["kind"] for b in B["blades"]]), bq=[[b["q0"], b["q1"]] for b in B["blades"]], fans=np.array(B["fans"]), hot=hot, frame=np.array(B["frame"]), yc=B["yc"], sheet=B["sheet"], sy=sy)
    if not quiet: print(json.dumps(out, indent=1))
    return out
def SHEET0():
    """Weight of the present 0.25 mm 6061 blades in the CAD report, kg."""
    return json.loads((HERE.parent/"cad/out/report.json").read_text())["groups"]["blade"]/1e3
if __name__ == "__main__":
    if sys.argv[1] == "all":
        jobs = [(k, t) for t in THICK for k in METALS]; live = []; started = []
        while jobs or live:
            while jobs and len(live) < max(1, int(__import__("os").environ.get("JOBS", max(2, (__import__("os").cpu_count() or 4)-2)))//2): k, t = jobs.pop(0); started.append(subprocess.Popen([sys.executable, __file__, k, str(t), "quiet"], env={**__import__("os").environ, "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2"})); live.append(started[-1])
            n = len(live); live = [p for p in live if p.poll() is None]; time.sleep(.3)
            if len(live) < n: print(f"      {len(started)-len(live)} of {len(THICK)*len(METALS)} done", flush=True)
        if any(p.returncode for p in started): sys.exit("some runs failed, so the results in fem/out are not all current")
        for t in THICK:
            for k in METALS: d = json.loads((HERE/"out"/f"{k}_{round(t*100):03d}.json").read_text()); c = d["cases"]; print(f"{d['name']:28s} {t} mm  sheet {d['sheet_g']:5.0f} g  total {d['total_kg']:.2f} kg  first wobble {d['freqs'][0]:5.1f} Hz | cruise moves {c[0]['move_mm']:5.1f} mm, {100*c[0]['used']:4.0f}% of yield | 2.5 g {c[1]['move_mm']:5.1f} mm {100*c[1]['used']:4.0f}% | hover {c[2]['move_mm']:5.1f} mm | flutter {d['flutter']}")
    elif sys.argv[1] == "converge":             # do the answers move when the mesh, mode count or airflow grid is finer?
        STEP, NC, MODES = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); d = run("al6061", .25, True); print(f"mesh {STEP} mm, {NC} airflow rows, {MODES} modes, {d['nodes']} nodes: 2.5 g moves {d['cases'][1]['move_mm']:.1f} mm, stress {d['cases'][1]['stress_MPa']:.0f} MPa, first wobble {d['freqs'][0]:.2f} Hz, flutter {d['flutter']} m/s at {d['flutter_hz']} Hz, {d['seconds']:.0f} s")
    else: run(sys.argv[1], float(sys.argv[2]), len(sys.argv) > 3)
