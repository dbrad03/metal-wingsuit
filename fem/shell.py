"""Small finite element kit: thin shells (DKT triangles for bending, four-node QM6 panels or constant strain triangles in their own plane) and 3D beams. SI units. Six freedoms a node: ux uy uz rx ry rz."""
import numpy as np, scipy.sparse as sp

def frames(X, T):
    a, b, c = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]; e1 = b-a; e1 /= np.linalg.norm(e1, axis=1)[:, None]; n = np.cross(b-a, c-a); A2 = np.linalg.norm(n, axis=1); n /= A2[:, None]; e2 = np.cross(n, e1)
    R = np.stack([e1, e2, n], 1); L = lambda p: np.stack([np.einsum('ij,ij->i', p-a, e1), np.einsum('ij,ij->i', p-a, e2)], 1)
    return R, np.stack([L(a), L(b), L(c)], 1), A2/2

def dkt_B(P, A, xi, eta):
    """Curvature matrix of the DKT plate, freedoms (w, rx, ry) a node, at one point of every triangle."""
    x, y = P[:, :, 0], P[:, :, 1]; d = lambda i, j: (x[:, i]-x[:, j], y[:, i]-y[:, j]); q = {}
    for k, (i, j) in {4: (1, 2), 5: (2, 0), 6: (0, 1)}.items(): X, Y = d(i, j); l = X*X+Y*Y; q[k] = (-6*X/l, 3*X*Y/l, 3*Y*Y/l, -6*Y/l)
    (P4, q4, r4, t4), (P5, q5, r5, t5), (P6, q6, r6, t6) = q[4], q[5], q[6]; u, v = 1-2*xi, 1-2*eta; o = np.zeros(len(A))
    hxx = [P6*u+(P5-P6)*eta, q6*u-(q5+q6)*eta, -4+6*(xi+eta)+r6*u-eta*(r5+r6), -P6*u+eta*(P4+P6), q6*u-eta*(q6-q4), -2+6*xi+r6*u+eta*(r4-r6), -eta*(P5+P4), eta*(q4-q5), -eta*(r5-r4)]
    hyx = [t6*u+eta*(t5-t6), 1+r6*u-eta*(r5+r6), -q6*u+eta*(q5+q6), -t6*u+eta*(t4+t6), -1+r6*u+eta*(r4-r6), -q6*u-eta*(q4-q6), -eta*(t4+t5), eta*(r4-r5), -eta*(q4-q5)]
    hxe = [-P5*v-xi*(P6-P5), q5*v-xi*(q5+q6), -4+6*(xi+eta)+r5*v-xi*(r5+r6), xi*(P4+P6), xi*(q4-q6), -xi*(r6-r4), P5*v-xi*(P4+P5), q5*v+xi*(q4-q5), -2+6*eta+r5*v+xi*(r4-r5)]
    hye = [-t5*v-xi*(t6-t5), 1+r5*v-xi*(r5+r6), -q5*v+xi*(q5+q6), xi*(t4+t6), xi*(r4-r6), -xi*(q4-q6), t5*v-xi*(t4+t5), -1+r5*v+xi*(r4-r5), -q5*v-xi*(q4-q5)]
    hxx, hyx, hxe, hye = [np.stack([o+c for c in h], 1) for h in (hxx, hyx, hxe, hye)]; x31, y31 = d(2, 0); x12, y12 = d(0, 1); m = lambda a, b: a[:, None]*b
    return np.stack([m(y31, hxx)+m(y12, hxe), -m(x31, hyx)-m(x12, hye), -m(x31, hxx)-m(x12, hxe)+m(y31, hyx)+m(y12, hye)], 1)/(2*A)[:, None, None]

def cst_B(P, A):
    x, y = P[:, :, 0], P[:, :, 1]; B = np.zeros((len(A), 3, 6))
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)): b, c = y[:, j]-y[:, k], x[:, k]-x[:, j]; B[:, 0, 2*i] = b; B[:, 1, 2*i+1] = c; B[:, 2, 2*i] = c; B[:, 2, 2*i+1] = b
    return B/(2*A)[:, None, None]
plane = lambda E, nu: E/(1-nu*nu)*np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1-nu)/2]])
MEM = [0, 1, 6, 7, 12, 13]; BEN = [2, 3, 4, 8, 9, 10, 14, 15, 16]

