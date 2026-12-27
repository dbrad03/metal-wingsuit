"""Vortex lattice: how the lift spreads over the wing. The blades are treated as one thin surface with their real outline. SI units, y aft, z up."""
import json, numpy as np
from pathlib import Path
SIM = json.loads((Path(__file__).parent.parent/"cad/out/sim.json").read_text())
def lattice(x, le, c, nc):
    """Panels from edges x (n+1), leading edge le and chord c at those edges."""
    f = np.linspace(0, 1, nc+1); y = le[:, None]+c[:, None]*f; X = np.repeat(x[:, None], nc+1, 1); i, j = np.meshgrid(range(len(x)-1), range(nc), indexing="ij"); i, j = i.ravel(), j.ravel()
    q = lambda a, k: (a[i, j]*(1-k)+a[i, j+1]*k, a[i+1, j]*(1-k)+a[i+1, j+1]*k); (y1, y2), (yc1, yc2) = q(y, .25), q(y, .75); x1, x2 = X[i, j], X[i+1, j]
    return dict(x1=x1, x2=x2, y1=y1, y2=y2, xc=(x1+x2)/2, yc=(yc1+yc2)/2, yq=(y1+y2)/2, dx=x2-x1, dy=((y[i, j+1]-y[i, j])+(y[i+1, j+1]-y[i+1, j]))/2, edges=y, i=i, j=j, nc=nc)
def aic(L):
    """Upward wash at each control point for unit swirl on each panel and its mirror image."""
    def horse(x, y, x1, y1, x2, y2):          # legs trail to +y
        def seg(ax, ay, bx, by): r1x, r1y, r2x, r2y = x-ax, y-ay, x-bx, y-by; cr = r1x*r2y-r1y*r2x; r1, r2 = np.hypot(r1x, r1y), np.hypot(r2x, r2y); cr = np.where(np.abs(cr) < 1e-12, np.inf, cr); return ((bx-ax)*(r1x/r1-r2x/r2)+(by-ay)*(r1y/r1-r2y/r2))/cr/(4*np.pi)
        def leg(ax, ay): dx, dy = x-ax, y-ay; return (1+dy/np.hypot(dx, dy))/dx/(4*np.pi)
        return -(seg(x1, y1, x2, y2)-leg(x2, y2)*-1*-1+leg(x1, y1))
    P = (L["xc"][:, None], L["yc"][:, None]); A = horse(*P, L["x1"], L["y1"], L["x2"], L["y2"])+horse(*P, -L["x2"], L["y2"], -L["x1"], L["y1"]); return A
def load_matrix(L):
    """Panel lift force divided by dynamic pressure, for unit local angle (rad) at each control point."""
    G = -np.linalg.inv(aic(L)); return 2*L["dx"][:, None]*G
def wing(nx=26, nc=12, root=.052):
    s = np.array(SIM["strips"]); x = s[:, 0]/1e3; le, c = s[:, 1]/1e3, s[:, 3]/1e3; xe = np.concatenate([np.linspace(0, root, 4)[:-1], root+(x[-1]+.004-root)*(1-np.cos(np.linspace(0, np.pi*.9, nx+1)))/(1-np.cos(np.pi*.9))]); g = lambda v: np.interp(np.maximum(xe, x[0]), x, v); L = lattice(xe, g(le), g(c), nc); L["wing"] = L["xc"] > root; return L
def export():
    """Add each CAD strip's lift per unit pressure and angle (m2/rad) and its centre of lift (y, mm) to sim.json, for the flight simulator."""
    L = wing(60, 14); F = load_matrix(L).sum(1); n = L["nc"]; col = F.reshape(-1, n); a = col.sum(1); y = (col*L["yq"].reshape(-1, n)).sum(1)/a; x, dx = L["xc"][::n], L["dx"][::n]; s = SIM["strips"]
    for q in s: k = np.interp(q[0]/1e3, x, a/dx)*.012*(q[4]/(q[3]*12e-6)); q[5:] = [round(float(k), 7), round(float(np.interp(q[0]/1e3, x, y))*1e3, 2)]
    (Path(__file__).parent.parent/"cad/out/sim.json").write_text(json.dumps(SIM)); print("sim.json: lift slope", round(2*sum(q[5] for q in s)/SIM["area"], 2), "centre of lift", round(sum(q[5]*q[6] for q in s)/sum(q[5] for q in s), 1), "mm")
if __name__ == "__main__":
    import sys
    if "export" in sys.argv: export(); raise SystemExit
    for AR, w, name in ((2, 2.474, "published value"), (500, 2*np.pi*500/502, "thin airfoil theory")):
        L = lattice(np.linspace(0, AR/2, 41)*1. if AR < 50 else AR/2*np.sin(np.linspace(0, np.pi/2, 41)), np.zeros(41), np.ones(41), 8); CL = load_matrix(L).sum()*2/AR; print(f"{'ok  ' if abs(CL/w-1) < .03 else 'FAIL'} rectangle, aspect ratio {AR}: lift slope {CL:.3f}/rad, {name} {w:.3f} ({100*(CL/w-1):+.1f}%)")
    L = wing(); C = load_matrix(L); F = C.sum(1); w = L["wing"]; S = 2*(L["dx"]*L["dy"])[w].sum(); print(f"this wing: exposed area {S:.3f} m2 (CAD {SIM['area']:.3f}), lift slope {2*F[w].sum()/S:.2f}/rad on the blades, plus {2*F[~w].sum()/S:.2f} carried across the back; centre of lift {1e3*(F*L['yq'])[w].sum()/F[w].sum():.0f} mm (CAD's quarter-chord estimate {json.loads((Path(__file__).parent.parent/'cad/out/report.json').read_text())['lift_y']:.0f}, centre of mass {SIM['cg'][1]:.0f})")
