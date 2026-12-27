"""Pack the bending shapes for the simulator: fem/out/web/<metal>_<thickness>.bin and metals.json.  Run wing.py all first."""
import json, struct, numpy as np
from pathlib import Path
from wing import METALS, THICK, Q, G0
O = Path(__file__).parent/"out"; W = O/"web"; W.mkdir(exist_ok=True); rows = []
def flutter(om, Aq, Ad):
    n = len(om)
    for V in np.arange(6, 70.1, .5):
        e = np.linalg.eigvals(np.block([[np.zeros((n, n)), np.eye(n)], [-(np.diag(om**2)-Q(V)*Aq), -(np.diag(.02*om)-Q(V)/V*Ad)]]))
        if e.real.max() > 1e-3: return float(V)
for k in METALS:
    for t in THICK:
        tag = f"{k}_{round(t*100):03d}"; z = np.load(O/f"{tag}.npz"); info = json.loads((O/f"{tag}.json").read_text()); om, Phi = z["om"], z["Phi"]; nd = len(om); th = z["th"]; P = Phi.reshape(-1, 6, nd); q0 = Q(19)
        cases = [np.linalg.solve(np.diag(om**2)-Q(V)*z["Aq"], Q(V)*z["a0"]*a+n*z["gz"]+.12*th.sum(0)) for V, n, a in ((19, 1, .15), (21, 2.5, .3))]+[(th.sum(0)+z["gy"])/om**2]
        size = np.abs(P[:, :3]).max((0, 1)); rank = np.max([np.abs(c)*size for c in cases], 0); keep = np.arange(nd) < 9; keep[np.argsort(-rank*~keep)[:7]] = True; keep = np.where(keep)[0]; Pk = P[:, :, keep]
        err = max(np.abs((P[:, :3] @ c)-(Pk[:, :3] @ c[keep])).max() for c in cases)*1e3; Qd = z["Q"]; kinds, bq, X = z["kinds"], z["bq"], z["X"]; nB = int(Qd.max())+1; vn, tri, vb = [], [], []; el = []
        for a, b in bq:                          # separate vertices for each sheet, so folds stay crisp
            m = {}; i0 = len(vn); t0 = len(tri)
            for e in range(a, b):
                v = []
                for n in Qd[e]:
                    if (n, kinds[e]) not in m: m[n, kinds[e]] = len(vn)-i0; vn.append(int(n))
                    v.append(m[n, kinds[e]])
                tri += [v[0], v[1], v[2], v[0], v[2], v[3]]
            vb.append([i0, len(vn), t0, len(tri), int(a), int(b)])
        fr, fa = z["frame"], z["fans"]; blobs = []; head = dict(tag=tag, name=info["name"], t=t, total=info["total_kg"], sheet=info["sheet_g"], at=[0, z["yc"][1], z["yc"][2]-.008], yield_=float(z["sy"]), flutter=info["flutter"], cases=info["cases"], blades=vb, nB=nB, om=om[keep].tolist(), a0=z["a0"][keep].tolist(), gz=z["gz"][keep].tolist(), gy=z["gy"][keep].tolist(), th=th[:, keep].tolist(), Aq=z["Aq"][np.ix_(keep, keep)].tolist(), Ad=z["Ad"][np.ix_(keep, keep)].tolist(), liftq=z["liftq"][keep].tolist(), lift0=float(z["lift0"]),
            probe=P[int(vn[vb[0][1]-1]), 2, keep].tolist(), fans=[[int(r), *(X[n]*1e3).round(3).tolist(), P[n][:, keep].round(7).tolist()] for n, r in fa], frame=[[*(X[n]*1e3).round(3).tolist(), P[n][:3, keep].round(7).tolist()] for n in fr], arrays=[])
        def put(name, a, scale=None):
            if scale is not None: s = np.abs(a).max(scale, keepdims=True); s[s == 0] = 1; a = np.round(a/s*32767).astype(np.int16); head["arrays"].append([name, "i2", sum(len(b) for b in blobs), a.size, (s.ravel()/32767).tolist()])
            else: head["arrays"].append([name, a.dtype.str[1:], sum(len(b) for b in blobs), a.size, None])
            b = a.tobytes(); blobs.append(b+b"\0"*(-len(b) % 4))
        put("x", (X[:nB]*1e3).astype(np.float32)); put("vn", np.array(vn, np.uint16)); put("tri", np.array(tri, np.uint16)); put("quad", Qd.astype(np.uint16)); put("phi", Pk[:nB, :3].transpose(2, 0, 1).copy(), (1, 2)); put("sig", z["SM"][:, :3][:, :, keep].transpose(2, 0, 1).copy(), (1, 2)); put("sig2", z["SM"][:, 3:][:, :, keep].transpose(2, 0, 1).copy(), (1, 2))
        h = json.dumps(head).encode(); h += b" "*(-len(h) % 4); (W/f"{tag}.bin").write_bytes(struct.pack("<I", len(h))+h+b"".join(blobs)); fk = flutter(om[keep], z["Aq"][np.ix_(keep, keep)], z["Ad"][np.ix_(keep, keep)])
        rows.append(dict(key=k, t=t, name=info["name"], total=round(info["total_kg"], 2), sheet=round(info["sheet_g"]), flutter=info["flutter"], bend=[round(c["move_mm"], 1) for c in info["cases"]], used=[round(c["used"], 3) for c in info["cases"]])); print(tag, f"{len(keep)} shapes, worst position error {err:.2f} mm, flutter {fk} (full model {info['flutter']}), {(W/f'{tag}.bin').stat().st_size//1024} KB")
(W/"metals.json").write_text(json.dumps(rows))
