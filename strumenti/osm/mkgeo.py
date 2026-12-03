#!/usr/bin/env python3
"""Forma completa delle strade per il navigatore (a riquadri di 0,25 gradi, caricati solo lungo il percorso).
File geo/<tx>_<ty>.bin, little endian: uint32 numero archi; per arco: uint32 id arco (come cam-*), uint16 punti,
int32 x0,y0 (1e-5 gradi), poi (punti-1) volte int16 dx,dy. Riquadro = punto medio tra i due nodi dell'arco."""
import numpy as np, pickle, os, shapely, struct, time, json
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
t0 = time.time()
P = pickle.load(open('chains_geom.pkl', 'rb'))
NE, NG, gidx, rev, A, B = P['NE'], P['NG'], P['gidx'], P['rev'], P['a'], P['b']
D = np.load('it.edges.npz'); goff, gx, gy = D['goff'], D['gx'], D['gy']
G = np.load('graph.npz'); x, a, b, ow = G['x'], G['a'], G['b'], G['ow']
n = len(x)
src = np.concatenate([a, b[ow == 0]]); dst = np.concatenate([b, a[ow == 0]])
M = coo_matrix((np.ones(len(src), np.int8), (src, dst)), shape=(n, n)).tocsr()
nc, lab = connected_components(M, directed=True, connection='strong')
cnt = np.bincount(lab); keepn = cnt[lab] >= 300
E = np.nonzero(keepn[a] & keepn[b])[0]
el = np.fromfile('out/cam-el.bin', '<f4'); nx = np.fromfile('out/cam-nx.bin', '<i4'); ny = np.fromfile('out/cam-ny.bin', '<i4')
ea = np.fromfile('out/cam-ea.bin', '<u4'); eb = np.fromfile('out/cam-eb.bin', '<u4')
assert len(E) == len(el) == len(NE[:0]) + len(E)
print('edges', len(E), round(time.time() - t0), flush=True)
# coordinate di tutti i punti di ogni catena (1e-6 gradi)
xs_all = []; ys_all = []; idx_all = []
bad = 0
for k, ei in enumerate(E):
    es = NE[ei]; nodes = NG[ei]
    X = []; Y = []
    for j, e in enumerate(es):
        g = gidx[e]; s0, s1 = goff[g], goff[g + 1]
        px = gx[s0:s1]; py = gy[s0:s1]
        if rev[e]: px = px[::-1]; py = py[::-1]
        if A[e] != nodes[j]: px = px[::-1]; py = py[::-1]  # percorso al contrario nella catena
        if j: px = px[1:]; py = py[1:]
        X.append(px); Y.append(py)
    X = np.concatenate(X); Y = np.concatenate(Y)
    xs_all.append(X); ys_all.append(Y); idx_all.append(np.full(len(X), k, np.int64))
    if k % 200000 == 0: print(k, round(time.time() - t0), flush=True)
X = np.concatenate(xs_all); Y = np.concatenate(ys_all); I = np.concatenate(idx_all)
del xs_all, ys_all, idx_all
print('points', len(X), round(time.time() - t0), flush=True)
# controllo: inizio e fine uguali ai nodi dell'app
st = np.searchsorted(I, np.arange(len(E))); en = np.append(st[1:], len(I)) - 1
dx0 = np.abs(np.round(X[st] / 10) - nx[ea]); dy0 = np.abs(np.round(Y[st] / 10) - ny[ea])
dx1 = np.abs(np.round(X[en] / 10) - nx[eb]); dy1 = np.abs(np.round(Y[en] / 10) - ny[eb])
okend = (dx0 <= 1) & (dy0 <= 1) & (dx1 <= 1) & (dy1 <= 1)
print('endpoints ok', int(okend.sum()), 'of', len(E), flush=True)
# semplifica a 1,5 m (in metri)
lat = Y / 1e6; kx = np.cos(np.radians(lat)) * 111320
mx = X / 1e6 * kx; my = Y / 1e6 * 110540
lines = shapely.linestrings(np.c_[mx, my], indices=I)
simp = shapely.simplify(lines, 1.5, preserve_topology=False)
co, ix = shapely.get_coordinates(simp, return_index=True)
print('simplified points', len(co), round(time.time() - t0), flush=True)
# torna in gradi: serve la latitudine per la x
yy = co[:, 1] / 110540; xx = co[:, 0] / (np.cos(np.radians(yy)) * 111320)
XI = np.round(xx * 1e5).astype(np.int64); YI = np.round(yy * 1e5).astype(np.int64)
# estremi esatti come nell'app
st2 = np.searchsorted(ix, np.arange(len(E))); en2 = np.append(st2[1:], len(ix)) - 1
XI[st2] = nx[ea]; YI[st2] = ny[ea]; XI[en2] = nx[eb]; YI[en2] = ny[eb]
# riquadri
T = 25000
tx = np.floor((nx[ea].astype(np.int64) + nx[eb]) / 2 / T).astype(np.int64); ty = np.floor((ny[ea].astype(np.int64) + ny[eb]) / 2 / T).astype(np.int64)
os.makedirs('out/geo', exist_ok=True)
for f in os.listdir('out/geo'): os.remove('out/geo/' + f)
keys = tx * 1000 + ty
order = np.argsort(keys, kind='stable')
tot = 0; nt = 0; maxd = 0
uk, us = np.unique(keys[order], return_index=True)
ue = np.append(us[1:], len(order))
for kk, s0, s1 in zip(uk, us, ue):
    buf = bytearray(struct.pack('<I', s1 - s0))
    for e in order[s0:s1]:
        px = XI[st2[e]:en2[e] + 1]; py = YI[st2[e]:en2[e] + 1]
        # salti troppo lunghi per int16: aggiungi punti intermedi
        d = np.maximum(np.abs(np.diff(px)), np.abs(np.diff(py)))
        if len(d) and d.max() > 32000:
            qx = [px[0]]; qy = [py[0]]
            for i in range(1, len(px)):
                m = int(np.ceil(max(abs(px[i] - px[i - 1]), abs(py[i] - py[i - 1])) / 32000))
                for t in range(1, m + 1):
                    qx.append(int(round(px[i - 1] + (px[i] - px[i - 1]) * t / m))); qy.append(int(round(py[i - 1] + (py[i] - py[i - 1]) * t / m)))
            px = np.array(qx); py = np.array(qy)
        buf += struct.pack('<IHii', int(e), len(px), int(px[0]), int(py[0]))
        dd = np.empty(2 * (len(px) - 1), np.int16); dd[0::2] = np.diff(px); dd[1::2] = np.diff(py)
        buf += dd.tobytes()
    fn = 'out/geo/%d_%d.bin' % (kk // 1000, kk % 1000)
    open(fn, 'wb').write(buf); tot += len(buf); nt += 1
print('tiles', nt, 'MB', round(tot / 1e6, 1), 'largest', max(os.path.getsize('out/geo/' + f) for f in os.listdir('out/geo')), round(time.time() - t0), flush=True)
