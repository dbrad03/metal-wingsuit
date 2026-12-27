"""The smooth figure that is drawn: rounded shapes melted together, then turned into a mesh.
Looks only. Weight and balance use the simple solids in wingsuit.py.   python cad/figure.py   updates cad/out/mesh.json"""
import json, sys
from pathlib import Path
import numpy as np

def capsule(P, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); d = b-a; t = np.clip(((P-a)@d)/(d@d), 0, 1)
    return np.linalg.norm(P-a-t[..., None]*d, axis=-1)-(ra+(rb-ra)*t)
def egg(P, c, r):
    r = np.array(r, float); q = (P-np.array(c, float))/r; k = np.linalg.norm(q, axis=-1); g = np.linalg.norm(q/r, axis=-1)
    return k*(k-1)/np.maximum(g, 1e-6)
def melt(a, b, k):
    h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*h*k/6

def block(P, c, half, r):
    """Box with rounded edges."""
    q = np.abs(P-np.array(c, float))-(np.array(half, float)-r); return np.linalg.norm(np.maximum(q, 0), axis=-1)+np.minimum(q.max(-1), 0)-r

def body(P):
    P = P.copy(); front = P[..., 2] < 0; P[..., 0] = np.abs(P[..., 0]); x = P             # z: + is the back, - the chest. y: down from the shoulder line
    d = block(x, (0, 38, 0), (51.5, 48, 24.5), 13); d = melt(d, block(x, (0, 131, 0), (40.5, 56, 28.5), 13), 30)      # the chest holds two batteries side by side, the belly two on edge
    d = melt(d, egg(x, (25, 22, -15), (28, 27, 18)), 9); d = melt(d, egg(x, (46, 28, 6), (21, 50, 21)), 20); d = melt(d, egg(x, (0, 60, 14), (40, 60, 16)), 14)   # chest, sides, back
    d = melt(d, capsule(x, (0, -34, 4), (58, -6, 3), 10, 14), 20); d = melt(d, capsule(x, (0, -64, 1), (0, -14, 2), 13, 16), 14)
    d = melt(d, melt(egg(x, (17, 184, 6), (20, 24, 20)), capsule(x, (19, 192, 0), (17.5, 326, 0), 19.5, 12.5), 14), 16)
    d = melt(d, capsule(x, (17.5, 326, -1), (20.5, 480, 0), 12.5, 6.8), 8); d = melt(d, egg(x, (18.4, 372, 4), (11.5, 42, 11.5)), 12)
    arm = melt(egg(x, (71, 2, 0), (19.5, 27, 19)), capsule(x, (71, 8, 0), (70, 100, 0), 12, 9.2), 12); arm = melt(arm, egg(x, (71, 46, -1), (12.5, 34, 13.5)), 8)
    arm = melt(arm, capsule(x, (70, 100, 0), (67.5, 192, -1), 9.4, 6.0), 7); arm = melt(arm, egg(x, (69.4, 124, 0), (9.6, 28, 9.4)), 8); arm = melt(arm, egg(x, (67, 206, -2), (4.6, 16, 8)), 5)
    d = melt(d, arm, 7); line = lambda q, w: np.exp(-(q/w)**2)
    for y, w in ((186, 1.0), (314, .7), (192, .55)):                                       # belt, knee and glove cuffs: shallow grooves
        on = (x[..., 0] < 55)*(x[..., 1] > 180) if y == 186 else (x[..., 0] < 40) if y == 314 else (x[..., 0] > 58); d = d+on*w*line(x[..., 1]-y, 2.2)
    hatch = np.maximum(np.abs(x[..., 0])-(37-.09*(x[..., 1]-84)), np.abs(x[..., 1]-84)-76); d = d+front*(x[..., 0] < 52)*1.1*line(hatch, 1.5)   # battery hatch
    for k in range(3): d = d+front*1.6*line(x[..., 1]-(112+12*k), 2.4)*(np.abs(x[..., 0]-17) < 11)                                          # cooling slots
    return d