def shells(X, T, t, E, nu, membrane=True):
    """Global 18x18 stiffness of every triangle. t: thickness, one value or one per triangle."""
    R, P, A = frames(X, T); t = np.broadcast_to(np.asarray(t, float), A.shape); D = plane(E, nu); k = np.zeros((len(T), 18, 18)); Bm = cst_B(P, A)
    if membrane: k[np.ix_(range(len(T)), MEM, MEM)] = np.einsum('eia,ij,ejb,e->eab', Bm, D, Bm, A*t, optimize=True)
    for xi, eta in ((.5, 0), (.5, .5), (0, .5)): B = dkt_B(P, A, xi, eta); k[np.ix_(range(len(T)), BEN, BEN)] += np.einsum('eia,ij,ejb,e->eab', B, D, B, A*t**3/36, optimize=True)
    dr = 1e-4*E*t**3+1e-6*E*t*A                               # small stiffness for spin about the sheet's own normal
    for i in range(3):
        for j in range(3): k[:, 6*i+5, 6*j+5] += dr*(1 if i == j else -.5)
    Q = np.zeros((len(T), 18, 18))
    for i in range(6): Q[:, 3*i:3*i+3, 3*i:3*i+3] = R
    return np.einsum('eia,eij,ejb->eab', Q, k, Q, optimize=True)

def _quad(X, Q):
    a, b, c, d = [X[Q[:, i]] for i in range(4)]; g = lambda v: v/np.linalg.norm(v, axis=1)[:, None]; e1 = g(b+c-a-d); n = g(np.cross(c-a, d-b)); e1 = g(e1-np.einsum('ij,ij->i', e1, n)[:, None]*n); e2 = np.cross(n, e1); m = (a+b+c+d)/4
    return np.stack([e1, e2, n], 1), np.stack([np.stack([np.einsum('ij,ij->i', p-m, e) for e in (e1, e2)], 1) for p in (a, b, c, d)], 1)
SX, SY = np.array([-1, 1, 1, -1.]), np.array([-1, -1, 1, 1.])
def _qB(P, x, e):
    """Strain matrix of a four-node panel at (x, e): 8 corner freedoms, then 4 internal bending ones."""
    dN = np.stack([SX*(1+SY*e)/4, SY*(1+SX*x)/4]); J = np.einsum('ij,ejk->eik', dN, P); J0 = np.einsum('ij,ejk->eik', np.stack([SX/4, SY/4]), P); dt, d0 = np.linalg.det(J), np.linalg.det(J0)
    g = np.linalg.solve(J, np.broadcast_to(dN, (len(P), 2, 4))); h = np.linalg.solve(J0, np.broadcast_to(np.array([[-2*x, 0], [0, -2*e]]), (len(P), 2, 2)))*(d0/dt)[:, None, None]; g = np.concatenate([g, h], 2); B = np.zeros((len(P), 3, 12)); B[:, 0, ::2] = g[:, 0]; B[:, 1, 1::2] = g[:, 1]; B[:, 2, ::2] = g[:, 1]; B[:, 2, 1::2] = g[:, 0]
    return B, dt
def panels(X, Q, t, E, nu):
    """In-plane stiffness of four-node panels (QM6: bends in its own plane without locking). 24x24 global."""
    R, P = _quad(X, Q); D = plane(E, nu); k = np.zeros((len(Q), 12, 12)); t = np.broadcast_to(np.asarray(t, float), (len(Q),))
    for x in (-3**-.5, 3**-.5):
        for e in (-3**-.5, 3**-.5): B, dt = _qB(P, x, e); k += np.einsum('eia,ij,ejb,e->eab', B, D, B, dt*t, optimize=True)
    k = k[:, :8, :8]-k[:, :8, 8:] @ np.linalg.solve(k[:, 8:, 8:], k[:, 8:, :8]); H = np.zeros((len(Q), 8, 24))
    for i in range(4): H[:, 2*i:2*i+2, 6*i:6*i+3] = R[:, :2]
    return np.swapaxes(H, 1, 2) @ k @ H
