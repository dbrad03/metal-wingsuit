"""Checks the finite elements against textbook answers.  .venv/bin/python fem/test_shell.py"""
import numpy as np, scipy.sparse.linalg as sl
from shell import *
def grid(nx, ny, f):
    X = np.array([f(i/nx, j/ny) for i in range(nx+1) for j in range(ny+1)]); q = lambda i, j: i*(ny+1)+j
    return X, np.array([[q(i, j), q(i+1, j), q(i+1, j+1), q(i, j+1)] for i in range(nx) for j in range(ny)]), q
def solve(K, F, fixed): free = np.setdiff1d(np.arange(K.shape[0]), fixed); u = np.zeros(K.shape[0]); u[free] = sl.spsolve(K[free][:, free], F[free]); return u
def show(name, got, want, tol): ok = abs(got/want-1) < tol; print("ok  " if ok else "FAIL", f"{name}: {got:.4g}, textbook {want:.4g} ({100*(got/want-1):+.1f}%)"); return ok
E, nu, G = 70e9, .33, 70e9/2.66; good = []
# 1 strip bent like a diving board, tilted in space so the frames get tested too
t, L, w = .5e-3, .2, .02; c, s = np.cos(.6), np.sin(.6); X, T, q = grid(30, 4, lambda a, b: (a*L*c, b*w, a*L*s)); K = assemble(len(X), quad_shells(X, T, t, E, 0.)); F = np.zeros(6*len(X)); n = np.array([-s, 0, c])
for j in range(5): F[6*q(30, j):6*q(30, j)+3] += .01*n*(.5 if j in (0, 4) else 1)/4
u = solve(K, F, [6*q(0, j)+k for j in range(5) for k in range(6)]); good.append(show("strip tip deflection, m", u[6*q(30, 2):6*q(30, 2)+3] @ n, .01*L**3/(3*E*w*t**3/12), .02))
S = np.einsum('eij,ej->ei', quad_stress(X, T, t, E, 0.), u[(6*T[:, :, None]+np.arange(6)).reshape(len(T), -1)]); good.append(show("strip stress at the clamp, Pa", mises(S[:, :3])[:4].max(), 6*.01*(L-L/60)/(w*t*t), .06))
# 2 square plate, simply supported, even pressure
a = .3; X, T, q = grid(20, 20, lambda i, j: (i*a, j*a, 0)); K = assemble(len(X), quad_shells(X, T, t, E, .3)); F = np.zeros(6*len(X)); np.add.at(F, 6*T.ravel()+2, 100*(a/20)**2/4)
edge = [q(i, j) for i in range(21) for j in range(21) if i in (0, 20) or j in (0, 20)]; u = solve(K, F, [6*e+k for e in edge for k in (0, 1, 2)]); good.append(show("plate centre deflection, m", u[6*q(10, 10)+2], .00406*100*a**4/(E*t**3/(12*(1-.09))), .02))
# 3 thin tube, twisted and bent, meshed like the blade's rolled nose
r, t, L = 2.875e-3, .25e-3, .3; X, T, q = grid(40, 10, lambda i, j: (i*L, r*np.cos(2*np.pi*j), r*np.sin(2*np.pi*j))); m = lambda k: k-10 if k % 11 == 10 else k; T = np.vectorize(m)(T); K = assemble(len(X), quad_shells(X, T, t, E, nu)); un = np.unique(T); drop = np.setdiff1d(np.arange(len(X)), un)
fix = [6*q(0, j)+k for j in range(10) for k in range(6)]+[6*e+k for e in drop for k in range(6)]; per = np.sin(np.pi/10)/(np.pi/10)
F = np.zeros(6*len(X))
for j in range(10): F[6*q(40, j)+1] = -np.sin(2*np.pi*j/10)*.01/(10*r); F[6*q(40, j)+2] = np.cos(2*np.pi*j/10)*.01/(10*r)
u = solve(K, F, fix); good.append(show("tube twist, rad", u[6*q(40, 0)+2]/r, .01*L/(G*4*(np.pi*r*r*np.sin(np.pi/5)/(np.pi/5))**2*t/(2*np.pi*r*per)), .03))
F[:] = 0
for j in range(10): F[6*q(40, j)+2] = .1/10
u = solve(K, F, fix); good.append(show("tube bending, m", u[6*q(40, 0)+2], .1*L**3/(3*E*t*20*r*np.sin(np.pi/10)*r*r*(2+np.cos(np.pi/5))/6), .03))
# 4 beam element
K = assemble(2, [([[0, 1]], [beam((0, 0, 0), (0, .3, .4), E, G, 1e-5, 2e-11, 1e-11, 3e-11)])]); F = np.zeros(12); F[6] = 1; u = solve(K, F, range(6)); good.append(show("beam tip deflection, m", u[6], .5**3/(3*E*2e-11), 1e-6))
raise SystemExit(0 if all(good) else 1)