def helmet(P): return melt(egg(P, (0, -90, 1), (27, 34, 31)), egg(P, (0, -76, -12), (18, 21, 19)), 16)
def visor(P):
    q = P-np.array((0, -92, -14.)); cut = np.maximum(np.abs(q[..., 1]+.25*q[..., 2])-13.5, P[..., 2]+3); return -melt(-(helmet(P)-1.1), -cut, 5)

def mesh(f, lo, hi, h):
    """Surface nets: one vertex in each grid cell the surface passes through, joined by quads."""
    ax = [np.arange(a, b+h, h) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); D = f(G); n = [s-1 for s in D.shape]
    S = np.zeros(n+[3]); C = np.zeros(n); sl = lambda o: tuple(slice(k, s+k) for k, s in zip(o, n)); O = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for a in O:
        for i in range(3):
            if a[i]: continue
            b = tuple(1 if k == i else a[k] for k in range(3)); A, B = D[sl(a)], D[sl(b)]; x = (A < 0) != (B < 0); t = np.where(x, A/np.where(x, A-B, 1), 0)
            C += x; S += x[..., None]*(G[sl(a)]+t[..., None]*(G[sl(b)]-G[sl(a)]))
    on = C > 0; ID = np.full(n, -1); ID[on] = np.arange(on.sum()); V = S[on]/C[on][:, None]
    e = .4; N = np.stack([f(V+e*np.eye(3)[i])-f(V-e*np.eye(3)[i]) for i in range(3)], -1); N /= np.linalg.norm(N, axis=1)[:, None]; V -= N*f(V)[:, None]*.9
    T = []
    for i in range(3):
        j, k = (i+1) % 3, (i+2) % 3; a = [slice(0, None)]*3; b = list(a); a[i] = slice(0, -1); b[i] = slice(1, None); A, B = D[tuple(a)] < 0, D[tuple(b)] < 0; X = np.argwhere(A != B); X = X[(X[:, j] > 0) & (X[:, k] > 0) & (X[:, j] < n[j]) & (X[:, k] < n[k])]
        g = lambda dj, dk: ID[tuple((X-np.eye(3, dtype=int)[j]*dj-np.eye(3, dtype=int)[k]*dk).T)]; q = np.stack([g(1, 1), g(0, 1), g(0, 0), g(1, 0)], 1); out = A[tuple(X.T)]; q[~out] = q[~out][:, ::-1]; T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return V, np.concatenate(T)

def update(path, y, z):
    """Swap the drawn figure in mesh.json. y, z: where its shoulder line and centre line sit."""
    M = json.loads(path.read_text()); M["parts"] = [p for p in M["parts"] if p["g"] not in ("figure", "helmet", "visor")]
    for g, f, lo, hi, h in (("figure", body, (-92, -72, -46), (92, 495, 44), 2.6), ("helmet", helmet, (-34, -132, -40), (34, -44, 40), 1.9), ("visor", visor, (-32, -122, -46), (32, -62, 6), 1.3)):
        v, t = mesh(f, lo, hi, h); a, b, c = (v[t[:, i]] for i in range(3)); vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum()/6
        assert vol > 0, f"{g} is inside out"
        print(g, len(v), "points", round(vol/1e3), "cm3", v.min(0).round(), v.max(0).round()); v = v+np.array((0, y, z)); M["parts"].append(dict(n=g, g=g, m=0, r=-1, v=v.round(2).ravel().tolist(), t=t.ravel().tolist()))
    path.write_text(json.dumps(M, separators=(",", ":")))

if __name__ == "__main__":
    sys.argv = sys.argv[:1]; import wingsuit; update(Path(__file__).parent/"out/mesh.json", wingsuit.BODY_Y, wingsuit.BODY_Z-wingsuit.STAND)