def quad_shells(X, Q, t, E, nu):
    """Stiffness of four-node shells as (nodes, matrices) pairs: panels in plane, and bending averaged over both ways of splitting them in two."""
    t = np.broadcast_to(np.asarray(t, float), (len(Q),)); out = [(Q, panels(X, Q, t, E, nu))]
    for s in ([0, 1, 2], [0, 2, 3], [0, 1, 3], [1, 2, 3]): out.append((Q[:, s], shells(X, Q[:, s], t, E, nu, False)/2))
    return out
def quad_stress(X, Q, t, E, nu):
    """Per panel: 6x24 matrix giving stress (sx, sy, txy) at the centre of the outer then inner face."""
    R, P = _quad(X, Q); t = np.broadcast_to(np.asarray(t, float), (len(Q),)); H = np.zeros((len(Q), 8, 24)); D = plane(E, nu); S = np.zeros((len(Q), 6, 24))
    for i in range(4): H[:, 2*i:2*i+2, 6*i:6*i+3] = R[:, :2]
    m = D @ _qB(P, 0., 0.)[0][:, :, :8] @ H; S[:, :3] = S[:, 3:] = m
    for s in ([0, 1, 2], [0, 2, 3]):
        T = Q[:, s]; r, p, A = frames(X, T); k = D @ dkt_B(p, A, 1/3, 1/3)*(t/2)[:, None, None]; c, q = [np.einsum('ij,ij->i', r[:, 0], R[:, i]) for i in (0, 1)]
        W = np.stack([np.stack([c*c, q*q, -2*c*q], 1), np.stack([q*q, c*c, 2*c*q], 1), np.stack([c*q, -c*q, c*c-q*q], 1)], 1); k = W @ k; G = np.zeros((len(Q), 9, 24))
        for i in range(3): G[:, 3*i, 6*s[i]:6*s[i]+3] = r[:, 2]; G[:, 3*i+1, 6*s[i]+3:6*s[i]+6] = r[:, 0]; G[:, 3*i+2, 6*s[i]+3:6*s[i]+6] = r[:, 1]
        k = k @ G/2; S[:, :3] += k; S[:, 3:] -= k
    return S

def mises(s): return np.sqrt(s[..., 0]**2-s[..., 0]*s[..., 1]+s[..., 1]**2+3*s[..., 2]**2)

def beam(p, q, E, G, A, Iy, Iz, J, up=(0, 0, 1.)):
    """12x12 stiffness of a straight beam. Iz resists bending in the plane of the beam and 'up'... the local y axis is 'up' made square to the beam."""
    d = np.asarray(q, float)-p; L = np.linalg.norm(d); x = d/L; y = np.asarray(up, float)-np.dot(up, x)*x
    if np.linalg.norm(y) < 1e-6: y = np.array([1., 0, 0])-x[0]*x
    y /= np.linalg.norm(y); R = np.stack([x, y, np.cross(x, y)]); k = np.zeros((12, 12))
    for i, s in ((0, E*A/L), (3, G*J/L)): k[i, i] = k[i+6, i+6] = s; k[i, i+6] = k[i+6, i] = -s
    for v, r, I, s in ((1, 5, Iz, 1), (2, 4, Iy, -1)):
        c = E*I/L**3; ix = [v, r, v+6, r+6]; k[np.ix_(ix, ix)] += c*np.array([[12, 6*L*s, -12, 6*L*s], [6*L*s, 4*L*L, -6*L*s, 2*L*L], [-12, -6*L*s, 12, -6*L*s], [6*L*s, 2*L*L, -6*L*s, 4*L*L]])
    Q = np.zeros((12, 12))
    for i in range(4): Q[3*i:3*i+3, 3*i:3*i+3] = R
    return Q.T @ k @ Q

def assemble(n, parts):
    """parts: list of (node index array [m, k], stiffness array [m, 6k, 6k])."""
    I, J, V = [], [], []
    for N, K in parts:
        N = np.asarray(N); K = np.asarray(K); d = (6*N[:, :, None]+np.arange(6)).reshape(len(N), -1); w = d.shape[1]; I.append(np.repeat(d, w, 1).ravel()); J.append(np.tile(d, (1, w)).ravel()); V.append(K.reshape(len(N), -1).ravel())
    return sp.csc_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(6*n, 6*n))
